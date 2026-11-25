"""RQ3 - what drives a transfer? Homophily and edge prediction.

Part A - homophily / assortative mixing
    For a categorical attribute (country, tier, league) we build the mixing matrix e_ij =
    share of transfers (or of fees) going from group i to group j, using each club's label
    *at the time of the transfer*. Newman's assortativity coefficient
        r = (Tr e - ||e^2||) / (1 - ||e^2||)
    is 1 if all trade is within groups, 0 if mixing is random given group sizes.
    Null model ("stub matching"): within each season, the buying club of every transfer is
    shuffled. Every club keeps its number of purchases and sales, the fee stays on its
    transfer, but who-buys-from-whom is random. Observed within-group share is compared with
    the null distribution.

Part B - edge prediction (temporal split, no leakage)
    Candidate pairs: ordered pairs (u, v) of clubs active in the feature window.
    Label: u -> v has >= 1 paid transfer in the target window.
    Training : features from 2015/16-2018/19, labels from 2019/20-2021/22
    Testing  : features from 2015/16-2021/22, labels from 2022/23-2025/26
    Features are computed only from the feature window.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import networkx as nx
import scipy.sparse as sp
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEED = 42

# ================================================================ Part A: homophily

def mixing_matrix(df: pd.DataFrame, attr: str, weight: str | None = None) -> pd.DataFrame:
    """Rows = seller group, columns = buyer group, entries sum to 1."""
    d = df.dropna(subset=[f"from_{attr}", f"to_{attr}"])
    d = d[(d[f"from_{attr}"] != "Unknown") & (d[f"to_{attr}"] != "Unknown")]
    w = d[weight] if weight else pd.Series(1.0, index=d.index)
    m = pd.crosstab(d[f"from_{attr}"], d[f"to_{attr}"], values=w, aggfunc="sum").fillna(0)
    groups = sorted(set(m.index) | set(m.columns))
    m = m.reindex(index=groups, columns=groups, fill_value=0)
    return m / m.to_numpy().sum()


def assortativity(e: pd.DataFrame) -> float:
    E = e.to_numpy()
    a, b = E.sum(axis=1), E.sum(axis=0)
    ab = (a * b).sum()
    return (np.trace(E) - ab) / (1 - ab)


def within_share(df: pd.DataFrame, attr: str, weight: str | None = None) -> float:
    return float(np.trace(mixing_matrix(df, attr, weight).to_numpy()))


def shuffle_buyers(df: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Null model: permute the buying side (club + its labels) among transfers of the same season."""
    out = df.copy()
    to_cols = [c for c in df.columns if c.startswith("to_")]
    for _, idx in df.groupby("season").groups.items():
        perm = rng.permutation(len(idx))
        out.loc[idx, to_cols] = df.loc[idx, to_cols].to_numpy()[perm]
    return out


def homophily_test(df: pd.DataFrame, attr: str, weight: str | None = None, reps: int = 200,
                   seed: int = SEED) -> dict:
    """Observed vs null within-group share and assortativity for one attribute."""
    rng = np.random.default_rng(seed)
    obs_share = within_share(df, attr, weight)
    obs_r = assortativity(mixing_matrix(df, attr, weight))
    null_share, null_r = [], []
    for _ in range(reps):
        nd = shuffle_buyers(df, rng)
        null_share.append(within_share(nd, attr, weight))
        null_r.append(assortativity(mixing_matrix(nd, attr, weight)))
    null_share, null_r = np.array(null_share), np.array(null_r)
    return {
        "attr": attr, "weighted": weight is not None,
        "within_obs": obs_share, "within_null": null_share.mean(), "within_null_sd": null_share.std(),
        "ratio": obs_share / null_share.mean(),
        "r_obs": obs_r, "r_null": null_r.mean(), "r_null_sd": null_r.std(),
        "z": (obs_r - null_r.mean()) / null_r.std(),
        "p_value": (np.sum(null_r >= obs_r) + 1) / (reps + 1),
    }


