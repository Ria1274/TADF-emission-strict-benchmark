"""
tadf_tools.py
Shared settings and helper functions for the TADF emission-energy project.

Every notebook imports this file, so all experiments use exactly the same
settings, the same data files and the same way of scoring a model.
"""

from pathlib import Path
import math

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import sparse

from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.feature_selection import VarianceThreshold
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------------------
# Fixed settings (never tuned on test data)
# ---------------------------------------------------------------------------
SEED = 42
N_FOLDS = 5
SIM_CUTOFF = 0.65
RIDGE_ALPHA = 1.0
MORGAN_RADIUS = 2
MORGAN_BITS = 2048
RDKIT_FP_MIN_PATH = 4
RDKIT_FP_MAX_PATH = 10
RDKIT_FP_BITS = 65536
FOREST_TREES = 300
INTERVAL_TARGET = 0.90
ADAPTIVE_OFFSET = 0.1

EV_NM = 1239.842          # E (eV) = 1239.842 / wavelength (nm)
SPLITS_CV = ["A", "B", "C", "D", "E"]
SPLIT_NAMES = {
    "H": "Huang's split (their train+val vs their test)",
    "A": "Random",
    "B": "Scaffold (Bemis-Murcko)",
    "C": "Similarity (Tanimoto >= 0.65, chained)",
    "D": "Publication (shared paper, chained)",
    "E": "Publication + similarity (strictest)",
}

SETTINGS = [
    ("SEED", SEED, "random seed, so every shuffle and every forest is repeatable"),
    ("N_FOLDS", N_FOLDS, "the molecules are cut into 5 piles; each pile is the test set once"),
    ("SIM_CUTOFF", SIM_CUTOFF, "two molecules with Morgan Tanimoto similarity >= 0.65 count as near-copies"),
    ("RIDGE_ALPHA", RIDGE_ALPHA, "strength of the ridge penalty; the same for every ridge model, never tuned on test data"),
    ("MORGAN_RADIUS", MORGAN_RADIUS, "Morgan fingerprint looks up to 2 bonds around each atom"),
    ("MORGAN_BITS", MORGAN_BITS, "Morgan fingerprint length (number of on/off boxes)"),
    ("RDKIT_FP", f"minPath {RDKIT_FP_MIN_PATH}, maxPath {RDKIT_FP_MAX_PATH}, {RDKIT_FP_BITS} bits",
     "RDKit path fingerprint with Huang and Cole's setting (chains of 4 to 10 atoms)"),
    ("FOREST_TREES", FOREST_TREES, "number of decision trees in every random forest"),
    ("INTERVAL_TARGET", INTERVAL_TARGET, "prediction intervals should contain the true value 90% of the time"),
    ("ADAPTIVE_OFFSET", ADAPTIVE_OFFSET, "small number added to the adaptive interval scale (a modelling choice)"),
]


def print_settings():
    """Print every fixed setting with a one-line explanation."""
    print("Fixed project settings (from common/tadf_tools.py)")
    print("-" * 60)
    for name, value, why in SETTINGS:
        print(f"{name:16s} = {str(value):32s} # {why}")


# ---------------------------------------------------------------------------
# Paths and loaders
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def figures_dir(folder):
    """Return (and create) the figures/ folder inside an experiment folder."""
    p = ROOT / folder / "figures"
    p.mkdir(parents=True, exist_ok=True)
    return p


def load_molecules():
    return pd.read_csv(DATA / "molecules.csv")


def load_rdkit_fp():
    return sparse.load_npz(DATA / "rdkit_fp.npz").tocsr()


def load_morgan():
    return np.load(DATA / "morgan.npy")


def load_descriptors(kind):
    """kind = 'generic', 'physics' or 'all'. Returns a DataFrame (one row per molecule)."""
    df = pd.read_csv(DATA / f"desc_{kind}.csv")
    return df.drop(columns=["mol_id"])


def load_similarity():
    return np.load(DATA / "similarity.npy")


def load_splits():
    return pd.read_csv(DATA / "splits.csv")


def load_nearest_similarity():
    return pd.read_csv(DATA / "nearest_similarity.csv")


FEATURE_NAMES = {
    "rdkit_fp": "RDKit path fingerprint (65,536 bits)",
    "morgan": "Morgan fingerprint (2048 bits)",
    "generic": "12 generic descriptors",
    "physics": "20 physics-guided descriptors",
    "all": "all RDKit descriptors (constant ones dropped)",
}


