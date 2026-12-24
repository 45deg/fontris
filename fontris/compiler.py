"""Compile the seeded stream, board transitions and layout into GSUB/GPOS."""

from io import StringIO

from fontTools.feaLib.builder import Builder
from fontTools.ttLib.tables import otTables

from .glyphs import CELL_SIZE, draw_font
from .pieces import bag, move, spawn, states

MAX_LINES = 999
ALPHABET = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Preserve the original 256 pair indices and append the remaining pairs.
PAIRS = sorted(
    (a + b for a in ALPHABET for b in ALPHABET),
    key=lambda pair: any(c not in ALPHABET[:16] for c in pair),
)
LEGACY_SIZE = 256
BAG_SIZE = 7
INITIAL_BAGS = 4
STREAM_LENGTH = (INITIAL_BAGS + 1) * BAG_SIZE
LEGACY_STREAM = LEGACY_SIZE * STREAM_LENGTH

FRAME = (
    ("B", "tick", "@high", "@cursor", "@count")
    + ("@slots", "@rows") * 20
    + ("E", "floor")
)


def next_high(index):
    if index < LEGACY_STREAM:
        if (index + 1) % STREAM_LENGTH:
            return index + 1
        # Only the fifth bag repeats. Skip the next seed's four initial bags.
        return (index + 1 + INITIAL_BAGS * BAG_SIZE) % LEGACY_STREAM
    pair, offset = divmod(index - LEGACY_STREAM, 7)
    if offset < 6:
        return index + 1
    # After the additional bag, enter the existing sequence at a seeded offset.
    return (pair % LEGACY_SIZE) * STREAM_LENGTH


def name(p):
    return "".join(map(str, p))


def group(items):
    return "[" + " ".join(items) + "]"


def seq(prefix, n):
    return [prefix + str(i) for i in range(n)]


chars = ">." + ALPHABET + ALPHABET[10:].lower()
cmap = {ord(c): "u" + str(ord(c)) for c in chars}


def key(c):
    return cmap[ord(c)]


rows = seq("R", 1024)
scores = seq("N", MAX_LINES + 1)
slots = seq("Y", 20)


def pieces(prefix):
    return [prefix + name(p) for p in states]


modes = "PadwqDXL"
# The first bag is selected by the low byte. The high byte selects four
# bags, then a circular stream of 256 more. One glyph per stream cursor.
low = seq("low", len(PAIRS) * 7)
high = seq("high", LEGACY_STREAM + (len(PAIRS) - LEGACY_SIZE) * 7)
glyph_order = (
    [
        ".notdef",
        "B",
        "tick",
        "spent",
        "E",
        "floor",
        "dead",
        "end",
        "tile",
        "empty",
        "boardStart",
    ]
    + list(cmap.values())
    + rows
    + scores
    + slots
    + seq("H", len(PAIRS))
    + seq("K", len(PAIRS))
    + seq("M", MAX_LINES + 1)
    + seq("V", 7)
    + low
    + high
)
for m in modes:
    glyph_order += pieces(m)


class Features:
    """Emit named lookups in execution order. Order is significant for HarfBuzz."""

    def __init__(self):
        self.lines = []

    def lookup(self, label, rules, flag=""):
        self.lines.append(
            f"lookup {label} useExtension {{ {flag}\n"
            + "\n".join(rules)
            + f"\n}} {label};"
        )
        return label

    def define(self, label, items):
        self.lines.append("@" + label + " = " + group(items) + ";")


