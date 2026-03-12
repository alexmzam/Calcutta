"""
Seed the 2024 March Madness field with approximate sportsbook moneyline odds.
Run: python -m scripts.seed_teams
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.database import SessionLocal
from app.models.team import Team

TEAMS = [
    # East Region
    {"name": "UConn",          "seed": 1,  "region": "East",    "moneyline_odds": -400},
    {"name": "Iowa State",     "seed": 2,  "region": "East",    "moneyline_odds": +700},
    {"name": "Illinois",       "seed": 3,  "region": "East",    "moneyline_odds": +1200},
    {"name": "Auburn",         "seed": 4,  "region": "East",    "moneyline_odds": +1800},
    {"name": "San Diego St",   "seed": 5,  "region": "East",    "moneyline_odds": +2500},
    {"name": "BYU",            "seed": 6,  "region": "East",    "moneyline_odds": +3500},
    {"name": "Washington St",  "seed": 7,  "region": "East",    "moneyline_odds": +4500},
    {"name": "FAU",            "seed": 8,  "region": "East",    "moneyline_odds": +6000},
    # West Region
    {"name": "North Carolina", "seed": 1,  "region": "West",    "moneyline_odds": -350},
    {"name": "Arizona",        "seed": 2,  "region": "West",    "moneyline_odds": +600},
    {"name": "Baylor",         "seed": 3,  "region": "West",    "moneyline_odds": +1100},
    {"name": "Alabama",        "seed": 4,  "region": "West",    "moneyline_odds": +1600},
    {"name": "Saint Mary's",   "seed": 5,  "region": "West",    "moneyline_odds": +2200},
    {"name": "Clemson",        "seed": 6,  "region": "West",    "moneyline_odds": +3000},
    {"name": "Dayton",         "seed": 7,  "region": "West",    "moneyline_odds": +4000},
    {"name": "Mississippi St", "seed": 8,  "region": "West",    "moneyline_odds": +5500},
    # South Region
    {"name": "Houston",        "seed": 1,  "region": "South",   "moneyline_odds": -300},
    {"name": "Marquette",      "seed": 2,  "region": "South",   "moneyline_odds": +650},
    {"name": "Kentucky",       "seed": 3,  "region": "South",   "moneyline_odds": +1000},
    {"name": "Duke",           "seed": 4,  "region": "South",   "moneyline_odds": +1400},
    {"name": "Wisconsin",      "seed": 5,  "region": "South",   "moneyline_odds": +2000},
    {"name": "Texas Tech",     "seed": 6,  "region": "South",   "moneyline_odds": +2800},
    {"name": "Florida",        "seed": 7,  "region": "South",   "moneyline_odds": +3800},
    {"name": "Nebraska",       "seed": 8,  "region": "South",   "moneyline_odds": +5000},
    # Midwest Region
    {"name": "Purdue",         "seed": 1,  "region": "Midwest", "moneyline_odds": -320},
    {"name": "Tennessee",      "seed": 2,  "region": "Midwest", "moneyline_odds": +600},
    {"name": "Creighton",      "seed": 3,  "region": "Midwest", "moneyline_odds": +1100},
    {"name": "Kansas",         "seed": 4,  "region": "Midwest", "moneyline_odds": +1500},
    {"name": "Gonzaga",        "seed": 5,  "region": "Midwest", "moneyline_odds": +2000},
    {"name": "South Carolina", "seed": 6,  "region": "Midwest", "moneyline_odds": +2800},
    {"name": "Texas",          "seed": 7,  "region": "Midwest", "moneyline_odds": +3800},
    {"name": "Utah State",     "seed": 8,  "region": "Midwest", "moneyline_odds": +5000},
]


def seed():
    db = SessionLocal()
    try:
        existing = db.query(Team).count()
        if existing > 0:
            print(f"Teams already seeded ({existing} teams found). Skipping.")
            return

        teams = [Team(**t) for t in TEAMS]
        db.add_all(teams)
        db.commit()
        print(f"Seeded {len(teams)} teams.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