def load_features(features):
    """Return the feature matrix for 'rdkit_fp', 'morgan', 'generic', 'physics' or 'all'."""
    if features == "rdkit_fp":
        return load_rdkit_fp()
    if features == "morgan":
        return load_morgan().astype(np.float64)
    if features in ("generic", "physics", "all"):
        return load_descriptors(features)
    raise ValueError(f"unknown features: {features}")


def is_descriptor(features):
    return features in ("generic", "physics", "all")


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
def make_model(model, features):
    """Build a fresh, unfitted model. Every step is fitted on training data only."""
    if model == "median":
        return DummyRegressor(strategy="median")
    if model == "ridge":
        if is_descriptor(features):
            return Pipeline([
                ("impute", SimpleImputer(strategy="median")),
                ("drop_constant", VarianceThreshold(0.0)),
                ("scale", StandardScaler()),
                ("ridge", Ridge(alpha=RIDGE_ALPHA)),
            ])
        return Ridge(alpha=RIDGE_ALPHA)
    if model == "forest":
        forest = RandomForestRegressor(n_estimators=FOREST_TREES, random_state=SEED, n_jobs=-1)
        if is_descriptor(features):
            return Pipeline([("impute", SimpleImputer(strategy="median")), ("forest", forest)])
        return forest
    raise ValueError(f"unknown model: {model}")


def _rows(X, idx):
    if isinstance(X, pd.DataFrame):
        return X.iloc[idx]
    return X[idx]


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------
def _paper_sets(mols):
    return [set(str(p).split(";")) for p in mols["papers"]]


def evaluate(split, features, model, verbose=True):
    """
    Score one model with one feature set on one split.

    split 'H'       : one evaluation, Huang's train+val -> Huang's test.
    split 'A'...'E' : 5 rounds; train on 4 piles, predict the 5th.

    Returns a dict with per-molecule predictions, overall MAE (eV),
    approximate MAE in nm, median nearest-training similarity, the share of
    test molecules with a near-copy (>= SIM_CUTOFF) in training, and the share
    of test molecules whose source paper also appears in training.
    """
    mols = load_molecules()
    splits = load_splits()
    nearest = load_nearest_similarity()
    X = load_features(features)
    y = mols["eV"].to_numpy()
    papers = _paper_sets(mols)

    if split == "H":
        test_mask = (splits["H"] == "test").to_numpy()
        rounds = [(np.where(~test_mask)[0], np.where(test_mask)[0], "H")]
    else:
        piles = splits[split].to_numpy()
        rounds = [(np.where(piles != k)[0], np.where(piles == k)[0], k) for k in range(N_FOLDS)]

    records, round_rows = [], []
    for train_idx, test_idx, label in rounds:
        m = make_model(model, features)
        m.fit(_rows(X, train_idx), y[train_idx])
        pred = m.predict(_rows(X, test_idx))
        err = np.abs(pred - y[test_idx])
        train_papers = set().union(*[papers[i] for i in train_idx])
        for i, p, e in zip(test_idx, pred, err):
            records.append({
                "mol_id": int(mols["mol_id"].iloc[i]),
                "round": label,
                "measured_eV": y[i],
                "predicted_eV": p,
                "abs_error_eV": e,
                "nearest_train_sim": nearest[split].iloc[i],
                "paper_in_training": bool(papers[i] & train_papers),
            })
        round_rows.append({"round": label, "n_train": len(train_idx), "n_test": len(test_idx),
                           "MAE_eV": err.mean()})
        if verbose:
            name = "Huang test" if label == "H" else f"round {label + 1} (pile {label} tested)"
            print(f"  {name:28s} train = {len(train_idx):3d}  test = {len(test_idx):3d}  MAE = {err.mean():.3f} eV")

    pred = pd.DataFrame(records).sort_values("mol_id").reset_index(drop=True)
    mae = pred["abs_error_eV"].mean()
    res = {
        "split": split, "features": features, "model": model,
        "predictions": pred,
        "rounds": pd.DataFrame(round_rows),
        "mae": mae,
        "mae_nm": ev_to_nm(mae),
        "median_nn_sim": pred["nearest_train_sim"].median(),
        "share_near_copy": (pred["nearest_train_sim"] >= SIM_CUTOFF).mean(),
        "share_paper_seen": pred["paper_in_training"].mean(),
        "n_test": len(pred),
    }
    if verbose:
        print(f"  Overall MAE = {mae:.3f} eV  (about {res['mae_nm']:.0f} nm at 500 nm)")
        print(f"  Median nearest-training similarity = {res['median_nn_sim']:.3f}")
    return res


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def ev_to_nm(delta_e, wavelength=500.0):
    """Approximate wavelength error (nm) for an energy error (eV) near 500 nm:
    delta_lambda = lambda^2 / 1240 * delta_E."""
    return wavelength ** 2 / 1240.0 * delta_e


