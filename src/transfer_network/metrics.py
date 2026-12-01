"""RQ1 - structural metrics of the transfer network and how they change over time.

All functions take a directed, fee-weighted club graph from `build.py`
(edge u -> v = player moved u -> v; weight = fee in €).

Course concepts used:
* graph theory basics: degree, strength, density, reciprocity, connected components
* distances & small world: average shortest path and clustering vs an Erdős–Rényi random graph
* community detection: Louvain modularity, compared with the same Erdős–Rényi baseline
"""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd

SEED = 42


# ---------------------------------------------------------------- basic structure

def basic(G: nx.DiGraph) -> dict:
    n, m = G.number_of_nodes(), G.number_of_edges()
    wcc = max(nx.weakly_connected_components(G), key=len)
    w = np.array([d["weight"] for *_, d in G.edges(data=True)])
    return {
        "nodes": n, "edges": m, "total_fee_bn": w.sum() / 1e9,
        "mean_degree": 2 * m / n,                     # in + out degree per club
        "density": nx.density(G),                     # m / (n(n-1))
        "reciprocity": nx.reciprocity(G),             # share of edges u->v whose v->u also exists
        "giant_wcc_frac": len(wcc) / n,               # share of clubs in the largest connected part
    }


# ---------------------------------------------------------------- distances & small world

def _giant_undirected(G: nx.DiGraph) -> nx.Graph:
    U = G.to_undirected(as_view=False)
    return U.subgraph(max(nx.connected_components(U), key=len)).copy()


def small_world(G: nx.DiGraph, n_random: int = 20, seed: int = SEED) -> dict:
    """Compare the (undirected, unweighted) largest connected part with Erdős–Rényi random graphs
    G(n, m) of the same size. Small world <=> paths about as short as random (L ≈ L_random)
    and clustering much higher than random (C >> C_random)."""
    U = _giant_undirected(G)
    n, m = U.number_of_nodes(), U.number_of_edges()
    C = nx.average_clustering(U)
    L = nx.average_shortest_path_length(U)
    rng = np.random.default_rng(seed)
    Cr, Lr = [], []
    for _ in range(n_random):
        R = nx.gnm_random_graph(n, m, seed=int(rng.integers(1e9)))
        R = R.subgraph(max(nx.connected_components(R), key=len))
        Cr.append(nx.average_clustering(R))
        Lr.append(nx.average_shortest_path_length(R))
    Cr, Lr = float(np.mean(Cr)), float(np.mean(Lr))
    return {"giant_n": n, "giant_m": m, "L": L, "L_random": Lr, "C": C, "C_random": Cr,
            "L_ratio": L / Lr, "C_ratio": C / Cr if Cr else np.nan}


# ---------------------------------------------------------------- concentration

def strengths(G: nx.DiGraph) -> pd.DataFrame:
    return pd.DataFrame({
        "spent": dict(G.in_degree(weight="weight")),
        "received": dict(G.out_degree(weight="weight")),
        "in_degree": dict(G.in_degree()),
        "out_degree": dict(G.out_degree()),
    })


def concentration(G: nx.DiGraph, top_k: int = 10) -> dict:
    """Share of all spending (and of all sales income) that goes through the top-k clubs."""
    s = strengths(G)
    out = {}
    for col in ["spent", "received"]:
        v = s[col][s[col] > 0].sort_values(ascending=False)
        out[f"top{top_k}_share_{col}"] = v.head(top_k).sum() / v.sum()
        out[f"n_{col}"] = len(v)
    return out


def league_shares(df_paid: pd.DataFrame, side: str = "to", by: str = "league") -> pd.DataFrame:
    """Season x league (or tier) share of all paid fees, as buyer (side='to') or seller ('from')."""
    col = f"{side}_{by}"
    t = df_paid.pivot_table(index="season", columns=col, values="transfer_fee", aggfunc="sum", fill_value=0)
    return t.div(t.sum(axis=1), axis=0)


# ---------------------------------------------------------------- communities

def louvain_q(U: nx.Graph, n_runs: int = 5, seed: int = SEED) -> tuple[list[set], float]:
    """Best-of-n Louvain partition (Louvain is randomised) and its modularity Q."""
    best, best_q = None, -1.0
    for i in range(n_runs):
        parts = nx.community.louvain_communities(U, seed=seed + i)
        q = nx.community.modularity(U, parts)
        if q > best_q:
            best, best_q = parts, q
    return sorted(best, key=len, reverse=True), best_q


def communities_vs_random(G: nx.DiGraph, n_random: int = 10, seed: int = SEED) -> dict:
    """Louvain on the (undirected, unweighted) club network, compared with Louvain on
    Erdős–Rényi random graphs of the same size. Random graphs also reach a fairly high Q,
    so only the difference to the random graph shows real community structure."""
    U = nx.Graph(G.to_undirected())
    parts, q = louvain_q(U, seed=seed)
    rng = np.random.default_rng(seed)
    q_rand = [louvain_q(nx.gnm_random_graph(U.number_of_nodes(), U.number_of_edges(),
                                            seed=int(rng.integers(1e9))), n_runs=3)[1]
              for _ in range(n_random)]
    return {"n_communities": len(parts), "Q": q, "Q_random": float(np.mean(q_rand))}


def season_start(period: str) -> int:
    return 2000 + int(period[2:4])