def initialization(features):
    lookup, define = features.lookup, features.define
    out = features.lines
    low_values = [k for n in range(len(PAIRS)) for k in bag(n, 1)]
    high_values = [
        k
        for n in range(LEGACY_SIZE)
        for k in bag(n, INITIAL_BAGS) + bag(LEGACY_SIZE + n, 1)
    ]
    high_values.extend(
        k for n in range(LEGACY_SIZE, len(PAIRS)) for k in bag(512 + n, 1)
    )
    define("rows", rows)
    define("slots", ["E", "dead"] + [piece for mode in modes for piece in pieces(mode)])
    define("nums", seq("M", MAX_LINES + 1))
    define("marks", rows + ["E", "floor"])
    out.append("table GDEF { GlyphClassDef , , @marks, ; } GDEF;")
    for m in modes:
        define("g" + m, pieces(m))
    define("commands", map(key, "adwqs.x"))
    define("seedChars", map(key, ALPHABET + ALPHABET[10:].lower()))
    define("upper", map(key, ALPHABET))
    lookup("uppercase", [f"sub {key(c.lower())} by {key(c)};" for c in ALPHABET[10:]])
    # Only normalize the seed. Lowercase letters after it are game commands.
    init = [
        lookup(
            "normalize",
            [
                # A bare prompt followed by moves is the legacy zero-seed form.
                "ignore sub " + key(">") + " " + "@commands' " * 4 + ";",
                "sub "
                + key(">")
                + " "
                + " ".join(["@seedChars' lookup uppercase"] * 4)
                + ";",
            ],
        )
    ]
    lookup(
        "defaultSeed", ["sub " + key(">") + " by B " + " ".join([key("0")] * 4) + ";"]
    )
    init.append(
        lookup(
            "seed",
            [
                f"ignore sub {key('>')}' @upper @upper @upper @upper;",
                f"sub {key('>')}' lookup defaultSeed;",
            ],
        )
    )
    init.append(lookup("start", [f"sub {key('>')} by B;"]))
    for prefix, previous in [("H", "B"), ("K", group(seq("H", len(PAIRS))))]:
        lookup(
            "pair" + prefix,
            [
                f"sub {key(a)} {key(b)} by {prefix}{index};"
                for index, (a, b) in enumerate(PAIRS)
            ],
        )
        init.append(
            lookup(
                "parse" + prefix,
                [f"sub {previous} @upper' lookup pair{prefix} @upper';"],
            )
        )
    starts = list(range(0, LEGACY_STREAM, STREAM_LENGTH)) + list(
        range(LEGACY_STREAM, len(high), 7)
    )
    init.append(
        lookup(
            "expandH",
            [f"sub H{n} by tick high{start};" for n, start in enumerate(starts)],
        )
    )
    init.append(
        lookup(
            "expandK",
            [f"sub K{n} by low{7 * n} boardStart;" for n in range(len(PAIRS))],
        )
    )
    init.append(
        lookup("emptyBoard", ["sub boardStart by M0 " + "E R0 " * 20 + "E floor;"])
    )
    define("high", high)
    define("low", low)
    define("cursor", low + ["empty"])
    define("count", scores + seq("M", MAX_LINES + 1))
    for k in range(7):
        define(
            "lo" + str(k), [g for g, v in zip(low, low_values, strict=True) if v == k]
        )
        define(
            "hi" + str(k),
            [g for g, v in zip(high, high_values, strict=True) if v == k],
        )
    pop = [
        lookup(
            "spawnPiece",
            [
                f"sub {prefix} @nums E' by P{name(spawn(k))};"
                for k in range(7)
                for prefix in (f"@lo{k}", f"@hi{k} empty")
            ],
        )
    ]
    lookup(
        "advanceHigh",
        [f"sub high{i} by high{next_high(i)};" for i in range(len(high))],
    )
    lookup(
        "advanceLow",
        [
            f"sub low{i} by " + ("empty" if i % 7 == 6 else low[i + 1]) + ";"
            for i in range(len(low))
        ],
    )
    pop.append(lookup("nextHigh", ["sub @high' lookup advanceHigh empty @nums;"]))
    pop.append(lookup("nextLow", ["sub @low' lookup advanceLow @nums;"]))

    return init + pop


def collisions(features):
    lookup, define = features.lookup, features.define
    masks = sorted({v for a in states.values() for v in a})
    for v in masks:
        define("hit" + str(v), [g for n, g in enumerate(rows) if n & v] + ["floor"])
        lookup(
            "merge" + str(v),
            [f"sub {group(rows)} by {group(rows[n | v] for n in range(1024))};"],
        )


def hits(m, target):
    rules = []
    for p, a in states.items():
        for j, v in enumerate(a):
            rules.append(
                f"sub {m}{name(p)}' " + "@rows E " * j + f"@hit{v} by {target(p)};"
            )
    return rules


