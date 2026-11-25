"""RQ1 - structural metrics of the transfer network and how they change over time.

All functions take a directed, fee-weighted club graph from `build.py`
(edge u -> v = player moved u -> v; weight = fee in €).

Course concepts used:
* graph theory basics: density, reciprocity, connected components
* distances & small-world: average shortest path and clustering vs Erdős–Rényi G(n, m)
* power-law networks: heavy-tailed strength distributions (fitted with `powerlaw`)
* community detection: Louvain modularity maximisation; stability via NMI
"""
from __future__ import annotations

import math
import warnings

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import normalized_mutual_info_score

SEED = 42


# ---------------------------------------------------------------- basic structure

def basic(G: nx.DiGraph) -> dict:
    n, m = G.number_of_nodes(), G.number_of_edges()
    wcc = max(nx.weakly_connected_components(G), key=len)
    scc = max(nx.strongly_connected_components(G), key=len)
    w = np.array([d["weight"] for *_, d in G.edges(data=True)])
    return {
        "nodes": n, "edges": m, "total_fee_bn": w.sum() / 1e9,
        "mean_degree": 2 * m / n,                     # in+out degree per club
        "density": nx.density(G),                     # m / (n(n-1))
        "reciprocity": nx.reciprocity(G),             # share of edges u->v whose v->u also exists
        "n_wcc": nx.number_weakly_connected_components(G),
        "giant_wcc_frac": len(wcc) / n,
        "giant_scc_frac": len(scc) / n,
        "median_fee_m": np.median(w) / 1e6,
    }


# ---------------------------------------------------------------- distances & small world

def _giant_undirected(G: nx.DiGraph) -> nx.Graph:
    U = G.to_undirected(as_view=False)
    return U.subgraph(max(nx.connected_components(U), key=len)).copy()


def small_world(G: nx.DiGraph, n_random: int = 20, seed: int = SEED) -> dict:
    """Compare the (undirected, unweighted) giant component with Erdős–Rényi graphs G(n, m)
    of the same size: small world <=> L ≈ L_random and C >> C_random.

    sigma = (C / C_r) / (L / L_r)  (Humphries & Gurney 2008); sigma > 1 suggests small world.
    """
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
    return {
        "giant_n": n, "giant_m": m, "C": C, "C_random": Cr, "L": L, "L_random": Lr,
        "L_theory": math.log(n) / math.log(2 * m / n),   # ER approximation ln n / ln <k>
        "C_ratio": C / Cr if Cr else np.nan, "L_ratio": L / Lr,
        "sigma": (C / Cr) / (L / Lr) if Cr else np.nan,
        "diameter": nx.diameter(U),
    }


# ---------------------------------------------------------------- concentration

def gini(x) -> float:
    x = np.sort(np.asarray(x, dtype=float))
    x = x[x > 0]
    n = len(x)
    if n == 0:
        return np.nan
    cum = np.cumsum(x)
    return (n + 1 - 2 * (cum / cum[-1]).sum()) / n


def strengths(G: nx.DiGraph) -> pd.DataFrame:
    return pd.DataFrame({
        "spent": dict(G.in_degree(weight="weight")),
        "received": dict(G.out_degree(weight="weight")),
        "in_degree": dict(G.in_degree()),
        "out_degree": dict(G.out_degree()),
    })


def concentration(G: nx.DiGraph, top_k: int = 10) -> dict:
    """How unequally is money spent/received across clubs?

    Gini and HHI are computed over clubs with a positive value (buyers for spending,
    sellers for receiving), so a growing number of small clubs in the data does not
    mechanically raise inequality. Top-k share is the share of the k largest clubs.
    """
    s = strengths(G)
    out = {}
    for col in ["spent", "received"]:
        v = s[col][s[col] > 0].sort_values(ascending=False)
        share = v / v.sum()
        out[f"gini_{col}"] = gini(v)
        out[f"top{top_k}_share_{col}"] = share.head(top_k).sum()
        out[f"hhi_{col}"] = (share ** 2).sum()
        out[f"n_{col}"] = len(v)
    return out


def league_shares(df_paid: pd.DataFrame, side: str = "to", by: str = "league") -> pd.DataFrame:
    """Season x league (or tier) share of all paid fees, as buyer (side='to') or seller ('from')."""
    col = f"{side}_{by}"
    t = df_paid.pivot_table(index="season", columns=col, values="transfer_fee", aggfunc="sum", fill_value=0)
    return t.div(t.sum(axis=1), axis=0)


# ---------------------------------------------------------------- heavy tails

