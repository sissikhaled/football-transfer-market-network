"""RQ2 - club roles in the transfer network.

For every club in every era we compute role features from the fee-weighted club network
(edge u -> v = player moved u -> v; weight = fee):

* volume          spent + received (strength in + out), log10 €m
* balance         (spent - received) / volume: +1 pure buyer, -1 pure seller
* PageRank        fee-weighted, following the player: high = destination of players coming
                  from other important destinations ("prestige")
* HITS hub        fee-weighted: a good hub sends players to good authorities (big buyers),
                  i.e. a supplier of the elite. (Authority ~ buying, highly correlated with
                  spending, so it is reported but not used for clustering.)
* betweenness     directed, UNWEIGHTED: share of shortest player paths A -> X -> C through X.
                  A stepping-stone club buys from one set of clubs and sells on to another.
                  Weighted betweenness with distance 1/fee was tested and rejected: it makes
                  big-fee edges "short", so every path runs through the richest buyers and the
                  measure duplicates spending (see notebook 04).
* participation   1 - sum_c (w_ic / w_i)^2 over Louvain communities c (Guimerà & Amaral):
                  0 = all trade inside one community, high = trade spread across communities
                  (a bridge between communities, cf. weak ties).

Clubs with at least €10m volume and 3 paid transfers in the era are clustered with k-means
on standardised features (k chosen by silhouette). Smaller clubs are labelled "Peripheral".
One k-means model is fitted on all club-eras together, so a role means the same in every era
and clubs can be followed across eras.
"""
from __future__ import annotations

import networkx as nx
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from . import metrics as M
from .config import ERAS

MIN_VOLUME = 10e6
MIN_TRANSFERS = 3
FEATURES = ["log_volume", "balance", "log_pagerank", "log_hub", "log_betweenness", "participation"]
SEED = 42


def participation(G: nx.DiGraph, labels: dict) -> dict:
    U = M.undirected_weighted(G, "weight")
    out = {}
    for n in U:
        by_c: dict = {}
        total = 0.0
        for _, v, d in U.edges(n, data=True):
            by_c[labels[v]] = by_c.get(labels[v], 0.0) + d["weight"]
            total += d["weight"]
        out[n] = 1 - sum((x / total) ** 2 for x in by_c.values()) if total else 0.0
    return out


def club_features(G: nx.DiGraph, era: str) -> pd.DataFrame:
    s = M.strengths(G)
    pr = nx.pagerank(G, weight="weight")
    hub, auth = nx.hits(G, max_iter=2000)          # uses the 'weight' edge attribute
    btw = nx.betweenness_centrality(G, normalized=True)
    H = G.copy()
    for *_, d in H.edges(data=True):
        d["dist"] = 1e6 / d["weight"]
    btw_w = nx.betweenness_centrality(H, weight="dist", normalized=True)
    parts, _ = M.louvain(G)
    lab = M.labels_from_parts(parts)
    part = participation(G, lab)
    df = pd.DataFrame({
        "era": era, "club_id": list(G.nodes),
        "name": [G.nodes[n]["name"] for n in G], "league": [G.nodes[n]["league"] for n in G],
        "country": [G.nodes[n]["country"] for n in G], "tier": [G.nodes[n]["tier"] for n in G],
        "spent": s["spent"].reindex(G.nodes).values, "received": s["received"].reindex(G.nodes).values,
        "n_transfers": (s["in_degree"] + s["out_degree"]).reindex(G.nodes).values,
        "pagerank": [pr[n] for n in G], "hub": [hub[n] for n in G], "authority": [auth[n] for n in G],
        "betweenness": [btw[n] for n in G], "betweenness_weighted": [btw_w[n] for n in G],
        "participation": [part[n] for n in G], "community": [lab[n] for n in G],
    })
    df["volume"] = df["spent"] + df["received"]
    df["net_spend"] = df["spent"] - df["received"]
    return df


def all_features(graphs_by_era: dict[str, nx.DiGraph]) -> pd.DataFrame:
    X = pd.concat([club_features(G, era) for era, G in graphs_by_era.items()], ignore_index=True)
    X["active"] = (X["volume"] >= MIN_VOLUME) & (X["n_transfers"] >= MIN_TRANSFERS)
    return X


