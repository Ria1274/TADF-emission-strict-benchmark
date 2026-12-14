"""Chapters 4 to 6 and the appendices. Tables are filled from the saved CSV outputs."""
import inspect
import re
import sys

import nbformat
import pandas as pd
from scipy.stats import spearmanr

from report_text import EXPS, F, ROOT, RES_HDR, RES_HDR_SH, f3, make_flowchart, result_rows, round_mae

P = lambda t, **k: ("p", t, k) if k else ("p", t)  # noqa: E731
FIGW = 12.5


def master():
    return pd.read_csv(F("summary/figures/master_table.csv"), index_col=0)


# =============================================================================== CHAPTER 4
def chapter4():
    cc = pd.read_csv(F("00_data_preparation/figures/count_check.csv"))
    count_rows = [[r["quantity"], str(r["measured here"]), "" if pd.isna(r["paper / expected"]) else str(r["paper / expected"])]
                  for _, r in cc.iterrows()]
    s = pd.read_csv(F("data/splits.csv"))
    nn = pd.read_csv(F("00_data_preparation/figures/nearest_similarity_summary.csv"), index_col=0)
    m = master()
    def grp(col):
        v = s[col].value_counts()
        return len(v), int(v.max()), int((v == 1).sum())
    split_rows = [["H", "Huang's files", "-", "-", "-", "382 / 60", f3(nn.loc["H", "median nearest-training similarity"]),
                   f"{100 * m.loc['share with near-copy (>= 0.65) in training', 'H']:.1f}",
                   f"{100 * m.loc['share with own paper in training', 'H']:.1f}"]]
    names = {"A": "random", "B": "scaffold", "C": "similarity", "D": "publication", "E": "publication + similarity"}
    for k in "ABCDE":
        if k == "A":
            g = ("-", "-", "-")
        else:
            g = grp(f"group_{k}")
        piles = "/".join(str(x) for x in s[k].value_counts().sort_index().tolist())
        split_rows.append([k, names[k], *[str(x) for x in g], piles, f3(nn.loc[k, "median nearest-training similarity"]),
                           f"{100 * m.loc['share with near-copy (>= 0.65) in training', k]:.1f}",
                           f"{100 * m.loc['share with own paper in training', k]:.1f}"])
    flow = make_flowchart()
    import common_versions as V
    return [
        ("chapter", 4, "Data and Methodology"),
        P("All work was carried out in Jupyter notebooks that share one helper file, so that every experiment used "
          "identical data, features, splits and scoring. The work proceeded in four phases: data preparation "
          "(notebook 00), point-prediction experiments (Experiments 0 to 4), uncertainty and explanation (Experiments "
          "5 and 6), and a summary. Fig. {fig:flow} gives an overview of the pipeline. The notebooks, the helper code and all saved results are publicly available at https://github.com/Ria1274/TADF-emission-strict-benchmark."),
        ("fig", "flow", [str(flow)], "Overview of the data, feature, split, model and evaluation pipeline", 11.5),
        ("h2", "Dataset"),
        P("The journal supplement of Huang and Cole {cite:huang2026} could not be downloaded automatically, because the "
          "publisher's site blocked the request. We therefore used the train, validation and test files of TadfPL from "
          "the authors' public GitHub repository, pinned to commit e4c89b9ed5e2d058c377023f95ef951b173ff069, the only "
          "commit of these files. Each row gives the source paper (DOI), the solvent name and its SMILES, the peak "
          "wavelength in nanometres, the same peak in electronvolts, a flag showing whether the authors checked the "
          "row by hand, and the SMILES of the molecule. No other data source was used."),
        P("The files hold 651 rows, 600 distinct molecules and 294 papers, and 369 rows are marked as hand-checked. "
          "These counts differ slightly from the 643 rows and 593 molecules given in the paper (Table {tab:counts}); we "
          "report the measured values and do not try to force a match. Three rows were exact copies of another row "
          "(same paper, molecule, solvent and wavelength) and were removed, leaving 648 rows. The peaks span 311 to "
          "755 nm with a median of 502 nm (Fig. {fig:hist})."),
        ("table", "counts", "Dataset counts measured in notebook 00, next to the figures given by Huang and Cole",
         ["Quantity", "Measured here", "Paper / expected"], count_rows, [7.6, 3.0, 4.0], 10),
        P("Fig. {fig:s_dl} shows the notebook cell that downloaded the pinned files, and Fig. {fig:s_cnt} the final "
          "count check from which Table {tab:counts} was built."),
        ("fig", "s_dl", [SHOT.format("nb00_download")], "Notebook 00 cell that downloads the TadfPL files from the "
         "pinned GitHub commit, as executed in JupyterLab", 13.0),
        ("fig", "s_cnt", [SHOT.format("nb00_counts")], "Notebook 00 cell with the final count check against the "
         "figures of the paper", 13.0),
        ("fig", "hist", ["00_data_preparation/figures/wavelength_histogram_all.png"],
         "Distribution of photoluminescence peak wavelengths over all 648 rows and all solvents", FIGW),
        ("h2", "Data Preparation"),
        ("h3", "Toluene only"),
        P("Rows measured in toluene were selected through the solvent SMILES (Cc1ccccc1), which gathers the spellings "
          "\"toluene\", \"Toluene\" and \"PhMe\". The downloaded files contain 458 toluene rows, against 452 in the "
          "paper; all three duplicate rows were toluene rows, so 455 remained. Toluene keeps about 70% of the data "
          "while removing most of the solvatochromic spread described in Section 3.1.5."),
        ("h3", "Canonical structures and averaging"),
        P("Every SMILES string was rewritten in RDKit's canonical form; only one string changed. The 455 toluene rows "
          "describe 442 distinct molecules from 213 papers. Twelve molecules were measured more than once, and their "
          "repeats were averaged in energy to give one row per molecule. The repeats differed by a median of 0.041 eV "
          "and at most 0.114 eV, which gives a rough noise floor for any model. The paper reports 437 molecules after "
          "the same step; our 442 reflect the extra rows in the GitHub files. No toluene molecule appears in more than "
          "one of Huang's files."),
        ("h2", "Features"),
        P("Five feature sets were computed with RDKit {cite:rdkit} for the 442 molecules (Table {tab:features}). Of the "
          "217 descriptors in RDKit's list, 56 were constant across all molecules and were dropped, leaving 161. Two "
          "corrections to the raw descriptor values proved necessary after a first run of Experiment 3(ii) gave "
          "absurd errors. The information-content index Ipc reaches about 10^{55} for the largest molecules and was "
          "replaced by its base-10 logarithm. For one boron emitter carrying a triphenylgermanium group, RDKit's "
          "Gasteiger charge method fails; the charge descriptors then become missing values, but the charge-binned "
          "surface areas PEOE_VSA1 to PEOE_VSA14 silently take wrong values, so they were also set to missing. All "
          "missing values were left in the saved files and filled inside each model pipeline with the median of the "
          "training molecules only."),
        ("table", "features", "The five feature sets",
         ["Feature set", "Type", "Length", "Notes"],
         [["RDKit path fingerprint", "fingerprint", "65,536 bits", "paths of 4 to 10 bonds; Huang and Cole's setting"],
          ["Morgan fingerprint", "fingerprint", "2,048 bits", "radius 2; also used for all similarities"],
          ["Generic descriptors", "descriptors", "12", "common whole-molecule properties (Appendix 2)"],
          ["Physics-guided descriptors", "descriptors", "20", "grouped by physical factor (Table {tab:physics})"],
          ["All RDKit descriptors", "descriptors", "161", "217 computed, 56 constant ones dropped"]],
         [4.2, 2.4, 2.3, 5.8], 10),
        ("h2", "Split Construction"),
        P("The 442 x 442 Tanimoto matrix of Morgan fingerprints contains 413 pairs (0.4% of all pairs) with "
          "similarity of at least 0.65, and the median pair similarity is only 0.182. Yet 334 of the 442 molecules "
          "(76%) have at least one near-copy somewhere in the data. This is the family structure that a random split "
          "exposes. Table {tab:splits} lists the groups of each split and how familiar its test molecules are, and "
          "Fig. {fig:nnbox} shows the full distributions."),
        ("table", "splits", "Groups and familiarity of the test molecules for each split",
         ["Split", "Rule", "Groups", "Largest group", "Single-molecule groups", "Pile sizes (train/test for H)",
          "Median nearest-training similarity", "Near-copy in training (%)", "Same paper in training (%)"],
         split_rows, [1.0, 2.3, 1.3, 1.3, 1.5, 2.4, 1.8, 1.6, 1.6], 8),
        P("Scaffold groups are tiny, the largest holding only 7 molecules, so split B differs little from random. The "
          "similarity and publication rules give larger groups, and chaining both rules in split E merges families "
          "into 125 groups, the largest holding 54 molecules (12%). GroupKFold still balanced the piles at 88 or 89 "
          "molecules in every split. Huang's test set (H) has a median nearest-training similarity of 0.706 and a "
          "near-copy in training for 68.3% of its molecules, values close to those of the random split."),
        ("fig", "nnbox", ["00_data_preparation/figures/nearest_similarity_by_split.png"],
         "Nearest-training similarity of the test molecules in each split; the dashed line marks the near-copy "
         "cut-off of 0.65", FIGW),
        ("h2", "Models and Settings"),
        P("Three models were used, all through scikit-learn {cite:pedregosa}. The median ruler predicts the median "
          "training energy. Ridge regression {cite:hoerl} received fingerprints directly; for descriptors it ran in a "
          "pipeline of median imputation, removal of constant columns, standardisation and ridge, with every step "
          "fitted on the training molecules only. The random forest {cite:breiman} received fingerprints directly and "
          "descriptors after median imputation. Table {tab:settings} lists the fixed settings, all chosen before any "
          "result was seen."),
        ("table", "settings", "Fixed settings shared by all notebooks",
         ["Setting", "Value", "Meaning"],
         [["SEED", "42", "random seed for shuffling and forests"],
          ["N_FOLDS", "5", "number of cross-validation piles"],
          ["SIM_CUTOFF", "0.65", "Tanimoto value that defines a near-copy"],
          ["RIDGE_ALPHA", "1.0", "ridge penalty, never tuned on test data"],
          ["MORGAN_RADIUS, MORGAN_BITS", "2, 2048", "Morgan fingerprint settings"],
          ["RDKIT_FP", "4 to 10 bonds, 65,536 bits", "RDKit path fingerprint settings"],
          ["FOREST_TREES", "300", "trees per random forest"],
          ["INTERVAL_TARGET", "0.90", "target coverage of prediction intervals"],
          ["ADAPTIVE_OFFSET", "0.1", "offset δ in the adaptive scale"]],
         [5.0, 4.0, 5.6], 10),
        ("h2", "Experimental Design"),
        P("Table {tab:design} lists the seven experiments. Experiments 0 and 1 were run on split H and on splits A to E; "
          "Experiments 2 to 4 on splits A to E; Experiments 5 and 6 on split E only, which is the reference split "
          "because it is the most realistic test of a new molecule, not because of its error."),
        ("table", "design", "Design of the experiments",
         ["Experiment", "Model", "Features", "Splits"],
         [["0", "median ruler", "none", "H, A to E"],
          ["1", "ridge", "RDKit path fingerprint", "H, A to E"],
          ["2(i)", "ridge", "12 generic descriptors", "A to E"],
          ["2(ii)", "ridge", "Morgan fingerprint", "A to E"],
          ["3(i)", "ridge", "20 physics-guided descriptors", "A to E"],
          ["3(ii)", "ridge", "161 RDKit descriptors", "A to E"],
          ["4(i)", "random forest", "12 generic descriptors", "A to E"],
          ["4(ii)", "random forest", "Morgan fingerprint", "A to E"],
          ["4(iii)", "random forest", "20 physics-guided descriptors", "A to E"],
          ["5", "ridge + split conformal intervals", "Morgan fingerprint", "E"],
          ["6", "ridge, explained bit by bit", "Morgan fingerprint", "E"]],
         [2.2, 4.6, 4.8, 3.0], 10),
        P("In Experiment 5, each round fitted ridge on three piles, calibrated on the next pile, (k + 1) mod 5, and "
          "evaluated on pile k, so that every molecule was evaluated once. In Experiment 6, the ridge model for the "
          "round in which a molecule was tested was refitted and its prediction was split into the intercept and the "
          "weights of the molecule's set bits."),
        ("h2", "Metrics"),
        P("Point predictions were scored by the MAE of Equation ({eq:mae}) over all tested molecules, in electronvolts "
          "and converted to an approximate wavelength error at 500 nm with Equation ({eq:dlam}). For every split we "
          "also report the median nearest-training similarity of the test molecules, the share with a near-copy "
          "(T ≥ 0.65) in training and the share whose source paper also appears in training. Prediction intervals were "
          "scored by coverage and mean width, overall and in three familiarity bands of nearest similarity: below "
          "0.45, from 0.45 to 0.55, and above 0.55."),
        ("h2", "Software"),
        P("Table {tab:software} lists the software versions, read from the project's Python environment."),
        ("table", "software", "Software used", ["Package", "Version"],
         [[k, v] for k, v in V.VERSIONS], [6.0, 4.0], 10),
    ]