def fit_heavy_tail(values, name: str = "") -> dict:
    """Fit a power law to the tail of a positive distribution and compare with alternatives.

    Uses Clauset-Shalizi-Newman: xmin chosen by minimising the KS distance; then
    log-likelihood ratio tests R (positive = power law favoured) with p-values.
    """
    import powerlaw

    x = np.asarray([v for v in values if v > 0], dtype=float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fit = powerlaw.Fit(x, discrete=False, verbose=False)
        r_ln, p_ln = fit.distribution_compare("power_law", "lognormal", normalized_ratio=True)
        r_ex, p_ex = fit.distribution_compare("power_law", "exponential", normalized_ratio=True)
    return {
        "series": name, "n": len(x), "alpha": fit.power_law.alpha, "xmin": fit.power_law.xmin,
        "n_tail": int((x >= fit.power_law.xmin).sum()),
        "R_vs_lognormal": r_ln, "p_vs_lognormal": p_ln,
        "R_vs_exponential": r_ex, "p_vs_exponential": p_ex,
        "_fit": fit,
    }


# ---------------------------------------------------------------- communities

def undirected_weighted(G: nx.DiGraph, weight: str = "share") -> nx.Graph:
    """Symmetrise: w(u,v) = w(u->v) + w(v->u). Louvain needs an undirected graph."""
    U = nx.Graph()
    U.add_nodes_from(G.nodes(data=True))
    for u, v, d in G.edges(data=True):
        w = d[weight]
        if U.has_edge(u, v):
            U[u][v]["weight"] += w
        else:
            U.add_edge(u, v, weight=w)
    return U


def louvain(G: nx.DiGraph, n_runs: int = 10, seed: int = SEED) -> tuple[list[set], float]:
    """Best-of-n Louvain partition (Louvain is randomised) on the symmetrised fee-share graph."""
    U = undirected_weighted(G)
    best, best_q = None, -1.0
    for i in range(n_runs):
        parts = nx.community.louvain_communities(U, weight="weight", seed=seed + i)
        q = nx.community.modularity(U, parts, weight="weight")
        if q > best_q:
            best, best_q = parts, q
    return sorted(best, key=len, reverse=True), best_q


def labels_from_parts(parts: list[set]) -> dict:
    return {n: i for i, p in enumerate(parts) for n in p}


def nmi_between(part_a: dict, part_b: dict) -> float:
    """NMI of two partitions restricted to the nodes they share."""
    common = sorted(set(part_a) & set(part_b))
    if len(common) < 2:
        return np.nan
    return normalized_mutual_info_score([part_a[n] for n in common], [part_b[n] for n in common])


def nmi_with_attribute(G: nx.DiGraph, part: dict, attr: str) -> float:
    """How well do communities match a node attribute (e.g. country)? Unknown labels excluded."""
    vals = nx.get_node_attributes(G, attr)
    nodes = [n for n in part if vals.get(n) not in (None, "", "Unknown")]
    return normalized_mutual_info_score([part[n] for n in nodes], [vals[n] for n in nodes])


def modularity_of_attribute(G: nx.DiGraph, attr: str) -> float:
    """Modularity of the partition given by a node attribute (e.g. country)."""
    U = undirected_weighted(G)
    groups: dict = {}
    for n, a in nx.get_node_attributes(G, attr).items():
        groups.setdefault(a or "Unknown", set()).add(n)
    return nx.community.modularity(U, list(groups.values()), weight="weight")


def best_modularity(U: nx.Graph, weight: str | None = "weight", n_runs: int = 5, seed: int = SEED) -> float:
    return max(
        nx.community.modularity(U, nx.community.louvain_communities(U, weight=weight, seed=seed + i), weight=weight)
        for i in range(n_runs)
    )


def modularity_vs_null(G: nx.DiGraph, weighted: bool, reps: int = 10, n_runs: int = 3,
                       seed: int = SEED) -> dict:
    """Is the community structure stronger than in a random network with the same degrees?

    Null model = configuration model by double edge swaps (5 swaps per edge), which keeps
    every club's degree. In the weighted version the observed fee weights are shuffled
    over the rewired edges, so the null also keeps the weight distribution but places the
    money at random. Sparse random graphs score high Q too (Guimerà et al. 2004), so only
    the difference to the null is meaningful.
    """
    U = undirected_weighted(G)
    if not weighted:
        for *_, d in U.edges(data=True):
            d["weight"] = 1.0
    q_obs = best_modularity(U, n_runs=n_runs * 2, seed=seed)
    rng = np.random.default_rng(seed)
    w = np.array([d["weight"] for *_, d in U.edges(data=True)])
    E = U.number_of_edges()
    qs = []
    for r in range(reps):
        R = U.copy()
        nx.double_edge_swap(R, nswap=5 * E, max_tries=100 * E, seed=int(rng.integers(1e9)))
        rng.shuffle(w)
        for (u, v), x in zip(R.edges(), w):
            R[u][v]["weight"] = float(x)
        qs.append(best_modularity(R, n_runs=n_runs, seed=seed + r))
    q_null, sd = float(np.mean(qs)), float(np.std(qs))
    return {"Q": q_obs, "Q_null": q_null, "Q_null_sd": sd, "dQ": q_obs - q_null,
            "z": (q_obs - q_null) / sd if sd else np.nan}


def subsampled_communities(df_paid_season: pd.DataFrame, n_transfers: int, reps: int = 20,
                           seed: int = SEED) -> pd.DataFrame:
    """Size control: rebuild the season network from `n_transfers` randomly drawn paid transfers
    and recompute Louvain Q and NMI(communities, country). Removes the effect of network size."""
    from .build import club_graph

    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(reps):
        sub = df_paid_season.sample(n_transfers, random_state=int(rng.integers(1e9)))
        G = club_graph(sub)
        parts, q = louvain(G, n_runs=3)
        rows.append({"Q": q, "nmi_country": nmi_with_attribute(G, labels_from_parts(parts), "country")})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- trend test

def trend(series: pd.Series) -> dict:
    """Kendall's tau of a metric against season (non-parametric monotonic trend, n=11),
    plus the OLS slope per season for scale."""
    s = series.dropna()
    x = np.asarray(s.index, dtype=float)
    tau, p = stats.kendalltau(x, s.values)
    slope = np.polyfit(x, s.values, 1)[0]
    return {"tau": tau, "p_value": p, "slope_per_season": slope,
            "first": s.iloc[0], "last": s.iloc[-1]}


def season_start(period: str) -> int:
    return 2000 + int(period[2:4])
