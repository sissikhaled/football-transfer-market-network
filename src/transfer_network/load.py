"""Load the raw Transfermarkt CSVs (dcaribou/transfermarkt-datasets) with explicit dtypes.

Only the tables this project needs are loaded. Each loader checks that the expected
columns exist, so a changed upstream schema fails loudly instead of silently.
"""
from __future__ import annotations

import pandas as pd

from .config import RAW_DIR

REQUIRED_FILES = ["transfers.csv", "clubs.csv", "competitions.csv", "games.csv"]

TRANSFER_COLS = [
    "player_id", "transfer_date", "transfer_season", "from_club_id", "to_club_id",
    "from_club_name", "to_club_name", "transfer_fee", "market_value_in_eur", "player_name",
]
CLUB_COLS = ["club_id", "name", "domestic_competition_id"]
COMPETITION_COLS = ["competition_id", "name", "type", "sub_type", "country_id", "country_name"]
GAME_COLS = ["competition_id", "competition_type", "season", "date", "home_club_id", "away_club_id"]


def check_raw_files() -> None:
    missing = [f for f in REQUIRED_FILES if not (RAW_DIR / f).exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing in {RAW_DIR}: {missing}. Download the Kaggle dataset "
            "'davidcariboo/player-scores' and unzip the CSVs into data/raw/."
        )


def _read(name: str, cols: list[str], **kw) -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / name, **kw)
    missing = set(cols) - set(df.columns)
    if missing:
        raise ValueError(f"{name}: expected columns not found: {sorted(missing)}")
    return df[cols]


def load_transfers() -> pd.DataFrame:
    df = _read(
        "transfers.csv", TRANSFER_COLS,
        dtype={"from_club_id": "Int64", "to_club_id": "Int64", "player_id": "Int64"},
    )
    df["transfer_date"] = pd.to_datetime(df["transfer_date"])
    # "25/26" -> 2025. Two-digit years >= 90 belong to the 1900s.
    yy = df["transfer_season"].str[:2].astype(int)
    df["season"] = (yy.where(yy < 90, yy - 100) + 2000).astype(int)
    return df


def load_clubs() -> pd.DataFrame:
    return _read("clubs.csv", CLUB_COLS)


def load_competitions() -> pd.DataFrame:
    return _read("competitions.csv", COMPETITION_COLS)


def load_games() -> pd.DataFrame:
    df = _read("games.csv", GAME_COLS, dtype={"home_club_id": "Int64", "away_club_id": "Int64"})
    df["date"] = pd.to_datetime(df["date"])
    return df


def schema_summary() -> pd.DataFrame:
    """One row per raw CSV: rows, columns. Used in notebook 01 to show the real schema."""
    rows = []
    for path in sorted(RAW_DIR.glob("*.csv")):
        header = pd.read_csv(path, nrows=0).columns.tolist()
        with open(path, "rb") as fh:
            n = sum(1 for _ in fh) - 1
        rows.append({"file": path.name, "rows": n, "columns": ", ".join(header)})
    return pd.DataFrame(rows)
