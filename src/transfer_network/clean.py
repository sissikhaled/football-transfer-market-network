"""Clean the raw transfers into the edge list used for every network in the project.

Decisions (agreed in Phase 1, see docs/data_quality.md):
1. Window: seasons 2015/16-2025/26. Rows dated after the data snapshot are dropped
   (they are pre-registered future moves, e.g. contract ends).
2. Pseudo-clubs ("Without Club", "Retired", "Unknown", ...) are dropped: they are not
   economic actors, so an edge to/from them is not a club-to-club trade.
3. Youth / reserve teams (e.g. "Man City U21", "Barcelona B") are merged into their parent
   club: the parent club is the one that receives the fee.
4. Coverage filter: keep a transfer if at least one club played in one of the 14 leagues
   that are covered for the whole window (CORE_LEAGUES) in that season or the previous one.
   17 more leagues were only added to the dataset from 2024/25, so without this filter
   recent seasons would look bigger only because more leagues are covered.
5. Each club gets a league label per season from the match data (promotion/relegation aware),
   and a tier derived from that label.
6. Paid (fee > 0) and other (fee = 0 or unknown: loans, free transfers, undisclosed) are kept
   in one table with an `is_paid` flag; the main network uses paid only.
"""
from __future__ import annotations

import re

import pandas as pd

from . import load
from .config import FIRST_SEASON, LAST_SEASON, PROCESSED_DIR

# Leagues present in games.csv for every season 2012-2025 (verified in notebook 01).
BIG5 = {"GB1": "Premier League", "ES1": "LaLiga", "IT1": "Serie A", "L1": "Bundesliga", "FR1": "Ligue 1"}
OTHER_CORE = {
    "PO1": "Liga Portugal", "NL1": "Eredivisie", "BE1": "Jupiler Pro League", "TR1": "Süper Lig",
    "RU1": "Russian Premier Liga", "UKR1": "Ukrainian Premier Liga", "GR1": "Super League Greece",
    "SC1": "Scottish Premiership", "DK1": "Danish Superliga",
}
CORE_LEAGUES = {**BIG5, **OTHER_CORE}

# Transfermarkt placeholder "clubs" (verified by name in notebook 01).
PSEUDO_CLUB_IDS = {
    75: "Unknown", 123: "Retired", 515: "Without Club", 2077: "Ban",
    2113: "Career break", 12604: "Own Youth",
}

# competitions.csv lacks this one, which clubs.csv references.
EXTRA_COMPETITION_COUNTRY = {"COL1": "Colombia"}

TIER_ORDER = ["Big-5", "Other core Europe", "Core-country lower tiers", "Outside core (known country)", "Unknown"]

# ---------------------------------------------------------------- youth / reserve teams

YOUTH_SUFFIX = re.compile(
    r"^(?P<base>.*?)(?:\s+(?:U\d{2}|Y\d{2}|Sub-\d{2}|B|C|II|2|Youth|Yth\.?|Res\.|Reserves?|Atlètic|Castilla)|-2)$"
)
YOUTH_PREFIX = re.compile(r"^Jong\s+(?P<base>.+)$")
NOT_YOUTH = {"Willem II"}  # real club whose name ends in "II"

# Short-name bases that differ from the parent's name in transfers.csv.
# Keys are the base after stripping the suffix; values are the parent club_id.
# Only needed where the parent is a core club, i.e. where it matters for the network.
YOUTH_BASE_OVERRIDES = {
    "FC Bayern": 27, "B. Dortmund": 16, "Barça": 131, "RM": 418, "Atl. Madrid": 13,
    "Milan": 5, "Shakhtar": 660, "Zenit": 964, "Schalke 04": 33, "M'gladbach": 18,
    "W. Bremen": 86, "HSV": 41, "Anderlecht": 58, "Betis": 150, "Celta Vigo": 940,
    "Getafe CF": 3709, "Villarreal CF": 1050, "Girona FC": 12321, "RCD Espanyol": 714,
    "Olymp. Lyon": 1041, "Rennes": 273, "RC Lens": 826, "Nizza": 417, "Granada": 16795,
    "Osasuna": 331, "Rayo": 367, "Cádiz": 2687, "Elche": 1531, "Mallorca": 237,
    "Málaga": 1084, "Las Palmas": 472, "Leeds United": 399, "Palace": 873,
    "Nottingham": 703, "Boro": 641, "Stoke": 512, "Guimarães": 2420, "Hellas": 276,
    "Verona": 276, "Chievo": 862, "Genoa CFC": 252, "Torino FC": 416, "Spezia": 3522,
    "Standard": 3057, "Groningen": 202, "Dynamo M": 121, "PAOK Saloniki": 1091,
    "Rangers FC": 124, "Hibernian": 903, "Nordsjaell.": 2778, "FCK": 190, "FCM": 865, "FCN": 2778,
}
# Per-team overrides where the same base name means different clubs. Verified from where
# each team's players moved next (notebook 01): "Sparta U17" -> Sparta Prague's U19,
# "Sparta U21"/"Sparta Youth" -> Sparta Rotterdam; "Spartak 2"/"Spartak II" (40280, 6189)
# -> Spartak Moscow (232), their players' main destination.
YOUTH_ID_OVERRIDES = {35642: 197, 8621: 468, 32804: 468, 40280: 232, 6189: 232}


