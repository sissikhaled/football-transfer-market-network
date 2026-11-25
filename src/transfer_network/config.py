"""Project-wide paths and scope constants, so every notebook uses the same choices."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
FIGURES_DIR = ROOT / "figures"

# Study window, inclusive. Seasons are identified by their starting year (2015 = 2015/16).
FIRST_SEASON = 2015
LAST_SEASON = 2025

# Eras used for aggregated networks (starting years, inclusive).
ERAS = {
    "pre-COVID 2015/16-2018/19": (2015, 2018),
    "COVID 2019/20-2021/22": (2019, 2021),
    "recent 2022/23-2025/26": (2022, 2025),
}

# Readable names for the 14 core leagues (Transfermarkt competition codes), used in figures.
LEAGUE_NAMES = {
    "GB1": "Premier League", "ES1": "LaLiga", "IT1": "Serie A", "L1": "Bundesliga", "FR1": "Ligue 1",
    "PO1": "Liga Portugal", "NL1": "Eredivisie", "BE1": "Belgian Pro League", "TR1": "Süper Lig",
    "RU1": "Russian PL", "UKR1": "Ukrainian PL", "GR1": "Greek Super League", "SC1": "Scottish Prem.",
    "DK1": "Danish Superliga",
}
