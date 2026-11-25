"""Build the transfer networks from the cleaned edge list.

Conventions (used in every later phase):
* Edge u -> v = a player moved from club u to club v (player flow).
  Money flows v -> u, so in-strength(v) = money spent by v, out-strength(u) = money received by u.
* Paid network: only transfers with fee > 0. Parallel transfers on the same (u, v) pair in the
  period are aggregated into one edge with
    weight = total fee in €, count = number of transfers, share = weight / total fee of the graph.
* League network: the same transfers aggregated to league -> league using the league each club
  had *at the time of the transfer*. Self-loops = domestic trade within a league.
* All-moves network (robustness): every move incl. loans/free/undisclosed, weight = count.
"""
from __future__ import annotations

from pathlib import Path

import networkx as nx
import pandas as pd

from .config import ERAS, FIRST_SEASON, LAST_SEASON, PROCESSED_DIR

GRAPH_DIR = PROCESSED_DIR / "graphs"
NODE_ATTRS = ["name", "league", "country", "tier"]


def load_clean() -> pd.DataFrame:
    df = pd.read_csv(PROCESSED_DIR / "transfers_clean.csv", parse_dates=["transfer_date"])
    for c in ["from_club_id", "to_club_id"]:
        df[c] = df[c].astype(int)
    return df


def periods() -> dict[str, tuple[int, int]]:
    """Every analysis window: each season, each era, and the pooled period."""
    p = {f"{s}/{str(s + 1)[2:]}": (s, s) for s in range(FIRST_SEASON, LAST_SEASON + 1)}
    p.update(ERAS)
    p[f"all {FIRST_SEASON}/{str(FIRST_SEASON + 1)[2:]}-{LAST_SEASON}/{str(LAST_SEASON + 1)[2:]}"] = (FIRST_SEASON, LAST_SEASON)
    return p


def window(df: pd.DataFrame, first: int, last: int) -> pd.DataFrame:
    return df[df["season"].between(first, last)]


def node_table(df: pd.DataFrame) -> pd.DataFrame:
    """One row per club in the window with its name and its most frequent league/country/tier
    across the club-seasons in the window (ties -> most recent season)."""
    long = pd.concat([
        df[["season", "from_club_id", "from_club_name", "from_league", "from_country", "from_tier"]]
        .set_axis(["season", "club_id"] + NODE_ATTRS, axis=1),
        df[["season", "to_club_id", "to_club_name", "to_league", "to_country", "to_tier"]]
        .set_axis(["season", "club_id"] + NODE_ATTRS, axis=1),
    ]).drop_duplicates(["club_id", "season"])
    long = long.sort_values("season")

    def modal(g: pd.DataFrame) -> pd.Series:
        counts = g.groupby("league", sort=False).size()
        best = counts[counts == counts.max()].index
        row = g[g["league"].isin(best)].iloc[-1]   # latest season among the most frequent labels
        return row[NODE_ATTRS]

    return long.groupby("club_id")[["season"] + NODE_ATTRS].apply(modal)


def club_graph(df: pd.DataFrame, paid_only: bool = True) -> nx.DiGraph:
    """Directed club network. paid_only=False gives the all-moves robustness network (weight = count)."""
    d = df[df["is_paid"]] if paid_only else df
    agg = d.groupby(["from_club_id", "to_club_id"]).agg(
        weight=("transfer_fee", "sum") if paid_only else ("player_id", "size"),
        count=("player_id", "size"),
    ).reset_index()
    total = agg["weight"].sum()
    agg["share"] = agg["weight"] / total if total else 0.0

    G = nx.DiGraph(kind="club", paid_only=paid_only,
                   weight_unit="EUR" if paid_only else "moves")
    nodes = node_table(d)
    for cid, row in nodes.iterrows():
        G.add_node(int(cid), **{k: ("" if pd.isna(v) else str(v)) for k, v in row.items()})
    for r in agg.itertuples(index=False):
        G.add_edge(int(r.from_club_id), int(r.to_club_id),
                   weight=float(r.weight), count=int(r.count), share=float(r.share))
    return G


def league_graph(df: pd.DataFrame) -> nx.DiGraph:
    """Directed, fee-weighted league network (paid transfers). Self-loops = domestic trade."""
    d = df[df["is_paid"]]
    agg = d.groupby(["from_league", "to_league"]).agg(
        weight=("transfer_fee", "sum"), count=("player_id", "size")).reset_index()
    total = agg["weight"].sum()
    tier_of = pd.concat([
        d[["from_league", "from_tier"]].set_axis(["league", "tier"], axis=1),
        d[["to_league", "to_tier"]].set_axis(["league", "tier"], axis=1),
    ]).drop_duplicates("league").set_index("league")["tier"]
    G = nx.DiGraph(kind="league", paid_only=True, weight_unit="EUR")
    for lg, tier in tier_of.items():
        G.add_node(lg, tier=tier)
    for r in agg.itertuples(index=False):
        G.add_edge(r.from_league, r.to_league, weight=float(r.weight),
                   count=int(r.count), share=float(r.weight / total))
    return G


def build_all(df: pd.DataFrame | None = None, save_gexf: bool = True) -> dict[str, dict[str, nx.DiGraph]]:
    """Build club (paid), club (all moves) and league networks for every period.

    Returns {"club": {period: G}, "club_all_moves": {...}, "league": {...}}.
    """
    df = load_clean() if df is None else df
    out: dict[str, dict[str, nx.DiGraph]] = {"club": {}, "club_all_moves": {}, "league": {}}
    for name, (a, b) in periods().items():
        w = window(df, a, b)
        out["club"][name] = club_graph(w, paid_only=True)
        out["club_all_moves"][name] = club_graph(w, paid_only=False)
        out["league"][name] = league_graph(w)
    if save_gexf:
        GRAPH_DIR.mkdir(parents=True, exist_ok=True)
        for kind, graphs in out.items():
            for name, G in graphs.items():
                nx.write_gexf(G, GRAPH_DIR / f"{kind}__{_slug(name)}.gexf")
    return out


def summary(graphs: dict[str, nx.DiGraph]) -> pd.DataFrame:
    """Basic size statistics per period (structure metrics come in Phase 3)."""
    rows = []
    for name, G in graphs.items():
        w = sum(d["weight"] for *_, d in G.edges(data=True))
        rows.append({
            "period": name, "nodes": G.number_of_nodes(), "edges": G.number_of_edges(),
            "transfers": sum(d["count"] for *_, d in G.edges(data=True)),
            "total_weight": w, "self_loops": nx.number_of_selfloops(G),
        })
    return pd.DataFrame(rows).set_index("period")


def to_edge_frame(G: nx.DiGraph) -> pd.DataFrame:
    return nx.to_pandas_edgelist(G, source="source", target="target")


def _slug(s: str) -> str:
    return "".join(ch if ch.isalnum() else "_" for ch in s).strip("_")


def read_gexf(kind: str, period: str) -> nx.DiGraph:
    return nx.read_gexf(GRAPH_DIR / f"{kind}__{_slug(period)}.gexf", node_type=_node_type(kind))


def _node_type(kind: str):
    return int if kind.startswith("club") else str


__all__ = ["load_clean", "periods", "club_graph", "league_graph", "build_all", "summary",
           "to_edge_frame", "read_gexf", "Path"]