def club_names(transfers: pd.DataFrame) -> pd.Series:
    """Most frequent short name per club_id as written in transfers.csv."""
    both = pd.concat([
        transfers[["from_club_id", "from_club_name"]].set_axis(["club_id", "name"], axis=1),
        transfers[["to_club_id", "to_club_name"]].set_axis(["club_id", "name"], axis=1),
    ])
    return both.groupby("club_id")["name"].agg(lambda s: s.value_counts().index[0])


def _is_youth_name(nm: str):
    if nm in NOT_YOUTH:
        return None
    return YOUTH_SUFFIX.match(nm) or YOUTH_PREFIX.match(nm)


def build_youth_map(transfers: pd.DataFrame, core_club_ids: set[int],
                    clubs: pd.DataFrame | None = None) -> pd.DataFrame:
    """Map youth/reserve team ids to their parent club id.

    A team is treated as youth/reserve if its name has a youth suffix (U19, B, II, ...).
    Its parent is found, in order, by:
      1. a per-team or per-base manual override (verified IDs),
      2. a unique core club with that name (any name variant in transfers.csv or clubs.csv),
      3. a unique non-youth club of any coverage with that name.
    Unresolved teams stay separate nodes (method='unresolved').

    Validation: `parent_share` = share of the youth team's onward moves that go to the
    matched parent or another of the parent's youth teams. Low values flag a doubtful match.
    """
    names = pd.concat([
        transfers[["from_club_id", "from_club_name"]].set_axis(["club_id", "name"], axis=1),
        transfers[["to_club_id", "to_club_name"]].set_axis(["club_id", "name"], axis=1),
    ]).dropna().drop_duplicates()
    if clubs is not None:
        names = pd.concat([names, clubs[["club_id", "name"]]]).drop_duplicates()
    names["club_id"] = names["club_id"].astype(int)
    short = club_names(transfers)

    by_name_core: dict[str, set[int]] = {}
    by_name_any: dict[str, set[int]] = {}
    for cid, nm in names.itertuples(index=False):
        if _is_youth_name(str(nm)):
            continue
        by_name_any.setdefault(nm, set()).add(cid)
        if cid in core_club_ids:
            by_name_core.setdefault(nm, set()).add(cid)

    rows = []
    for cid, nm in names.itertuples(index=False):
        if cid in core_club_ids:
            continue
        m = _is_youth_name(str(nm))
        if not m:
            continue
        base = m.group("base")
        if cid in YOUTH_ID_OVERRIDES:
            parent, method = YOUTH_ID_OVERRIDES[cid], "override"
        elif base in YOUTH_BASE_OVERRIDES:
            parent, method = YOUTH_BASE_OVERRIDES[base], "override"
        elif len(by_name_core.get(base, ())) == 1:
            parent, method = next(iter(by_name_core[base])), "name match (core)"
        elif len(by_name_any.get(base, ())) == 1:
            parent, method = next(iter(by_name_any[base])), "name match (other)"
        else:
            parent, method = pd.NA, "unresolved"
        if parent is not pd.NA and parent == cid:  # its own other name, not a parent
            parent, method = pd.NA, "unresolved"
        rows.append({"youth_id": cid, "youth_name": nm, "base": base,
                     "parent_id": parent, "method": method})
    out = pd.DataFrame(rows).drop_duplicates("youth_id").reset_index(drop=True)
    out["parent_name"] = out["parent_id"].map(short)

    # Validation from player paths: where do this team's players go next?
    # Destinations that are youth teams of the same parent (e.g. U19 -> U21) are skipped,
    # so we look at where players leave the academy to.
    matched = out.dropna(subset=["parent_id"])
    to_parent = dict(zip(matched["youth_id"], matched["parent_id"].astype(int)))
    mv = transfers[["from_club_id", "to_club_id"]].dropna().astype(int)
    mv = mv[mv["from_club_id"].isin(out["youth_id"])].copy()
    mv["own_parent"] = mv["from_club_id"].map(to_parent)
    mv["dest_parent"] = mv["to_club_id"].map(lambda c: to_parent.get(c, c))
    sibling = (mv["to_club_id"] != mv["dest_parent"]) & (mv["dest_parent"] == mv["own_parent"])
    mv = mv[~sibling]
    n_moves = mv.groupby("from_club_id").size()
    to_par = (mv["dest_parent"] == mv["own_parent"]).groupby(mv["from_club_id"]).mean()
    top = mv.groupby("from_club_id")["dest_parent"].agg(lambda s: s.value_counts().index[0])
    out["onward_moves"] = out["youth_id"].map(n_moves).fillna(0).astype(int)
    out["parent_share"] = out["youth_id"].map(to_par).round(2)
    out["top_destination"] = out["youth_id"].map(top).map(short)
    out["parent_id"] = out["parent_id"].astype("Int64")
    top_id = out["youth_id"].map(top).astype("Int64")
    out["parent_is_top"] = (top_id == out["parent_id"]).fillna(False).astype(bool)

    # Name collision: a name-matched team whose players mostly go to a *different* club whose
    # name starts with the same base (e.g. "Inter U20" -> Internacional, "Santos U21" -> Santos Laguna).
    collision = (
        out["method"].str.startswith("name match")
        & ~out["parent_is_top"]
        & top_id.notna()
        & pd.Series([str(td).startswith(b) for td, b in zip(out["top_destination"], out["base"])],
                    index=out.index)
    ).fillna(False).astype(bool)
    out.loc[collision, ["parent_id", "parent_name"]] = [pd.NA, pd.NA]
    out.loc[collision, "method"] = "unresolved (name collision)"
    return out.sort_values(["method", "youth_name"]).reset_index(drop=True)