# =============================================================================== CHAPTER 5
def phys_table():
    d = pd.read_csv(F("experiment_3/figures/physics_sanity_check.csv"))
    sign = {-1: "-", 1: "+", 0: "?"}
    return [[r["descriptor"], r["factor"], sign[r["expected_sign"]], f"{r['coef_eV_per_SD']:+.3f}",
             "yes" if r["model_agrees"] == "yes" else "no", f"{r['spearman_alone']:+.2f}",
             "yes" if r["alone_agrees"] == "yes" else "no"] for _, r in d.iterrows()]


def forest_vs_ridge():
    m = master()
    rows = []
    for k in "ABCDE":
        rows.append([k] + [f3(m.loc[r, k]) for r in ["2(i): ridge + 12 generic", "4(i): forest + 12 generic",
                                                    "2(ii): ridge + Morgan", "4(ii): forest + Morgan",
                                                    "3(i): ridge + 20 physics", "4(iii): forest + 20 physics"]])
    return rows


def importance_groups():
    d = pd.read_csv(F("experiment_4/figures/forest_importances.csv"))
    g = d.groupby("factor")["importance"].sum().sort_values(ascending=False)
    top = d.sort_values("importance", ascending=False)
    rows = [[f, f"{v:.3f}", ", ".join(f"{a} ({b:.3f})" for a, b in top[top.factor == f][["descriptor", "importance"]].values[:3])]
            for f, v in g.items()]
    return rows