def feature_matrix(X: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "log_volume": np.log10(X["volume"] / 1e6),
        "balance": (X["spent"] - X["received"]) / X["volume"],
        "log_pagerank": np.log10(X["pagerank"]),
        "log_hub": np.log10(X["hub"] + 1e-6),
        "log_betweenness": np.log10(X["betweenness"] + 1e-5),
        "participation": X["participation"],
    }, index=X.index)


def choose_k(Z: np.ndarray, ks=range(3, 9)) -> pd.Series:
    return pd.Series({k: silhouette_score(Z, KMeans(k, n_init=50, random_state=SEED).fit_predict(Z)) for k in ks},
                     name="silhouette")


def fit_roles(X: pd.DataFrame, k: int) -> tuple[pd.DataFrame, KMeans, StandardScaler, pd.DataFrame]:
    """Cluster active club-eras. Returns X with a `cluster` column, the model, scaler and
    standardised centroids (one row per cluster)."""
    A = X[X["active"]]
    F = feature_matrix(A)
    scaler = StandardScaler().fit(F)
    Z = scaler.transform(F)
    km = KMeans(k, n_init=50, random_state=SEED).fit(Z)
    X = X.copy()
    X["cluster"] = -1
    X.loc[A.index, "cluster"] = km.labels_
    centroids = pd.DataFrame(km.cluster_centers_, columns=F.columns)
    centroids["n"] = np.bincount(km.labels_)
    return X, km, scaler, centroids


def name_roles(centroids: pd.DataFrame) -> dict[int, str]:
    """Name clusters from their standardised centroids (rules written after inspecting them):
    the highest-volume cluster = Core hub; the most buyer-heavy of the rest = Pure buyer;
    the lowest PageRank of the rest = Talent exporter; the remaining one = Mid-market trader."""
    c = centroids.copy()
    names = {}
    elite = c["log_volume"].idxmax(); names[elite] = "Core hub"
    rest = c.drop(index=elite)
    buyer = rest["balance"].idxmax(); names[buyer] = "Pure buyer"
    rest = rest.drop(index=buyer)
    exporter = rest["log_pagerank"].idxmin(); names[exporter] = "Talent exporter"
    for i in rest.index.drop(exporter):
        names[i] = "Mid-market trader"
    return names


def stability(X: pd.DataFrame, k: int, reps: int = 20, frac: float = 0.8) -> pd.DataFrame:
    """Is the partition stable? ARI vs the reference solution for (a) different k-means seeds
    on all data, (b) 80% subsamples (compared on the subsampled clubs)."""
    A = X[X["active"]]
    Z = StandardScaler().fit_transform(feature_matrix(A))
    ref = KMeans(k, n_init=50, random_state=SEED).fit_predict(Z)
    rng = np.random.default_rng(SEED)
    rows = []
    for r in range(reps):
        seed_lab = KMeans(k, n_init=1, random_state=int(rng.integers(1e9))).fit_predict(Z)
        idx = rng.choice(len(Z), int(frac * len(Z)), replace=False)
        sub_lab = KMeans(k, n_init=10, random_state=int(rng.integers(1e9))).fit_predict(Z[idx])
        rows.append({"ari_seed": adjusted_rand_score(ref, seed_lab),
                     "ari_subsample": adjusted_rand_score(ref[idx], sub_lab)})
    return pd.DataFrame(rows)


def transitions(X: pd.DataFrame, role_col: str = "role") -> dict[tuple[str, str], pd.DataFrame]:
    """Role transition counts between consecutive eras. Clubs absent from an era (no paid
    transfer) are 'Absent'; present but below the activity threshold are 'Peripheral'."""
    eras = list(ERAS)
    wide = X.pivot_table(index="club_id", columns="era", values=role_col, aggfunc="first")
    wide = wide.reindex(columns=eras).fillna("Absent")
    return {(a, b): pd.crosstab(wide[a], wide[b]) for a, b in zip(eras, eras[1:])}