# ---------------------------------------------------------------- leagues and tiers

def club_season_league(games: pd.DataFrame) -> pd.DataFrame:
    """club_id, season, league_id: the top-flight league a club played in that season."""
    d = games[games["competition_type"] == "domestic_league"]
    cs = pd.concat([
        d[["home_club_id", "season", "competition_id"]].set_axis(["club_id", "season", "league_id"], axis=1),
        d[["away_club_id", "season", "competition_id"]].set_axis(["club_id", "season", "league_id"], axis=1),
    ]).drop_duplicates()
    assert not cs.duplicated(["club_id", "season"]).any(), "club in two leagues in one season"
    return cs.reset_index(drop=True)


def club_country(clubs: pd.DataFrame, competitions: pd.DataFrame) -> pd.Series:
    """club_id -> country, via the club's domestic competition in clubs.csv (clubs don't change country)."""
    comp_country = competitions.set_index("competition_id")["country_name"].dropna().to_dict()
    comp_country.update(EXTRA_COMPETITION_COUNTRY)
    return clubs.set_index("club_id")["domestic_competition_id"].map(comp_country)


def label_club_seasons(pairs: pd.DataFrame, cs_league: pd.DataFrame, country: pd.Series) -> pd.DataFrame:
    """For (club_id, season) pairs return league label, country and tier.

    league = core top flight played in season s, else in s-1 (e.g. a club selling the summer
    after relegation); otherwise '<country> (other)' if the country is known; else 'Unknown'.
    """
    lookup = {(c, s): lg for c, s, lg in cs_league.itertuples(index=False)}
    rows = []
    for c, s in pairs.itertuples(index=False):
        lg = lookup.get((c, s))
        if lg not in CORE_LEAGUES:
            prev = lookup.get((c, s - 1))
            lg = prev if prev in CORE_LEAGUES else None
        ctry = country.get(c, pd.NA)
        if lg in BIG5:
            tier, label = "Big-5", lg
        elif lg in OTHER_CORE:
            tier, label = "Other core Europe", lg
        elif pd.notna(ctry):
            core_countries = _core_countries()
            tier = "Core-country lower tiers" if ctry in core_countries else "Outside core (known country)"
            label = f"{ctry} (other)"
        else:
            tier, label = "Unknown", "Unknown"
        rows.append({"club_id": c, "season": s, "league": label, "country": ctry, "tier": tier})
    return pd.DataFrame(rows)


_CORE_COUNTRIES = {
    "GB1": "England", "ES1": "Spain", "IT1": "Italy", "L1": "Germany", "FR1": "France",
    "PO1": "Portugal", "NL1": "Netherlands", "BE1": "Belgium", "TR1": "Türkiye", "RU1": "Russia",
    "UKR1": "Ukraine", "GR1": "Greece", "SC1": "Scotland", "DK1": "Denmark",
}


def _core_countries() -> set[str]:
    return set(_CORE_COUNTRIES.values())


# ---------------------------------------------------------------- main pipeline