def interval_tables():
    o = pd.read_csv(F("experiment_5/figures/interval_overall.csv"), index_col=0)
    b = pd.read_csv(F("experiment_5/figures/interval_by_band.csv"))
    ip = pd.read_csv(F("experiment_5/figures/interval_predictions.csv"))
    rho = spearmanr(ip["nearest_sim_to_fit"], ip["abs_error_eV"])[0]
    q = ip.groupby("round")["radius_fixed"].first()
    overall = [[k, f"{100 * o.loc[k, 'coverage']:.1f}", f"{o.loc[k, 'mean width (eV)']:.3f}",
                f"{o.loc[k, 'median width (eV)']:.3f}", f"{o.loc[k, 'mean width (approx nm at 500 nm)']:.0f}"]
               for k in ["fixed", "adaptive"]]
    bands = [[r["band"], int(r["n"]), f3(r["ridge_MAE_eV"]), f"{100 * r['coverage_fixed']:.1f}",
              f"{100 * r['coverage_adaptive']:.1f}", f3(r["width_fixed_eV"]), f3(r["width_adaptive_eV"])]
             for _, r in b.iterrows()]
    return overall, bands, rho, q, ip["abs_error_eV"].mean()


def bits_rows(label):
    d = pd.read_csv(F(f"experiment_6/figures/{label}_top5_bits.csv"))
    return [[int(r["bit"]), f"{r['effect_eV']:+.3f}", r["direction"], int(r["radius"]), r["pattern_in_this_molecule"],
             int(r["training_molecules_with_bit"]), int(r["different_patterns_for_this_bit"])] for _, r in d.iterrows()]


BITS_HDR = ["Bit", "Effect (eV)", "Direction", "Radius", "Pattern in this molecule", "Training molecules with bit",
            "Patterns mapped to bit"]