# ================================================================ Part B: edge prediction

FEATURES = [
    "same_country", "same_league", "same_tier",
    "past_fee_log", "past_count", "reverse_tie",
    "common_neighbours", "jaccard", "adamic_adar", "pref_attachment_log",
    "seller_received_log", "buyer_spent_log", "pagerank_gap",
]
FEATURE_LABELS = {
    "same_country": "same country", "same_league": "same league", "same_tier": "same tier",
    "past_fee_log": "past fee u→v (log)", "past_count": "past transfers u→v",
    "reverse_tie": "past tie v→u", "common_neighbours": "common neighbours",
    "jaccard": "Jaccard", "adamic_adar": "Adamic–Adar",
    "pref_attachment_log": "preferential attachment (log)",
    "seller_received_log": "seller's sales (log €)", "buyer_spent_log": "buyer's spending (log €)",
    "pagerank_gap": "prestige gap (log PR buyer / seller)",
}


def pair_features(G: nx.DiGraph) -> tuple[pd.DataFrame, list]:
    """All ordered pairs (u, v), u != v, of nodes in G with link-prediction features.

    Topological features use the undirected, unweighted neighbourhood (classic heuristics);
    preferential attachment uses direction: out-degree of the seller x in-degree of the buyer.
    """
    nodes = list(G.nodes)
    n = len(nodes)
    idx = {c: i for i, c in enumerate(nodes)}
    W = nx.to_scipy_sparse_array(G, nodelist=nodes, weight="weight", format="csr")
    Cn = nx.to_scipy_sparse_array(G, nodelist=nodes, weight="count", format="csr")
    A = (W > 0).astype(float)
    U = ((A + A.T) > 0).astype(float)
    deg = np.asarray(U.sum(axis=1)).ravel()
    cn = (U @ U).toarray()
    union = deg[:, None] + deg[None, :] - cn
    jac = np.divide(cn, union, out=np.zeros_like(cn), where=union > 0)
    inv_log = np.where(deg > 1, 1 / np.log(np.maximum(deg, 2)), 0.0)
    aa = (U @ sp.diags(inv_log) @ U).toarray()
    out_deg = np.asarray(A.sum(axis=1)).ravel()
    in_deg = np.asarray(A.sum(axis=0)).ravel()
    received = np.asarray(W.sum(axis=1)).ravel()
    spent = np.asarray(W.sum(axis=0)).ravel()
    pr = nx.pagerank(G, weight="weight")
    pr = np.array([pr[c] for c in nodes])
    Wd, Cd = W.toarray(), Cn.toarray()

    attrs = {a: np.array([G.nodes[c].get(a, "") for c in nodes]) for a in ("country", "league", "tier")}
    ui, vi = np.where(~np.eye(n, dtype=bool))

    def same(a):
        x = attrs[a]
        known = (x[ui] != "") & (x[ui] != "Unknown") & (x[vi] != "") & (x[vi] != "Unknown")
        return ((x[ui] == x[vi]) & known).astype(np.int8)

    F = pd.DataFrame({
        "u": np.array(nodes)[ui], "v": np.array(nodes)[vi],
        "same_country": same("country"), "same_league": same("league"), "same_tier": same("tier"),
        "past_fee_log": np.log1p(Wd[ui, vi] / 1e6).astype(np.float32),
        "past_count": Cd[ui, vi].astype(np.float32),
        "reverse_tie": (Wd[vi, ui] > 0).astype(np.int8),
        "common_neighbours": cn[ui, vi].astype(np.float32),
        "jaccard": jac[ui, vi].astype(np.float32),
        "adamic_adar": aa[ui, vi].astype(np.float32),
        "pref_attachment_log": np.log1p(out_deg[ui] * in_deg[vi]).astype(np.float32),
        "seller_received_log": np.log1p(received[ui] / 1e6).astype(np.float32),
        "buyer_spent_log": np.log1p(spent[vi] / 1e6).astype(np.float32),
        "pagerank_gap": np.log(pr[vi] / pr[ui]).astype(np.float32),
    })
    return F, nodes