def clean(save: bool = True) -> dict[str, pd.DataFrame]:
    """Run the full cleaning pipeline. Returns the tables and a step-by-step log."""
    load.check_raw_files()
    t = load.load_transfers()
    clubs, comps, games = load.load_clubs(), load.load_competitions(), load.load_games()
    log = []

    def step(name: str, df: pd.DataFrame) -> pd.DataFrame:
        paid = df["transfer_fee"] > 0
        log.append({"step": name, "rows": len(df), "paid_rows": int(paid.sum()),
                    "paid_fee_bn": round(df.loc[paid, "transfer_fee"].sum() / 1e9, 3)})
        return df

    step("raw transfers.csv", t)
    t = step("seasons 2015/16-2025/26", t[t["season"].between(FIRST_SEASON, LAST_SEASON)])
    snapshot = games["date"].max()
    t = step(f"drop rows dated after snapshot ({snapshot.date()})", t[t["transfer_date"] <= snapshot])
    pseudo = t["from_club_id"].isin(PSEUDO_CLUB_IDS) | t["to_club_id"].isin(PSEUDO_CLUB_IDS)
    t = step("drop pseudo-clubs (Without Club, Retired, Unknown, ...)", t[~pseudo])

    cs_league = club_season_league(games)
    core_ids = set(cs_league.loc[cs_league["league_id"].isin(CORE_LEAGUES), "club_id"].astype(int))
    youth = build_youth_map(t, core_ids, clubs)
    ymap = youth.dropna(subset=["parent_id"]).set_index("youth_id")["parent_id"].astype(int).to_dict()
    names = club_names(t)
    t = t.copy()
    t["from_club_orig"] = t["from_club_id"]
    t["to_club_orig"] = t["to_club_id"]
    t["from_club_id"] = t["from_club_id"].map(lambda c: ymap.get(c, c)).astype("Int64")
    t["to_club_id"] = t["to_club_id"].map(lambda c: ymap.get(c, c)).astype("Int64")
    t["from_club_name"] = t["from_club_id"].map(names)
    t["to_club_name"] = t["to_club_id"].map(names)
    step("merge youth/reserve teams into parent (row count unchanged)", t)
    t = step("drop self-loops (incl. youth -> own first team)", t[t["from_club_id"] != t["to_club_id"]])

    dup = t.duplicated(["player_id", "transfer_date", "from_club_id", "to_club_id"])
    t = step("drop exact duplicate moves", t[~dup])

    # League / tier per club-season.
    country = club_country(clubs, comps)
    pairs = pd.concat([
        t[["from_club_id", "season"]].set_axis(["club_id", "season"], axis=1),
        t[["to_club_id", "season"]].set_axis(["club_id", "season"], axis=1),
    ]).drop_duplicates()
    labels = label_club_seasons(pairs, cs_league, country)
    for side in ("from", "to"):
        lab = labels.rename(columns={c: f"{side}_{c}" for c in ["league", "country", "tier"]})
        t = t.merge(lab.rename(columns={"club_id": f"{side}_club_id"}), on=[f"{side}_club_id", "season"], how="left")

    core_tiers = {"Big-5", "Other core Europe"}
    t["from_core"] = t["from_tier"].isin(core_tiers)
    t["to_core"] = t["to_tier"].isin(core_tiers)
    t["is_paid"] = t["transfer_fee"] > 0
    t["fee_status"] = pd.cut(t["transfer_fee"].fillna(-1), [-2, -0.5, 0, float("inf")],
                             labels=["unknown", "zero (loan/free)", "paid"])
    t = step("coverage filter: >=1 club in a core league that season", t[t["from_core"] | t["to_core"]])

    # Fee as share of the season's total paid volume (for cross-season comparison).
    season_total = t[t["is_paid"]].groupby("season")["transfer_fee"].sum()
    t["fee_share"] = t["transfer_fee"].where(t["is_paid"]) / t["season"].map(season_total)

    cols = ["season", "transfer_date", "player_id", "player_name",
            "from_club_id", "from_club_name", "from_league", "from_country", "from_tier", "from_core",
            "to_club_id", "to_club_name", "to_league", "to_country", "to_tier", "to_core",
            "transfer_fee", "fee_share", "market_value_in_eur", "is_paid", "fee_status",
            "from_club_orig", "to_club_orig"]
    t = t[cols].sort_values(["season", "transfer_date"]).reset_index(drop=True)
    log_df = pd.DataFrame(log)

    if save:
        PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        t.to_csv(PROCESSED_DIR / "transfers_clean.csv", index=False)
        labels.to_csv(PROCESSED_DIR / "club_seasons.csv", index=False)
        youth.to_csv(PROCESSED_DIR / "youth_mapping.csv", index=False)
        log_df.to_csv(PROCESSED_DIR / "cleaning_log.csv", index=False)
    return {"transfers": t, "club_seasons": labels, "youth_map": youth, "log": log_df,
            "club_season_league": cs_league}