def parity_plot(res, title, path=None, ax=None):
    """Predicted vs measured energy with the y = x line."""
    pred = res["predictions"]
    if ax is None:
        fig, ax = plt.subplots(figsize=(4.6, 4.6))
    else:
        fig = ax.figure
    lo = min(pred["measured_eV"].min(), pred["predicted_eV"].min()) - 0.05
    hi = max(pred["measured_eV"].max(), pred["predicted_eV"].max()) + 0.05
    ax.plot([lo, hi], [lo, hi], color="0.4", lw=1, ls="--", label="y = x (perfect)")
    ax.scatter(pred["measured_eV"], pred["predicted_eV"], s=14, alpha=0.65, color="#2a6fb0", edgecolor="none")
    ax.set_xlim(lo, hi)
    ax.set_ylim(lo, hi)
    ax.set_aspect("equal")
    ax.set_xlabel("Measured emission energy (eV)")
    ax.set_ylabel("Predicted emission energy (eV)")
    ax.set_title(f"{title}\nMAE = {res['mae']:.3f} eV, n = {res['n_test']}", fontsize=10)
    ax.legend(loc="upper left", fontsize=8, frameon=False)
    fig.tight_layout()
    if path is not None:
        fig.savefig(path, dpi=200)
    return fig


def comparison_table(results):
    """One row per split: MAE, nm error, similarity and leakage numbers."""
    rows = []
    for split, r in results.items():
        rows.append({
            "split": split,
            "split_name": SPLIT_NAMES[split],
            "n_test": r["n_test"],
            "MAE_eV": round(r["mae"], 4),
            "MAE_nm_approx": round(r["mae_nm"], 1),
            "median_nearest_train_sim": round(r["median_nn_sim"], 3),
            "share_near_copy_in_train": round(r["share_near_copy"], 3),
            "share_paper_in_train": round(r["share_paper_seen"], 3),
        })
    return pd.DataFrame(rows)


def comparison_bar_chart(table, title, path=None, baseline=None):
    """Bar chart of MAE per split, with median nearest-training similarity written on each bar."""
    fig, ax = plt.subplots(figsize=(7, 4))
    colors = ["#888888" if s == "H" else "#2a6fb0" for s in table["split"]]
    bars = ax.bar(table["split"], table["MAE_eV"], color=colors, width=0.62)
    for b, sim in zip(bars, table["median_nearest_train_sim"]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.004, f"{b.get_height():.3f}\n(sim {sim:.2f})",
                ha="center", va="bottom", fontsize=8)
    if baseline is not None:
        ax.axhline(baseline, color="#c0392b", lw=1, ls="--", label="median ruler, split E (Experiment 0)")
        ax.legend(frameon=False, fontsize=8)
    ax.set_ylabel("Mean absolute error (eV)")
    ax.set_xlabel("Split (easy A, B  ->  strict C, D, E)")
    ax.set_title(title, fontsize=10)
    top = table["MAE_eV"].max() if baseline is None else max(table["MAE_eV"].max(), baseline)
    ax.set_ylim(0, top * 1.3)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    if path is not None:
        fig.savefig(path, dpi=200)
    return fig


def save_results(results, folder, tag):
    """Save the comparison table and per-molecule predictions as CSV files."""
    fig_dir = figures_dir(folder)
    table = comparison_table(results)
    table.insert(0, "experiment", tag)
    table.to_csv(fig_dir / f"results_{tag}.csv", index=False)
    all_pred = []
    for split, r in results.items():
        p = r["predictions"].copy()
        p.insert(0, "split", split)
        all_pred.append(p)
    pd.concat(all_pred).to_csv(fig_dir / f"predictions_{tag}.csv", index=False)
    return table