def label_pairs(F: pd.DataFrame, target: pd.DataFrame) -> np.ndarray:
    """1 if the pair has >= 1 paid transfer u -> v in the target window."""
    pos = set(zip(target.loc[target["is_paid"], "from_club_id"], target.loc[target["is_paid"], "to_club_id"]))
    return np.fromiter(((u, v) in pos for u, v in zip(F["u"], F["v"])), dtype=np.int8, count=len(F))


def sample_training(F: pd.DataFrame, y: np.ndarray, neg_per_pos: int = 20, seed: int = SEED):
    """All positives + random negatives (case-control sampling keeps training fast).
    Ranking metrics (AUC, AP on the full test set) are unaffected by this rebalancing."""
    rng = np.random.default_rng(seed)
    pos = np.where(y == 1)[0]
    neg = np.where(y == 0)[0]
    neg = rng.choice(neg, min(len(neg), neg_per_pos * len(pos)), replace=False)
    idx = np.concatenate([pos, neg])
    return F.iloc[idx], y[idx]


def models() -> dict:
    return {
        "logistic regression": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0)),
        "random forest": RandomForestClassifier(n_estimators=400, min_samples_leaf=20, n_jobs=-1,
                                                random_state=SEED),
    }


def precision_at_k(y: np.ndarray, score: np.ndarray, k: int) -> float:
    top = np.argpartition(-score, k)[:k]
    return float(y[top].mean())


def evaluate(y: np.ndarray, score: np.ndarray, k: int) -> dict:
    return {"ROC_AUC": roc_auc_score(y, score), "avg_precision": average_precision_score(y, score),
            f"precision@{k}": precision_at_k(y, score, k), "base_rate": float(y.mean())}


FEATURE_GROUPS = {
    "Homophily (same country / league / tier)": ["same_country", "same_league", "same_tier"],
    "Tie history (past deals, either direction)": ["past_fee_log", "past_count", "reverse_tie"],
    "Network proximity (shared partners)": ["common_neighbours", "jaccard", "adamic_adar"],
    "Activity / size (rich-get-richer)": ["pref_attachment_log", "seller_received_log", "buyer_spent_log"],
    "Prestige gap (PageRank)": ["pagerank_gap"],
}


def group_ablation(F_train: pd.DataFrame, y_train: np.ndarray, F_test: pd.DataFrame, y_test: np.ndarray,
                   model_name: str = "logistic regression", k: int = 1000) -> pd.DataFrame:
    """Average precision on the test window for: all features, each group alone, all minus each group.
    'drop' = how much AP is lost without the group (unique contribution);
    'alone' = how much the group achieves by itself (total association)."""
    Xs, ys = sample_training(F_train[FEATURES], y_train)

    def ap(cols):
        m = models()[model_name]
        m.fit(Xs[cols], ys)
        return average_precision_score(y_test, m.predict_proba(F_test[cols])[:, 1])

    full = ap(FEATURES)
    rows = []
    for g, cols in FEATURE_GROUPS.items():
        rest = [c for c in FEATURES if c not in cols]
        rows.append({"group": g, "AP_alone": ap(cols), "AP_without": ap(rest)})
    out = pd.DataFrame(rows).set_index("group")
    out["AP_drop_without"] = full - out["AP_without"]
    out.attrs["AP_full"] = full
    return out


def importance(model, X: pd.DataFrame, y: np.ndarray, reps: int = 5, seed: int = SEED) -> pd.DataFrame:
    r = permutation_importance(model, X, y, scoring="average_precision", n_repeats=reps,
                               random_state=seed, n_jobs=-1)
    return pd.DataFrame({"mean": r.importances_mean, "std": r.importances_std},
                        index=X.columns).sort_values("mean", ascending=False)