def chapter5():
    m = master()
    overall, bands, rho, q, mae5 = interval_tables()
    mrows = []
    for idx, row in m.iterrows():
        if idx.startswith("share"):
            mrows.append([idx.replace(">= 0.65", "≥ 0.65") + " (%)"] + ["" if pd.isna(v) else f"{100 * v:.1f}" for v in row.values])
        else:
            mrows.append([idx] + [f3(v) for v in row.values])
    es = pd.read_csv(F("summary/figures/easy_vs_strict.csv"), index_col=0)
    es_rows = [[i, f3(r["mean of A, B"]), f3(r["mean of C, D, E"]), f"{r['E - A']:+.3f}", f"{r['E relative to A (%)']:+.1f}"]
               for i, r in es.iterrows()]
    gp = pd.read_csv(F("summary/figures/physics_gaps.csv"))
    gap_rows = [[r["split"]] + [f"{r[c]:+.3f}" for c in gp.columns[1:]] for _, r in gp.iterrows()]
    c3 = pd.read_csv(F("experiment_3/figures/compare_3i_vs_3ii.csv"))
    c3_rows = [[r["split"], f3(m.loc["3(i): ridge + 20 physics", r["split"]]), f3(m.loc["3(ii): ridge + all descriptors", r["split"]]),
                f"{r['difference (all - physics)']:+.3f}", f"{r['relative gain of all (%)']:.1f}"] for _, r in c3.iterrows()]
    W2 = 7.1
    return add_screens([
        ("chapter", 5, "Results and Discussion"),
        P("This chapter reports the results of Experiments 0 to 6 in turn, compares them across splits and then "
          "discusses what they mean. All numbers are read from the saved outputs of the notebooks. Errors are mean "
          "absolute errors over all tested molecules: 60 molecules for split H and all 442 molecules for splits A to E, "
          "each predicted once by a model that had not seen it."),
        # ------------------------------------------------------------ Exp 0
        ("h2", "Experiment 0: The Median Ruler"),
        P("The median ruler predicts the same energy for every test molecule. Its error was between 0.308 and 0.325 eV "
          "on splits A to E and 0.288 eV on Huang's smaller test set (Table {tab:e0}, Fig. {fig:e0}). The ruler varied "
          "by only 0.017 eV across splits A to E, and its error on the strictest split was only 5% above its error on "
          "the random split. The strict splits therefore did not simply collect molecules with unusual energies: the "
          "spread of target values is about the same in every split. Any large rise in the error of a real model must "
          "come from the test molecules being less familiar, not from harder targets."),
        ("table", "e0", "Results of Experiment 0 (median ruler), with the familiarity of the test molecules in each "
         "split", RES_HDR_SH, result_rows("exp0_median", True), [1.2, 1.6, 1.6, 1.8, 2.6, 2.6, 2.6], 9),
        ("fig", "e0", ["experiment_0/figures/bar_exp0_median.png"],
         "Error of the median ruler on each split, with the median nearest-training similarity above each bar", FIGW),
        # ------------------------------------------------------------ Exp 1
        ("h2", "Experiment 1: Ridge with the RDKit Path Fingerprint"),
        P("Experiment 1 reproduces the method of Huang and Cole {cite:huang2026} on our toluene molecules. On their own "
          "split the model reached 0.120 eV, about 24 nm (Table {tab:e1}). Our setup, one solvent and one row per "
          "molecule, differs from theirs, so this value is not directly comparable to their reported figure below "
          "0.13 eV, but it is of the same size. On the random split A the error was 0.127 eV and on the scaffold split "
          "B also 0.127 eV. Once near-copies or same-paper siblings were removed from training, the error jumped: "
          "0.180 eV for split C, 0.184 eV for split D and 0.191 eV, about 38 nm, for split E. The error on split E was "
          "51% higher than on split A (Fig. {fig:e1})."),
        ("table", "e1", "Results of Experiment 1 (ridge + RDKit path fingerprint)", RES_HDR,
         result_rows("exp1_ridge_rdkitfp"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e1", ["experiment_1/figures/bar_exp1_ridge_rdkitfp.png"],
         "Error of ridge with the RDKit path fingerprint on Huang's split (grey) and on splits A to E; the dashed line "
         "is the median ruler on split E", FIGW),
        P("The parity plots of Fig. {fig:e1par} show the change. On Huang's split the points cluster tightly about "
          "the line y = x. On split E the cloud is broader, and several molecules are predicted far from their "
          "measured energy, mostly at the blue end of the range, where the model under-predicts."),
        ("fig", "e1par", ["experiment_1/figures/parity_exp1_ridge_rdkitfp_split_H.png",
                          "experiment_1/figures/parity_exp1_ridge_rdkitfp_split_E.png"],
         "Predicted against measured emission energy for ridge with the RDKit path fingerprint: (a) Huang's split H, "
         "(b) split E", W2, ["(a)", "(b)"]),
        # ------------------------------------------------------------ Exp 2
        ("h2", "Experiment 2: Ridge with Generic Descriptors and with the Morgan Fingerprint"),
        ("h3", "Twelve generic descriptors"),
        P("With the 12 generic descriptors, ridge reached 0.256 eV on splits A and B and 0.282 eV on split E (Table "
          "{tab:e2i}, Fig. {fig:e2i}). The model beat the ruler on every split, but only by 13% on split E. Its error "
          "rose by just 10% from A to E. Twelve coarse numbers cannot pick out a near-twin precisely, so there was "
          "little memorisation to lose, but there was also little chemistry to gain."),
        ("table", "e2i", "Results of Experiment 2(i) (ridge + 12 generic descriptors)", RES_HDR,
         result_rows("exp2i_ridge_generic"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e2i", ["experiment_2/figures/bar_exp2i_ridge_generic.png"],
         "Error of ridge with 12 generic descriptors on splits A to E", FIGW),
        ("h3", "Morgan fingerprint"),
        P("Ridge with the Morgan fingerprint behaved very differently (Table {tab:e2ii}, Fig. {fig:e2ii}). It was "
          "accurate on the easy splits, 0.163 eV on A and 0.160 eV on B, but its error rose to 0.223 eV on C, 0.234 eV "
          "on D and 0.240 eV on E, an increase of 47% from A to E. The Morgan fingerprint describes a molecule finely "
          "enough to recognise its relatives, and a large part of its easy-split skill came from that recognition. The "
          "parity plots in Fig. {fig:e2iipar} show the broader scatter on split E."),
        ("table", "e2ii", "Results of Experiment 2(ii) (ridge + Morgan fingerprint)", RES_HDR,
         result_rows("exp2ii_ridge_morgan"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e2ii", ["experiment_2/figures/bar_exp2ii_ridge_morgan.png"],
         "Error of ridge with the Morgan fingerprint on splits A to E", FIGW),
        ("fig", "e2iipar", ["experiment_2/figures/parity_exp2ii_ridge_morgan_split_A.png",
                            "experiment_2/figures/parity_exp2ii_ridge_morgan_split_E.png"],
         "Predicted against measured emission energy for ridge with the Morgan fingerprint: (a) random split A, "
         "(b) split E", W2, ["(a)", "(b)"]),
        # ------------------------------------------------------------ Exp 3
        ("h2", "Experiment 3: Ridge with Physics-Guided and with All Descriptors"),
        ("h3", "Twenty physics-guided descriptors"),
        P("Ridge with the 20 physics-guided descriptors reached 0.235 eV on split A and 0.270 eV on split E (Table "
          "{tab:e3i}, Fig. {fig:e3i}). The rise from A to E was 15%, much smaller than the 47% of the Morgan "
          "fingerprint, and the model beat the generic descriptors on every split. In absolute terms, however, it "
          "remained worse than ridge with the Morgan fingerprint on every split, including split E (0.270 against "
          "0.240 eV)."),
        ("table", "e3i", "Results of Experiment 3(i) (ridge + 20 physics-guided descriptors)", RES_HDR,
         result_rows("exp3i_ridge_physics"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e3i", ["experiment_3/figures/bar_exp3i_ridge_physics.png"],
         "Error of ridge with the 20 physics-guided descriptors on splits A to E", FIGW),
        ("h3", "Physics sanity check of the ridge weights"),
        P("To see whether the model leans on physically sensible trends, ridge was fitted once on all molecules, for "
          "interpretation only. Because the descriptors were standardised, each weight is the change in predicted "
          "energy for a rise of one standard deviation in that descriptor with the others held fixed (Table "
          "{tab:sanity}, Fig. {fig:coef}). The intercept was 2.472 eV. The sign of the weight agreed with physical "
          "expectation for 14 of the 20 descriptors, and the simple one-at-a-time rank correlation with energy agreed "
          "for 18."),
        ("table", "sanity", "Physics sanity check: expected sign, standardised ridge weight and one-at-a-time Spearman "
         "correlation of each physics-guided descriptor with the emission energy",
         ["Descriptor", "Factor", "Expected", "Ridge weight (eV per SD)", "Agrees", "Spearman alone", "Agrees"],
         phys_table(), [3.9, 3.0, 1.4, 2.0, 1.3, 1.6, 1.3], 8.5),
        ("fig", "coef", ["experiment_3/figures/physics_coefficients.png"],
         "Standardised ridge weights of the 20 physics-guided descriptors, coloured by physical factor; negative "
         "weights push predictions to the red", 14.2),
        P("The largest weights point the way physics expects. More aryl-amine donors (fr_aniline, -0.166 eV per "
          "standard deviation), more fused rings (fr_bicyclic, -0.110), more ketone-type carbonyls (fr_C_O_noCOO, "
          "-0.108), more acceptor heteroatoms (NumHAcceptors, -0.088) and a larger polar surface (TPSA, -0.064) all push "
          "the prediction to the red, while spiro junctions push it to the blue (+0.034). Six descriptors disagree, "
          "and the disagreements have plausible causes. MaxPartialCharge (+0.061) disagrees even on its own, because "
          "the most positive atoms in our set are often boron atoms of multi-resonance emitters, which emit in the "
          "blue. NumAliphaticHeterocycles (+0.050) correlates the expected way on its own (-0.16) but flips in the full "
          "model, probably because the boron-containing rings of MR cores count as aliphatic heterocycles once the "
          "amine count has taken the donor role. NumAromaticCarbocycles (+0.074) and NumRotatableBonds (+0.064) mainly "
          "measure size, which several other descriptors already carry; no pair of physics descriptors was correlated "
          "above 0.8, so this is a weaker collinearity spread over several descriptors. The weights of fr_ether "
          "(+0.002) and FractionCSP3 (0.000) are practically zero. Finally, fr_sulfone has the expected small negative "
          "weight but correlates slightly positively on its own (+0.04), which matches the fact that sulfone acceptors "
          "are weak and are mostly used in blue emitters; only 5% of the molecules contain one."),
        ("h3", "All RDKit descriptors"),
        P("With all 161 non-constant descriptors, ridge reached 0.188 eV on split A, clearly better than the physics "
          "set, and 0.253 eV on split E (Table {tab:e3ii}, Fig. {fig:e3ii}). The lead of the full set over the physics "
          "set shrank as the splits became stricter, from 20% on A to between 6% and 8% on C, D and E (Table "
          "{tab:c3}). With many descriptors ridge can describe a molecule finely enough to recognise part of its "
          "family, and that part of the gain does not carry over to new families. Unlike most models, this one was "
          "somewhat worse on the scaffold split than on the random split (0.204 against 0.188 eV)."),
        ("table", "e3ii", "Results of Experiment 3(ii) (ridge + 161 RDKit descriptors)", RES_HDR,
         result_rows("exp3ii_ridge_all"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e3ii", ["experiment_3/figures/bar_exp3ii_ridge_all.png"],
         "Error of ridge with all 161 RDKit descriptors on splits A to E", FIGW),
        ("table", "c3", "Ridge with all descriptors against ridge with the 20 physics-guided descriptors",
         ["Split", "Physics 20, MAE (eV)", "All 161, MAE (eV)", "Difference (eV)", "Gain of all 161 (%)"],
         c3_rows, [1.4, 3.2, 3.2, 3.0, 3.2], 10),
        # ------------------------------------------------------------ Exp 4
        ("h2", "Experiment 4: Random Forests"),
        P("Experiment 4 repeats three feature sets with a random forest. Table {tab:fvr} sets each forest beside the "
          "ridge model with the same features, and Tables {tab:e4i} to {tab:e4iii} give the full results."),
        ("table", "fvr", "Mean absolute error (eV) of ridge and random forest with the same features",
         ["Split", "Generic: ridge", "Generic: forest", "Morgan: ridge", "Morgan: forest", "Physics: ridge",
          "Physics: forest"], forest_vs_ridge(), [1.2, 2.2, 2.2, 2.2, 2.2, 2.2, 2.2], 9.5),
        P("With the generic descriptors, the forest beat ridge clearly on the easy splits (0.221 against 0.256 eV on A) "
          "but only slightly on the strict ones (0.269 against 0.282 eV on E). With the Morgan fingerprint the ranking "
          "flipped: ridge was better on A and B, the forest better on C, D and E, reaching 0.222 eV on split E against "
          "0.240 eV for ridge. With the physics-guided descriptors the forest was better on every split, by 0.035 to "
          "0.056 eV, reaching 0.179 eV on A and 0.235 eV on E. With a forest, the 20 readable descriptors came close to "
          "2048 Morgan bits: 0.179 against 0.175 eV on A and 0.235 against 0.222 eV on E. This supports the physical "
          "picture that the emission energy depends on the donor and the acceptor together, an interaction that a "
          "weighted sum cannot represent."),
        ("table", "e4i", "Results of Experiment 4(i) (random forest + 12 generic descriptors)", RES_HDR,
         result_rows("exp4i_forest_generic"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("table", "e4ii", "Results of Experiment 4(ii) (random forest + Morgan fingerprint)", RES_HDR,
         result_rows("exp4ii_forest_morgan"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e4ii", ["experiment_4/figures/bar_exp4ii_forest_morgan.png"],
         "Error of the random forest with the Morgan fingerprint on splits A to E", FIGW),
        ("fig", "e4iipar", ["experiment_4/figures/parity_exp4ii_forest_morgan_split_A.png",
                            "experiment_4/figures/parity_exp4ii_forest_morgan_split_E.png"],
         "Predicted against measured emission energy for the random forest with the Morgan fingerprint: (a) split A, "
         "(b) split E", W2, ["(a)", "(b)"]),
        P("The parity plots of the forest (Fig. {fig:e4iipar}) show a typical feature of averaging models: the "
          "predictions are pulled towards the middle of the range, so the bluest and reddest molecules are predicted "
          "too close to the average."),
        ("table", "e4iii", "Results of Experiment 4(iii) (random forest + 20 physics-guided descriptors)", RES_HDR,
         result_rows("exp4iii_forest_physics"), [1.4, 2.2, 2.2, 2.6, 4.0], 10),
        ("fig", "e4iii", ["experiment_4/figures/bar_exp4iii_forest_physics.png"],
         "Error of the random forest with the 20 physics-guided descriptors on splits A to E", FIGW),
        P("The feature importances of the physics forest, fitted once on all molecules for interpretation, are summed "
          "by physical factor in Table {tab:imp} and shown in Fig. {fig:imp}. Acceptor strength carried 0.486 of the "
          "total importance and donor strength 0.236, together about three quarters, as the charge-transfer picture of "
          "Equation ({eq:ct}) suggests. Conjugation and size followed with 0.117 and CT polarity with 0.102, while the "
          "boron descriptor was almost unused (0.002), probably because the forest finds boron emitters through "
          "MaxPartialCharge. Importances favour continuous descriptors over rare counts, so they show how much a "
          "descriptor is used, not the direction of its effect."),
        ("table", "imp", "Random-forest importance of the physics-guided descriptors summed by physical factor",
         ["Physical factor", "Summed importance", "Top descriptors (importance)"], importance_groups(),
         [3.6, 2.6, 8.4], 9.5),
        ("fig", "imp", ["experiment_4/figures/forest_physics_importances.png"],
         "Feature importances of the random forest with the 20 physics-guided descriptors, per descriptor and summed "
         "per physical factor", 14.2),
        # ------------------------------------------------------------ Exp 5
        ("h2", "Experiment 5: Prediction Intervals"),
        P(f"In Experiment 5 the ridge model with the Morgan fingerprint was trained on three piles of split E, so its "
          f"error, {mae5:.3f} eV, was slightly higher than the 0.240 eV of Experiment 2(ii). The fixed radius q varied "
          f"between rounds from {q.min():.3f} to {q.max():.3f} eV, because each calibration pile holds different "
          "families. Overall, the fixed intervals covered 88.7% of the molecules and the adaptive intervals 90.0%, "
          "with mean widths of 0.969 and 0.936 eV (Table {tab:int}). Both are close to the 90% target, and the adaptive "
          "intervals reach it while being slightly narrower on average. The intervals are wide, about ±0.48 eV, "
          "because a minority of molecules carry very large errors."),
        ("table", "int", "Overall coverage and width of the 90% prediction intervals on split E",
         ["Interval", "Coverage (%)", "Mean width (eV)", "Median width (eV)", "Mean width (nm, approx.)"], overall,
         [2.4, 2.6, 2.8, 2.8, 3.4], 10),
        P("The picture changes when the molecules are grouped by familiarity (Table {tab:bands}, Fig. {fig:bands}). The "
          "error rose from 0.205 eV for the most familiar molecules (nearest similarity above 0.55) to 0.315 eV for "
          f"the least familiar (below 0.45), and the rank correlation between similarity and error was {rho:.2f} "
          "(Fig. {fig:errsim}). Because the fixed interval has the same width for everyone, it covered only 77.6% of "
          "the least familiar molecules and over-covered the most familiar ones (93.5%). The adaptive interval widened "
          "to 1.097 eV for unfamiliar molecules and narrowed to 0.787 eV for familiar ones, and kept coverage between "
          "88.0% and 92.2% in all three bands. This agrees with the observation of Srivastava and Kassetty that "
          "coverage under a scaffold shift depends on how calibration molecules relate to the test molecules "
          "{cite:srivastava}."),
        ("table", "bands", "Error, coverage and width of the prediction intervals in three familiarity bands",
         ["Nearest similarity", "Molecules", "Ridge MAE (eV)", "Fixed coverage (%)", "Adaptive coverage (%)",
          "Fixed width (eV)", "Adaptive width (eV)"], bands, [2.4, 1.7, 1.9, 2.0, 2.2, 1.9, 2.1], 9.5),
        ("fig", "bands", ["experiment_5/figures/intervals_by_band.png"],
         "Coverage, width and point-prediction error in three familiarity bands for fixed and adaptive intervals", 14.5),
        ("fig", "errsim", ["experiment_5/figures/error_vs_similarity.png"],
         "Absolute error of each molecule against its nearest similarity to the fitting piles (split E)", 10.5),
        # ------------------------------------------------------------ Exp 6
        ("h2", "Experiment 6: Explaining Individual Predictions"),
        P("Because a ridge prediction is the intercept plus the weights of the set bits, every prediction can be taken "
          "apart. Experiment 6 did this for the molecule with the largest error and the molecule with the smallest "
          "error on split E."),
        ("h3", "The largest error"),
        P("The largest error belonged to a phenothiazine-S,S-dioxide whose nitrogen carries a carbazolyl-phenyl group "
          "(Fig. {fig:bigmol}). It was measured at 344 nm (3.604 eV), in the ultraviolet, and predicted at 494 nm "
          "(2.508 eV), an error of 1.096 eV. The intercept was 3.005 eV, and the 31 set bits together lowered the "
          "prediction by 0.497 eV. The strongest pushes to the red came from bit 1686, a nitrogen with three aromatic "
          "neighbours, the usual triarylamine donor pattern (-0.156 eV), and bit 1948, an aromatic carbon bonded to "
          "sulfur in the sulfone acceptor (-0.106 eV) (Table {tab:bigbits}, Fig. {fig:bigbits}). The model therefore "
          "treated the molecule as a typical donor-acceptor emitter. In this molecule, however, the nitrogen and the "
          "sulfone sit in the same ring, and the near-ultraviolet emission points to little charge-transfer "
          "character. An emission at 344 nm is also unusual for a TADF emitter; the row is marked as hand-checked, but "
          "the value deserves a check against the original paper."),
        ("fig", "bigmol", ["experiment_6/figures/largest_error_molecule.png"],
         "The molecule with the largest error on split E (measured 3.60 eV, predicted 2.51 eV)", 9.0),
        ("table", "bigbits", "The five bits with the largest effect on the prediction for the molecule with the "
         "largest error", BITS_HDR, bits_rows("largest_error"), [1.2, 1.6, 1.7, 1.3, 4.4, 2.2, 2.2], 9),
        ("fig", "bigbits", ["experiment_6/figures/largest_error_top3_bits.png"],
         "Atom environments behind the three most influential bits for the molecule with the largest error", 13.5),
        ("h3", "A small error"),
        P("The smallest error belonged to a large donor-acceptor emitter with spiro-linked acridan-type donors, a "
          "carbazole and a triazine acceptor (Fig. {fig:smallmol}). It was measured and predicted at 504 nm (2.460 and "
          "2.459 eV). Its 67 set bits lowered the prediction by 0.545 eV below the intercept. The strongest pushes to "
          "the red came from bit 734, the spiro carbon of the acridan donor (-0.185 eV), bit 1686, the triarylamine "
          "nitrogen (-0.156 eV), and bit 1855, a carbazole-type aromatic nitrogen (-0.087 eV) (Table {tab:smallbits}, "
          "Fig. {fig:smallbits}). An error of 0.001 eV is partly luck, because dozens of contributions of about 0.1 eV "
          "happened to cancel."),
        ("fig", "smallmol", ["experiment_6/figures/smallest_error_molecule.png"],
         "The molecule with the smallest error on split E (measured 2.460 eV, predicted 2.459 eV)", 9.0),
        ("table", "smallbits", "The five bits with the largest effect on the prediction for the molecule with the "
         "smallest error", BITS_HDR, bits_rows("smallest_error"), [1.2, 1.6, 1.7, 1.3, 4.4, 2.2, 2.2], 9),
        ("fig", "smallbits", ["experiment_6/figures/smallest_error_top3_bits.png"],
         "Atom environments behind the three most influential bits for the molecule with the smallest error", 13.5),
        P("In both molecules the bits that pushed the prediction to the red were mostly donor patterns, together with "
          "an aryl-sulfur bond of a sulfone acceptor, which agrees with Equation ({eq:ct}). Two cautions apply. Bit "
          "1948 is set by four different atom patterns across the dataset and bit 1855 by three, so a bit weight "
          "averages over chemically different pieces. And these explanations describe what the model does, not "
          "proven chemistry: a fingerprint sees local pieces, not how the donor and acceptor are joined."),
        # ------------------------------------------------------------ overall
        ("h2", "Overall Comparison"),
        P("Table {tab:master} collects the errors of all nine models on all splits, together with the familiarity of "
          "the test molecules. Fig. {fig:allbar} shows the same numbers as bars, and Fig. {fig:maesim} plots each "
          "model's error against the median nearest-training similarity of the splits."),
        ("table", "master", "Master table: mean absolute error (eV) of every experiment on every split, and the "
         "familiarity of the test molecules", ["Experiment", "H", "A", "B", "C", "D", "E"], mrows,
         [5.6, 1.5, 1.5, 1.5, 1.5, 1.5, 1.5], 9),
        ("fig", "allbar", ["summary/figures/all_experiments_bar.png"],
         "Mean absolute error of all experiments on all splits, with the median nearest-training similarity of each "
         "split", 14.6),
        ("fig", "maesim", ["summary/figures/mae_vs_similarity.png"],
         "Mean absolute error against the median nearest-training similarity of splits A to E for every experiment", 12.0),
        ("table", "es", "Error on easy and strict splits for every experiment",
         ["Experiment", "Mean of A, B (eV)", "Mean of C, D, E (eV)", "E - A (eV)", "E relative to A (%)"], es_rows,
         [5.4, 2.3, 2.5, 2.0, 2.4], 9.5),
        ("h2", "Discussion"),
        ("h3", "How much does random testing overstate accuracy?"),
        P("Every real model beat the median ruler on every split, and every real model was worse on the strict splits "
          "than on the easy ones (Table {tab:es}). The size of the rise depended on the features. The two ridge models "
          "on fingerprints rose most, by 51% (RDKit path) and 47% (Morgan) from split A to split E; ridge on all "
          "descriptors rose by 34%, the forests by 22% to 31%, and ridge on the physics-guided and generic sets by only "
          "15% and 10%. The ruler rose by 5%. The models that looked best on the random split lost the most, which is "
          "the signature of skill that rests partly on recognising relatives. For the fingerprint models, a random split "
          "therefore makes the error look about one third smaller than it is for a new family."),
        P("The scaffold split did not help. Split B was within 0.005 eV of split A for seven of the eight real models. "
          "Scaffold groups are tiny in this dataset, and 64.7% of test molecules still had a near-copy in training. A "
          "scaffold split is therefore not a safeguard against family leakage here; only the similarity and "
          "publication rules removed it."),
        ("h3", "Where does Huang's split sit?"),
        P("Huang's test set sits with the easy splits. Its median nearest-training similarity (0.706), its share of "
          "test molecules with a near-copy in training (68.3%) and its share with a same-paper sibling in training "
          "(81.7%) are close to those of the random split (0.721, 68.6% and 78.3%). The error matched as well: 0.120 eV "
          "on H against 0.127 eV on A, but 0.191 eV on E. Their reported error is therefore optimistic for truly new "
          "molecules, but it is not wrong: it correctly measures how the method performs on molecules whose relatives "
          "were seen in training."),
        ("h3", "Which model and features work best on new molecules?"),
        P("On split E the best model was ridge with the RDKit path fingerprint, at 0.191 eV, followed by the forest "
          "with the Morgan fingerprint (0.222 eV), the forest with the physics-guided descriptors (0.235 eV) and ridge "
          "with the Morgan fingerprint (0.240 eV). This was a surprise: the method of Huang and Cole lost the most "
          "accuracy in relative terms, yet it remained the strongest. Its long paths of 4 to 10 bonds may describe "
          "whole donor and acceptor units better than the small circular neighbourhoods of the Morgan fingerprint."),
        ("h3", "Physics-guided descriptors against the others"),
        P("Table {tab:gaps} shows the gaps between feature sets on each split. With ridge, the physics-guided set beat "
          "the generic set on every split, but stayed behind the Morgan fingerprint, by 0.073 eV on A and by 0.030 eV "
          "on E; the gap fell by more than half as the splits became stricter. With a forest, the physics set and the Morgan "
          "fingerprint were within 0.013 eV of each other on every split. The physics set thus holds up better in "
          "relative terms and gives a model whose main weights agree with physical expectation, but 20 two-dimensional "
          "proxies are not enough to overtake the fingerprints on new families."),
        ("table", "gaps", "Differences in mean absolute error (eV) between feature sets; a positive value of \"physics - "
         "X\" means the physics set was worse than X by that amount",
         ["Split", "Ridge: generic - physics", "Ridge: physics - Morgan", "Ridge: physics - all", "Forest: generic - physics",
          "Forest: physics - Morgan"], gap_rows, [1.2, 2.7, 2.7, 2.6, 2.7, 2.7], 9),
        ("h3", "The familiarity warning and adaptive intervals"),
        P("Experiment 5 showed that the error of a prediction grows as the molecule becomes less similar to the "
          "training set. A simple and useful rule follows: report the nearest training similarity with every "
          "prediction, and treat molecules below about 0.45 as low-confidence predictions. The adaptive intervals turn "
          "that warning into numbers, keeping close to 90% coverage in each familiarity band, whereas fixed intervals "
          "fail silently for exactly the unfamiliar molecules that a discovery project cares about most."),
        ("h3", "Limitations"),
        ("bullets", [
            "**Small data.** 442 molecules from 213 papers allow only coarse comparisons; differences of about 0.01 eV "
            "between models are within the round-to-round variation.",
            "**One solvent.** Only toluene data were used, so the models say nothing about other solvents or about films.",
            "**Mixed molecule types.** The dataset mixes donor-acceptor emitters, multi-resonance emitters and possibly "
            "host or reference compounds; we did not audit the role of each molecule.",
            "**Two-dimensional descriptors.** None of the features contains orbital energies, excited-state energies "
            "or twist angles, which Equation ({eq:ct}) shows to be central.",
            "**Cross-validation only.** All errors are cross-validated estimates on one dataset; no external test on "
            "newly published molecules was made.",
            "**Label quality.** The worst prediction in Experiment 6 involved a measured value that looks unusual and "
            "was not checked against its source paper.",
        ]),
    ])


SCREENS = {  # table key after which a notebook screenshot is inserted: (png, experiment label, split)
    "e0": ("exp0_E", "Experiment 0", "E"), "e1": ("exp1_E", "Experiment 1", "E"),
    "e2i": ("exp2i_E", "Experiment 2(i)", "E"), "e2ii": ("exp2ii_E", "Experiment 2(ii)", "E"),
    "e3i": ("exp3i_E", "Experiment 3(i)", "E"), "e3ii": ("exp3ii_E", "Experiment 3(ii)", "E"),
    "e4i": ("exp4i_E", "Experiment 4(i)", "E"), "e4ii": ("exp4ii_E", "Experiment 4(ii)", "E"),
    "e4iii": ("exp4iii_E", "Experiment 4(iii)", "E"),
}
SHOT = "report/figures/screens/{}.png"


def add_screens(blocks):
    out = []
    for b in blocks:
        out.append(b)
        if b[0] == "table" and b[1] in SCREENS:
            png, label, split = SCREENS[b[1]]
            extra = []
            if b[1] == "e1":
                extra.append(("fig", "s_e1H", [SHOT.format("exp1_H")],
                              "Notebook run of Experiment 1 on Huang's split H, as executed in JupyterLab", 14.0))
            out.append(P(f"The notebook run behind the split {split} row of Table {{tab:{b[1]}}} is shown in Fig. "
                         f"{{fig:s_{b[1]}}}" + (", and the run on Huang's split H in Fig. {fig:s_e1H}." if b[1] == "e1" else ".")))
            out.append(("fig", f"s_{b[1]}", [SHOT.format(png)],
                        f"Notebook run of {label} on split {split}: round-by-round errors, overall error and familiarity, "
                        "as executed in JupyterLab", 14.0))
            out += extra
        if b[0] == "table" and b[1] == "int":
            out.append(P("Fig. {fig:s_int} shows the notebook cell that produced Table {tab:int}."))
            out.append(("fig", "s_int", [SHOT.format("exp5_rounds")],
                        "Notebook cell of Experiment 5 that computes the overall coverage and width of the intervals", 14.0))
        if b[0] == "fig" and b[1] == "bigmol":
            out.append(P("Fig. {fig:s_e6} shows the notebook cell that selected the two molecules."))
            out.append(("fig", "s_e6", [SHOT.format("exp6_pick")],
                        "Notebook cell of Experiment 6 that selects the molecules with the largest and smallest errors", 14.0))
    return out


# =============================================================================== CHAPTER 6
def chapter6():
    return [
        ("chapter", 6, "Conclusion and Future Scope"),
        ("h2", "Conclusions"),
        ("numbered", [
            "A clean toluene subset of TadfPL was prepared from the authors' GitHub files: 651 rows, 3 exact duplicates "
            "removed, 458 toluene rows and 442 molecules after averaging, against 643, 452 and 437 in the paper.",
            "Every model beat the median ruler (0.310 eV on the random split, 0.325 eV on the strictest split) on every "
            "split.",
            "Every model was less accurate on new families than on the random split. For ridge with fingerprints the "
            "error rose by about half: from 0.127 to 0.191 eV (RDKit path) and from 0.163 to 0.240 eV (Morgan).",
            "The scaffold split was no harder than the random split, because scaffold groups are small and 64.7% of "
            "test molecules still had a near-copy in training.",
            "Huang's test split behaves like a random split (median nearest-training similarity 0.706 against 0.721; "
            "error 0.120 against 0.127 eV), so its reported accuracy is optimistic for truly new molecules.",
            "On the strictest split, ridge with the RDKit path fingerprint was the best model tested, at 0.191 eV "
            "(about 38 nm).",
            "The 20 physics-guided descriptors lost the least accuracy with ridge (+15% from A to E), agreed with "
            "physical expectation for 14 of 20 ridge weights, and came within 0.013 eV of the Morgan fingerprint inside "
            "a random forest, but did not overtake the fingerprints.",
            "The error grew from 0.205 to 0.315 eV as familiarity fell; adaptive conformal intervals kept 88.0% to "
            "92.2% coverage in every familiarity band, while fixed intervals dropped to 77.6% for unfamiliar molecules.",
        ]),
        ("h2", "Proposed Solution"),
        P("We propose a simple evaluation protocol for models trained on literature data of molecular emitters. First, "
          "report the error on a grouped split that keeps same-paper molecules and near-copies together, such as split "
          "E, as the headline figure, and give the random-split error only for comparison. Second, report the "
          "nearest training similarity of every new prediction and flag predictions below about 0.45 as low "
          "confidence. Third, attach similarity-adaptive conformal intervals to every prediction, and report both "
          "their coverage and their width. All three steps are cheap and need no change to the model itself."),
        ("h2", "Future Scope"),
        ("bullets", [
            "**Electronic-structure features.** Fast semi-empirical methods such as GFN2-xTB with the simplified "
            "Tamm-Dancoff approximation (sTDA-xTB) {cite:grimme} could supply HOMO and LUMO energies, S_{1} and T_{1} "
            "energies, ΔE_{ST} and dipole moments for every molecule. These could serve as features or as a baseline "
            "that a model corrects (delta-learning).",
            "**Graph neural networks.** Learned representations should be tested on the same ladder of splits to see "
            "whether they generalise to new families better than fixed fingerprints.",
            "**External test.** Emitters published after the dataset was assembled would provide a true prospective "
            "test of every model.",
            "**Label audit.** Suspicious values, such as the 344 nm emission in Experiment 6, should be checked against "
            "their source papers.",
            "**A colour-prediction tool.** A small web tool could accept a SMILES string and return the predicted "
            "emission energy and wavelength, the nearest training similarity and an adaptive interval.",
        ]),
    ]


# =============================================================================== APPENDICES
def generic_rows():
    meaning = {
        "MolWt": "molecular weight (g/mol)", "HeavyAtomCount": "number of non-hydrogen atoms",
        "NumHeteroatoms": "atoms other than C and H", "RingCount": "number of rings",
        "NumAromaticRings": "number of aromatic rings", "NumRotatableBonds": "freely rotating single bonds",
        "NumHDonors": "N-H and O-H hydrogen-bond donors", "NumHAcceptors": "hydrogen-bond acceptor atoms",
        "TPSA": "topological polar surface area", "MolLogP": "estimated octanol-water partition coefficient",
        "FractionCSP3": "fraction of sp^{3} carbons", "NumValenceElectrons": "number of valence electrons",
    }
    return [[k, v] for k, v in meaning.items()]


def all_desc_rows():
    cols = [c for c in pd.read_csv(F("data/desc_all.csv"), nrows=1).columns if c != "mol_id"]
    per = 4
    n = -(-len(cols) // per)
    return [[cols[i + k * n] if i + k * n < len(cols) else "" for k in range(per)] for i in range(n)]


def per_split_tables():
    out = []
    for s in ["H", "A", "B", "C", "D", "E"]:
        rows = []
        for num, name, folder, tag, *_ in EXPS:
            r = pd.read_csv(F(f"{folder}/figures/results_{tag}.csv")).set_index("split")
            if s not in r.index:
                continue
            rm = round_mae(tag)
            if s == "H":
                rounds = ["-"] * 5
            else:
                rounds = [f3(rm.loc[(s, str(k))]) if (s, str(k)) in rm.index else f3(rm.loc[(s, k)]) for k in range(5)]
            rows.append([f"{num}: {name}", f3(r.loc[s, "MAE_eV"]), f"{r.loc[s, 'MAE_nm_approx']:.0f}"] + rounds)
        out.append((s, rows))
    return out


def code_listings():
    src = (ROOT / "common" / "tadf_tools.py").read_text(encoding="utf-8")
    m = re.search(r"def evaluate\(.*?(?=\n# -{10,})", src, re.S)
    evaluate_src = m.group(0).rstrip()
    nb = nbformat.read(str(ROOT / "00_data_preparation" / "00_data_preparation.ipynb"), as_version=4)
    split_src = []
    for c in nb.cells:
        if c.cell_type == "code" and ("class UnionFind" in c.source or "def add_paper_links" in c.source
                                      or 'splits["group_E"]' in c.source):
            split_src.append(c.source)
    return evaluate_src, "\n\n".join(split_src)


JLAB = ROOT / "report" / "figures" / "jupyterlab_main.png"
JLAB_BLOCKS = ([P("Fig. {fig:jlab} shows the project folder open in JupyterLab, with the notebook of Experiment 1."),
                ("fig", "jlab", [str(JLAB)], "The TADF project folder and the notebook of Experiment 1 open in "
                 "JupyterLab", 14.6)] if JLAB.exists() else [])


def appendices():
    ev, sp = code_listings()
    A = [("appendix", "A1", "Notebooks and Folder Structure"),
         P("The complete project, including all notebooks and saved results, is available at https://github.com/Ria1274/TADF-emission-strict-benchmark. All notebooks were run from a fresh kernel in the order listed in Table {tab:nbs}. Each writes its figures "
           "(PNG, 200 dpi) and tables (CSV) to a figures folder inside its own directory."),
         ("table", "nbs", "Notebooks of the project", ["Notebook", "Purpose"],
          [["00_data_preparation.ipynb", "download, clean, average, features, similarity, splits"],
           ["experiment_0_median_baseline.ipynb", "median ruler, splits H and A to E"],
           ["experiment_1_ridge_rdkit_fingerprint.ipynb", "ridge + RDKit path fingerprint, splits H and A to E"],
           ["experiment_2i_ridge_generic_descriptors.ipynb", "ridge + 12 generic descriptors"],
           ["experiment_2ii_ridge_morgan.ipynb", "ridge + Morgan fingerprint"],
           ["experiment_3i_ridge_physics_descriptors.ipynb", "ridge + 20 physics-guided descriptors, sanity check"],
           ["experiment_3ii_ridge_all_descriptors.ipynb", "ridge + 161 RDKit descriptors"],
           ["experiment_4i_forest_generic_descriptors.ipynb", "random forest + 12 generic descriptors"],
           ["experiment_4ii_forest_morgan.ipynb", "random forest + Morgan fingerprint"],
           ["experiment_4iii_forest_physics_descriptors.ipynb", "random forest + 20 physics-guided descriptors"],
           ["experiment_5_prediction_intervals.ipynb", "split conformal intervals, split E"],
           ["experiment_6_explaining_predictions.ipynb", "bit-level explanations, split E"],
           ["summary_all_experiments.ipynb", "master table, charts, answers"]], [8.4, 6.2], 9.5),
         ("code", "TADF/\n"
                  "  README.md\n"
                  "  common/tadf_tools.py        shared settings, loaders, evaluate(), models, plots\n"
                  "  data/raw/                   train.csv, val.csv, test.csv, SOURCE.txt\n"
                  "  data/                       molecules.csv, rdkit_fp.npz, morgan.npy, desc_generic.csv,\n"
                  "                              desc_physics.csv, desc_all.csv, similarity.npy, splits.csv,\n"
                  "                              nearest_similarity.csv\n"
                  "  00_data_preparation/        notebook 00 + figures/\n"
                  "  experiment_0/ ... experiment_6/   notebooks + figures/\n"
                  "  summary/                    summary notebook + figures/\n"
                  "  report/                     this report and build_report.py"),
         *JLAB_BLOCKS,
         ("appendix", "A2", "Descriptor Lists"),
         ("table", "gen", "The 12 generic descriptors", ["Descriptor", "Meaning"], generic_rows(), [5.0, 9.6], 10),
         P("The 20 physics-guided descriptors are listed in Table {tab:physics}. Table {tab:alld} lists the 161 "
           "non-constant RDKit descriptors used in Experiment 3(ii); Ipc appears as its logarithm, Ipc_log10."),
         ("table", "alld", "The 161 non-constant RDKit descriptors (read column by column)", ["", "", "", ""],
          all_desc_rows(), [3.65, 3.65, 3.65, 3.65], 8),
         ("appendix", "A3", "Detailed Results per Split"),
         P("Tables {tab:psH} to {tab:psE} give, for each split, the overall error of every experiment and, for splits "
           "A to E, the error in each of the five rounds, recomputed from the saved per-molecule predictions."),
         ]
    names = {"H": "Huang's split H", "A": "split A (random)", "B": "split B (scaffold)", "C": "split C (similarity)",
             "D": "split D (publication)", "E": "split E (publication + similarity)"}
    for s, rows in per_split_tables():
        A.append(("table", f"ps{s}", f"Detailed results for {names[s]}",
                  ["Experiment", "MAE (eV)", "MAE (nm)", "Round 1", "Round 2", "Round 3", "Round 4", "Round 5"], rows,
                  [4.6, 1.5, 1.4, 1.4, 1.4, 1.4, 1.4, 1.4], 8.5))
    A += [("appendix", "A4", "Code Listings"),
          P("The listings below are copied from the project code. The first is the evaluation function shared by "
            "Experiments 0 to 4; the second builds the similarity, publication and combined groups for splits C to E."),
          P("**Evaluation function (common/tadf_tools.py)**", align="left", after=2),
          ("code", ev),
          P("**Split construction (notebook 00)**", align="left", after=2),
          ("code", sp)]
    return A