def movement(features):
    lookup = features.lookup
    for c in "adwq":
        pairs = [(p, move(p, c)) for p in states if move(p, c) in states]
        lookup("try" + c, [f"sub P{name(p)} by {c}{name(t)};" for p, t in pairs])
    for m in "DX":
        lookup("try" + m, [f"sub @gP by @g{m};"])
    lookup(
        "action",
        [
            f"sub @gP' lookup try{m} {key(c)};"
            for c, m in zip("adwqs.x", "adwqDDX", strict=True)
        ],
        "lookupflag IgnoreMarks;",
    )
    lookup("consume", ["sub floor @commands by floor;"])
    for c in "adwq":
        rev = {"a": "d", "d": "a", "w": "q", "q": "w"}[c]
        lookup(
            "reject" + c,
            hits(
                c,
                lambda p, rev=rev: (
                    "P" + name(move(p, rev) if move(p, rev) in states else p)
                ),
            ),
        )
    lookup("accept", [f"sub @g{m} by @gP;" for m in "adwq"])
    # A forward scan propagates X through every clear row. D travels one row.
    for m, dest in [("D", "P"), ("X", "X")]:
        rules = []
        for p, a in states.items():
            prefix = f"{m}{name(p)} @rows E' "
            for j, v in enumerate(a):
                rules.append("ignore sub " + prefix + "@rows E " * j + f"@hit{v};")
            rules.append("sub " + prefix + f"by {dest}{name(p)};")
        lookup("fall" + m, rules)
    lookup("trail", ["sub @gX' @rows @gX by E;", "sub @gD' @rows @gP by E;"])
    lookup("lock", ["sub @gX by @gL;", "sub @gD by @gL;"])


def paint(lookup, m):
    return lookup(
        "paint" + m,
        [
            f"sub {m}{name(p)} " + "@rows E " * j + f"@rows' lookup merge{v};"
            for p, a in states.items()
            for j, v in enumerate(a)
        ],
    )


def locking(features):
    lookup = features.lookup
    paint(lookup, "L")
    lookup(
        "requestNext",
        ["sub " + group(scores) + "' @gL by @nums;"],
        "lookupflag IgnoreMarks;",
    )
    lookup("release", ["sub @gL by " + group(["E"] * len(states)) + ";"])
    # Remove one full row and prepend one empty row in the same call.
    # Fixed state length lets the driver consume exactly one character.
    lookup("erase", ["sub R1023 by NULL;", "sub E by NULL;"])
    lookup(
        "insertEmpty",
        [f"sub M{i} by M{min(MAX_LINES, i + 1)} E R0;" for i in range(MAX_LINES + 1)],
    )
    lookup(
        "clearLine",
        [
            "sub @nums' lookup insertEmpty "
            + "E' @rows' " * j
            + "E' lookup erase R1023' lookup erase;"
            for j in range(20)
        ],
    )
    # Dispatch expensive matching only at the active slot or its footprint.
    lookup(
        "moveActive",
        [
            "sub @gP' lookup action lookup rejecta lookup rejectd lookup rejectw lookup rejectq lookup accept;"
        ],
    )
    lookup(
        "fallActive",
        ["sub @gD @rows E' lookup fallD;", "sub @gX @rows E' lookup fallX;"],
    )
    lookup("lockActive", ["sub [@gX @gD]' lookup trail lookup lock;"])
    lookup(
        "drawLocked",
        ["sub @gL " + "@rows E " * j + "@rows' lookup paintL;" for j in range(4)],
    )
    lookup("checkSpawn", ["sub @nums @gP' lookup topout;"])


def scan(features):
    lookup = features.lookup
    # A single context covers the state, followed by a command in lookahead.
    # Slot i precedes row i. Slot 20 is a sentinel immediately above floor.
    lookup("retire", ["sub B by spent;"])
    lookup("advance", ["sub tick by B tick;"])
    # The action call makes feaLib emit a Format 3 context. schedule_turn
    # replaces this placeholder with the ordered calls for one move.
    lookup(
        "batch", ["sub B' lookup action " + " ".join(t + "'" for t in FRAME[1:]) + ";"]
    )
    lookup("scan", ["sub B' lookup batch " + " ".join(FRAME[1:]) + " @commands;"])