def load_results(folder, tag):
    """Load a results table saved by another experiment notebook (None if it has not been run yet)."""
    path = ROOT / folder / "figures" / f"results_{tag}.csv"
    return pd.read_csv(path) if path.exists() else None


# ---------------------------------------------------------------------------
# Physics-guided descriptor groups (used in Experiments 3 and 4)
# expected_sign = direction physics expects for the emission ENERGY:
#   -1: more of this -> lower energy (redder), +1: higher energy (bluer), 0: unclear
# ---------------------------------------------------------------------------
PHYSICS_DESCRIPTORS = [
    # (descriptor, physical factor, expected sign, short reason)
    ("fr_aniline", "Donor strength", -1, "aryl amine donors raise the donor level, shrinking the CT gap"),
    ("NumAliphaticHeterocycles", "Donor strength", -1, "phenoxazine/phenothiazine/acridan-type strong donors have a non-aromatic central ring"),
    ("fr_ether", "Donor strength", -1, "ether oxygen (e.g. in phenoxazine, methoxy) donates electrons"),
    ("MinPartialCharge", "Donor strength", +1, "a more negative minimum charge means a richer donor site, so larger value = weaker donor = bluer"),
    ("NumHAcceptors", "Acceptor strength", -1, "more electron-accepting heteroatoms deepen the acceptor level"),
    ("fr_Ar_N", "Acceptor strength", -1, "aromatic nitrogens (triazine, pyrimidine, pyridine) are acceptors"),
    ("fr_nitrile", "Acceptor strength", -1, "cyano groups are strong acceptors"),
    ("fr_sulfone", "Acceptor strength", -1, "sulfone is an acceptor (though a fairly weak one)"),
    ("fr_C_O_noCOO", "Acceptor strength", -1, "ketone carbonyls are acceptors"),
    ("fr_halogen", "Acceptor strength", -1, "fluorine / CF3 pull electrons (weak acceptor effect)"),
    ("MaxPartialCharge", "Acceptor strength", -1, "a strongly positive atom (B, carbonyl C) marks an electron-poor acceptor"),
    ("MaxEStateIndex", "Acceptor strength", -1, "high E-state marks electronegative acceptor atoms (=O, N of C#N)"),
    ("TPSA", "CT polarity", -1, "more polar acceptor groups, a larger CT dipole and a smaller gap"),
    ("PEOE_VSA13", "Boron / multi-resonance", +1, "boron-type multi-resonance emitters are mostly blue to green"),
    ("NumAromaticCarbocycles", "Conjugation and size", -1, "more aromatic rings, longer conjugation (particle in a box), redder"),
    ("fr_bicyclic", "Conjugation and size", -1, "fused rings extend conjugation"),
    ("FractionCSP3", "Conjugation and size", +1, "sp3 carbons break conjugation"),
    ("NumRotatableBonds", "Twist and rigidity", -1, "floppy molecules relax more in the excited state, larger Stokes shift"),
    ("NumSpiroAtoms", "Twist and rigidity", +1, "spiro junctions break conjugation and rigidify (bluer)"),
    ("fr_aryl_methyl", "Twist and rigidity", +1, "ortho methyls force a larger donor-acceptor twist, less conjugation (weak, uncertain)"),
]
PHYSICS_NAMES = [d[0] for d in PHYSICS_DESCRIPTORS]
GROUP_COLORS = {
    "Donor strength": "#1f77b4",
    "Acceptor strength": "#d62728",
    "CT polarity": "#9467bd",
    "Boron / multi-resonance": "#8c564b",
    "Conjugation and size": "#2ca02c",
    "Twist and rigidity": "#ff7f0e",
}

GENERIC_NAMES = ["MolWt", "HeavyAtomCount", "NumHeteroatoms", "RingCount", "NumAromaticRings",
                 "NumRotatableBonds", "NumHDonors", "NumHAcceptors", "TPSA", "MolLogP",
                 "FractionCSP3", "NumValenceElectrons"]


def interval_radius(scores, target=INTERVAL_TARGET):
    """Split-conformal radius: the ceil((n+1)*target)-th smallest calibration score."""
    s = np.sort(np.asarray(scores))
    n = len(s)
    k = math.ceil((n + 1) * target)
    if k > n:
        return np.inf
    return s[k - 1]
