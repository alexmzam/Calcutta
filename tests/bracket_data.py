"""
Full 64-team bracket with approximate 2024 March Madness moneyline odds.
All four regions, seeds 1–16.  Odds are American format.
"""

BRACKET: list[dict] = [
    # ── East Region ────────────────────────────────────────────────────
    {"name": "UConn",            "seed": 1,  "region": "East",    "moneyline_odds": -400},
    {"name": "Iowa State",       "seed": 2,  "region": "East",    "moneyline_odds":  700},
    {"name": "Illinois",         "seed": 3,  "region": "East",    "moneyline_odds": 1200},
    {"name": "Auburn",           "seed": 4,  "region": "East",    "moneyline_odds": 1800},
    {"name": "San Diego State",  "seed": 5,  "region": "East",    "moneyline_odds": 2500},
    {"name": "BYU",              "seed": 6,  "region": "East",    "moneyline_odds": 3500},
    {"name": "Washington State", "seed": 7,  "region": "East",    "moneyline_odds": 4500},
    {"name": "FAU",              "seed": 8,  "region": "East",    "moneyline_odds": 6000},
    {"name": "Northwestern",     "seed": 9,  "region": "East",    "moneyline_odds": 7000},
    {"name": "Drake",            "seed": 10, "region": "East",    "moneyline_odds": 8500},
    {"name": "Duquesne",         "seed": 11, "region": "East",    "moneyline_odds": 10000},
    {"name": "UAB",              "seed": 12, "region": "East",    "moneyline_odds": 12000},
    {"name": "Yale",             "seed": 13, "region": "East",    "moneyline_odds": 15000},
    {"name": "Morehead State",   "seed": 14, "region": "East",    "moneyline_odds": 20000},
    {"name": "South Dakota St",  "seed": 15, "region": "East",    "moneyline_odds": 30000},
    {"name": "Stetson",          "seed": 16, "region": "East",    "moneyline_odds": 50000},

    # ── West Region ────────────────────────────────────────────────────
    {"name": "North Carolina",   "seed": 1,  "region": "West",    "moneyline_odds": -350},
    {"name": "Arizona",          "seed": 2,  "region": "West",    "moneyline_odds":  600},
    {"name": "Baylor",           "seed": 3,  "region": "West",    "moneyline_odds": 1100},
    {"name": "Alabama",          "seed": 4,  "region": "West",    "moneyline_odds": 1600},
    {"name": "Saint Mary's",     "seed": 5,  "region": "West",    "moneyline_odds": 2200},
    {"name": "Clemson",          "seed": 6,  "region": "West",    "moneyline_odds": 3000},
    {"name": "Dayton",           "seed": 7,  "region": "West",    "moneyline_odds": 4000},
    {"name": "Mississippi State","seed": 8,  "region": "West",    "moneyline_odds": 5500},
    {"name": "Michigan State",   "seed": 9,  "region": "West",    "moneyline_odds": 6500},
    {"name": "Nevada",           "seed": 10, "region": "West",    "moneyline_odds": 8000},
    {"name": "New Mexico",       "seed": 11, "region": "West",    "moneyline_odds": 9500},
    {"name": "Grand Canyon",     "seed": 12, "region": "West",    "moneyline_odds": 11500},
    {"name": "Charleston",       "seed": 13, "region": "West",    "moneyline_odds": 14000},
    {"name": "Colgate",          "seed": 14, "region": "West",    "moneyline_odds": 19000},
    {"name": "Long Beach State", "seed": 15, "region": "West",    "moneyline_odds": 28000},
    {"name": "Howard",           "seed": 16, "region": "West",    "moneyline_odds": 50000},

    # ── South Region ───────────────────────────────────────────────────
    {"name": "Houston",          "seed": 1,  "region": "South",   "moneyline_odds": -300},
    {"name": "Marquette",        "seed": 2,  "region": "South",   "moneyline_odds":  650},
    {"name": "Kentucky",         "seed": 3,  "region": "South",   "moneyline_odds": 1000},
    {"name": "Duke",             "seed": 4,  "region": "South",   "moneyline_odds": 1400},
    {"name": "Wisconsin",        "seed": 5,  "region": "South",   "moneyline_odds": 2000},
    {"name": "Texas Tech",       "seed": 6,  "region": "South",   "moneyline_odds": 2800},
    {"name": "Florida",          "seed": 7,  "region": "South",   "moneyline_odds": 3800},
    {"name": "Nebraska",         "seed": 8,  "region": "South",   "moneyline_odds": 5000},
    {"name": "Texas A&M",        "seed": 9,  "region": "South",   "moneyline_odds": 6000},
    {"name": "Colorado",         "seed": 10, "region": "South",   "moneyline_odds": 7500},
    {"name": "NC State",         "seed": 11, "region": "South",   "moneyline_odds": 9000},
    {"name": "James Madison",    "seed": 12, "region": "South",   "moneyline_odds": 11000},
    {"name": "Vermont",          "seed": 13, "region": "South",   "moneyline_odds": 14000},
    {"name": "Oakland",          "seed": 14, "region": "South",   "moneyline_odds": 18000},
    {"name": "Longwood",         "seed": 15, "region": "South",   "moneyline_odds": 28000},
    {"name": "Wagner",           "seed": 16, "region": "South",   "moneyline_odds": 50000},

    # ── Midwest Region ─────────────────────────────────────────────────
    {"name": "Purdue",           "seed": 1,  "region": "Midwest", "moneyline_odds": -320},
    {"name": "Tennessee",        "seed": 2,  "region": "Midwest", "moneyline_odds":  600},
    {"name": "Creighton",        "seed": 3,  "region": "Midwest", "moneyline_odds": 1100},
    {"name": "Kansas",           "seed": 4,  "region": "Midwest", "moneyline_odds": 1500},
    {"name": "Gonzaga",          "seed": 5,  "region": "Midwest", "moneyline_odds": 2000},
    {"name": "South Carolina",   "seed": 6,  "region": "Midwest", "moneyline_odds": 2800},
    {"name": "Texas",            "seed": 7,  "region": "Midwest", "moneyline_odds": 3800},
    {"name": "Utah State",       "seed": 8,  "region": "Midwest", "moneyline_odds": 5000},
    {"name": "TCU",              "seed": 9,  "region": "Midwest", "moneyline_odds": 6000},
    {"name": "Colorado State",   "seed": 10, "region": "Midwest", "moneyline_odds": 7500},
    {"name": "Oregon",           "seed": 11, "region": "Midwest", "moneyline_odds": 9000},
    {"name": "McNeese",          "seed": 12, "region": "Midwest", "moneyline_odds": 11000},
    {"name": "Samford",          "seed": 13, "region": "Midwest", "moneyline_odds": 14000},
    {"name": "Akron",            "seed": 14, "region": "Midwest", "moneyline_odds": 18000},
    {"name": "Montana State",    "seed": 15, "region": "Midwest", "moneyline_odds": 28000},
    {"name": "Grambling",        "seed": 16, "region": "Midwest", "moneyline_odds": 50000},
]

assert len(BRACKET) == 64, f"Expected 64 teams, got {len(BRACKET)}"