def rendering(features):
    lookup = features.lookup
    final = [
        lookup("cleanup", ["sub spent by NULL;"]),
        lookup(
            "preview",
            [f"sub @lo{k}' {group(scores)} by V{k};" for k in range(7)]
            + [f"sub @hi{k}' empty {group(scores)} by V{k};" for k in range(7)],
        ),
        paint(lookup, "P"),
        lookup("hide", ["sub @gP by " + group(["E"] * len(states)) + ";"]),
    ]
    final.append(lookup("gameOver", ["sub dead by end E;"]))
    final.append(
        lookup(
            "number",
            ["sub " + group(scores + ["end"]) + " E' by Y0;"]
            + [f"sub Y{i - 1} @rows E' by Y{i};" for i in range(1, 20)],
        )
    )

    return final


def compile_layout(font):
    features = Features()
    init = initialization(features)
    collisions(features)
    init.append(features.lookup("topout", hits("P", lambda p: "dead")))
    init.append(
        features.lookup("resetCounter", ["sub @nums by " + group(scores) + ";"])
    )
    movement(features)
    locking(features)
    scan(features)
    final = rendering(features)
    out = features.lines
    out.append("languagesystem DFLT dflt;")
    out.append(
        "feature calt { "
        + " ".join("lookup " + t + ";" for t in init + ["scan"] + final)
        + " } calt;"
    )
    out.append(
        "feature kern { "
        + " ".join(
            f"pos Y{i} @rows' <0 {(19 - i) * CELL_SIZE} 0 0>;" for i in range(19)
        )
        + " } kern;"
    )
    builder = Builder(font.font, StringIO("\n".join(out)))
    builder.build()
    table = font.font["GSUB"].table
    # The fontTools pin protects our use of feaLib's internal lookup map
    # and extension subtables. Recheck both when upgrading.
    indices = {k: v.lookup_index for k, v in builder.named_lookups_.items()}
    # HarfBuzz schedules features by lookup index, so scan must precede rendering.
    if indices["scan"] >= min(indices[label] for label in final):
        raise RuntimeError("GSUB scan must run before rendering")
    batch = table.LookupList.Lookup[indices["batch"]].SubTable[0].ExtSubTable
    if batch.Format != 3:
        raise RuntimeError(f"Expected GSUB batch format 3, got {batch.Format}")
    # Delete bottom to top so earlier offsets stay valid, then insert at the top.
    for ext in table.LookupList.Lookup[indices["clearLine"]].SubTable:
        ext.ExtSubTable.SubstLookupRecord.reverse()

    schedule_turn(batch, indices)


def schedule_turn(batch, indices):
    """Edit the matched frame in place. Offsets refer to the scan() layout."""
    head, tick = FRAME.index("B"), FRAME.index("tick")
    high_cursor, low_cursor = FRAME.index("@high"), FRAME.index("@cursor")
    counter, floor = FRAME.index("@count"), FRAME.index("floor")
    slots = [i for i, item in enumerate(FRAME) if item == "@slots"]
    row_positions = [i for i, item in enumerate(FRAME) if item == "@rows"]
    records = []

    def call(label, position):
        rec = otTables.SubstLookupRecord()
        rec.SequenceIndex = position
        rec.LookupListIndex = indices[label]
        records.append(rec)

    for i in slots:
        call("moveActive", i)
    for i in slots[1:]:
        call("fallActive", i)
    for i in slots:
        call("lockActive", i)
    for i in row_positions:
        call("drawLocked", i)
    call("requestNext", counter)
    for i in slots:
        call("release", i)
    for _ in range(4):
        call("clearLine", counter)
    call("spawnPiece", slots[0])
    call("nextHigh", high_cursor)
    call("nextLow", low_cursor)
    call("checkSpawn", slots[0])
    call("resetCounter", counter)
    # Retire the old head, then emit the new one at the next position.
    # No reliance on a renderer revisiting a shortened match.
    call("consume", floor)
    call("retire", head)
    call("advance", tick)
    batch.SubstLookupRecord = records
    batch.SubstCount = len(records)


def build(path):
    font = draw_font(glyph_order, cmap, rows, scores)
    compile_layout(font)
    font.save(path)
