from decimal import Decimal

PAYLINES_20 = [
    [1, 1, 1, 1, 1],
    [0, 0, 0, 0, 0],
    [2, 2, 2, 2, 2],
    [0, 1, 2, 1, 0],
    [2, 1, 0, 1, 2],
    [0, 0, 1, 0, 0],
    [2, 2, 1, 2, 2],
    [1, 0, 0, 0, 1],
    [1, 2, 2, 2, 1],
    [0, 1, 1, 1, 0],
    [2, 1, 1, 1, 2],
    [0, 1, 0, 1, 0],
    [2, 1, 2, 1, 2],
    [1, 0, 1, 2, 1],
    [1, 2, 1, 0, 1],
    [0, 2, 0, 2, 0],
    [2, 0, 2, 0, 2],
    [0, 2, 1, 0, 2],
    [2, 0, 1, 2, 0],
    [1, 1, 0, 1, 1],
]

SYMBOL_LABELS = {
    "LOW1": "LOW1",
    "LOW2": "LOW2",
    "MID1": "MID1",
    "MID2": "MID2",
    "MID3": "MID3",
    "HIGH1": "HIGH1",
    "HIGH2": "HIGH2",
    "HIGH3": "HIGH3",
    "WILD": "WILD",
    "SCATTER": "FS",
}

PAYTABLE = {
    "LOW1": {3: Decimal("0.21"), 4: Decimal("0.56"), 5: Decimal("1.4")},
    "LOW2": {3: Decimal("0.28"), 4: Decimal("0.7"), 5: Decimal("1.75")},
    "MID1": {3: Decimal("0.42"), 4: Decimal("1.05"), 5: Decimal("2.8")},
    "MID2": {3: Decimal("0.56"), 4: Decimal("1.4"), 5: Decimal("4.2")},
    "MID3": {3: Decimal("0.7"), 4: Decimal("2.1"), 5: Decimal("7")},
    "HIGH1": {3: Decimal("1.4"), 4: Decimal("5.6"), 5: Decimal("17.5")},
    "HIGH2": {3: Decimal("2.1"), 4: Decimal("8.4"), 5: Decimal("35")},
    "HIGH3": {3: Decimal("3.5"), 4: Decimal("14"), 5: Decimal("70")},
    "WILD": {3: Decimal("3.5"), 4: Decimal("17.5"), 5: Decimal("140")},
}

BASE_SYMBOL_WEIGHTS = {
    "LOW1": Decimal("30.0"),   # было 22.0
    "LOW2": Decimal("25.0"),   # было 18.0
    "MID1": Decimal("17.8"),
    "MID2": Decimal("12.2"),
    "MID3": Decimal("10"),
    "HIGH1": Decimal("6.7"),
    "HIGH2": Decimal("4.4"),
    "HIGH3": Decimal("2.2"),
    "WILD": Decimal("3.0"),    # было 6.2
    "SCATTER": Decimal("5.0"),
}

FREE_SPINS_SYMBOL_WEIGHTS = {
    "HIGH1": Decimal("55"),
    "HIGH2": Decimal("28"),
    "HIGH3": Decimal("12"),
    "WILD": Decimal("5"),
}

FREE_SPINS_AWARD = 10
SCATTER_REELS = {0, 2, 4}