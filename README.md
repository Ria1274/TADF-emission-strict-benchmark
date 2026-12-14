# TADF emission energy: how honest is the error for truly new molecules?

**Project in one line.** Predict the peak photoluminescence (PL) emission energy of TADF molecules measured in toluene from their structure, to aid the discovery of new TADF emitters, and test how honest the error is when the test molecules are truly new (no same-paper siblings or near-copies in training).

## Motivation

Literature-mined molecular datasets are small and full of families: one paper usually reports a series of near-identical molecules. With a random split, near-twins end up in both training and testing, so a model can score well by recognising relatives instead of learning chemistry and physics. Huang and Cole (J. Chem. Inf. Model. 2026, DOI 10.1021/acs.jcim.6c00425) built TadfPL (643 PL records) and reported errors below 0.13 eV using a single stratified random split. Jablonka (arXiv 2602.17730, 2026) showed that models on literature datasets can pick up bibliographic shortcuts (author, journal, year) and recommended group splits as a test, without running them on this task. We re-test TADF emission prediction under progressively stricter splits, and compare feature types, including a physics-guided descriptor set.

## Data source

The journal supplement `ci6c00425_si_002.zip` could not be downloaded (the publisher's site blocked the automated download), so we use the authors' own copy of the TadfPL split files from their GitHub repository, pinned to one commit:

- Repository: `Dingyun-Huang/tadf-photoluminescence-ml-prediction`
- Commit: `e4c89b9ed5e2d058c377023f95ef951b173ff069` (the only commit of these files)
- Files: `src/data_processing/tadf_pl/raw/train.csv`, `val.csv`, `test.csv`
- Downloaded: 2026-12-14 (also recorded in `data/raw/SOURCE.txt`)

No other dataset is used.

## Data counts (measured, next to the paper's figures)

| quantity | measured | paper |
|---|---|---|
| rows (as downloaded) | 651 | 643 |
| exact duplicate rows removed | 3 | - |
| distinct molecules, all solvents | 600 | 593 |
| toluene rows (as downloaded) | 458 | 452 |
| toluene molecules after averaging repeats | 442 | 437 |
| constant RDKit descriptors dropped | 56 | about 56 (earlier run) |
| molecules with NaN partial charges | 1 (germanium compound) | 1 (earlier run) |

The GitHub files are known to differ slightly from the paper's counts; we report them as measured. Two corrections were made to the raw RDKit descriptors (log10 of `Ipc`; charge-binned `PEOE_VSA` values set to NaN for the molecule whose charge calculation fails). Notebook 00, section 4e, explains why.

## Results: mean absolute error (eV)

| experiment | H | A random | B scaffold | C similarity | D publication | E pub + sim |
|---|---|---|---|---|---|---|
| 0: median ruler | 0.288 | 0.310 | 0.308 | 0.322 | 0.308 | 0.325 |
| 1: ridge + RDKit fingerprint | 0.120 | 0.127 | 0.127 | 0.181 | 0.184 | **0.191** |
| 2(i): ridge + 12 generic | | 0.256 | 0.256 | 0.268 | 0.262 | 0.282 |
| 2(ii): ridge + Morgan | | 0.163 | 0.160 | 0.223 | 0.234 | 0.240 |
| 3(i): ridge + 20 physics | | 0.235 | 0.236 | 0.259 | 0.259 | 0.270 |
| 3(ii): ridge + all descriptors | | 0.188 | 0.204 | 0.244 | 0.239 | 0.253 |
| 4(i): forest + 12 generic | | 0.221 | 0.216 | 0.260 | 0.257 | 0.269 |
| 4(ii): forest + Morgan | | 0.175 | 0.171 | 0.211 | 0.217 | 0.222 |
| 4(iii): forest + 20 physics | | 0.179 | 0.183 | 0.221 | 0.218 | 0.235 |
| median nearest-training similarity | 0.706 | 0.721 | 0.714 | 0.550 | 0.586 | 0.520 |

Split E is the reference split because it is the most realistic test of a truly new molecule, not because of its error.

## Results in plain English

1. Every model beats the "always guess the median" ruler on every split, but simple generic descriptors only just do on the strict split E.
2. Every model gets worse when the test molecules have no relatives in training: ridge on fingerprints by about 50% (0.127 to 0.191 eV, 0.163 to 0.240 eV), the forests by 22 to 31%, and ridge on descriptors by 10 to 34%.
3. A scaffold split is no harder than a random one on this data; only paper-based and similarity-based splits remove the family advantage.
4. Huang and Cole's own test split behaves like our random split (similar familiarity, similar error), so their reported error is optimistic for truly new molecules, not wrong.
5. On the strictest split, Huang and Cole's ridge + RDKit fingerprint is still the best model tested (0.191 eV, about 38 nm).
6. The 20 physics-guided descriptors degrade least with ridge and nearly match Morgan with a forest, but do not overtake the fingerprints.
7. Error rises as similarity to the training set falls; adaptive prediction intervals keep about 90% coverage for unfamiliar molecules, where fixed ones drop to 78%.


## Folder map

```
TADF/
  README.md                      this file
  .venv/                         Python virtual environment
  common/tadf_tools.py           fixed settings, loaders, evaluate(), models, plotting helpers
  data/
    raw/                         train.csv, val.csv, test.csv from GitHub + SOURCE.txt
    molecules.csv                one row per toluene molecule (mean eV, repeats, papers, Huang files)
    rdkit_fp.npz                 RDKit path fingerprint (sparse, 65,536 bits)
    morgan.npy                   Morgan fingerprint (2048 bits)
    desc_generic.csv             12 generic descriptors
    desc_physics.csv             20 physics-guided descriptors
    desc_all.csv                 all non-constant RDKit descriptors
    similarity.npy               Tanimoto similarity matrix (Morgan)
    splits.csv                   split H (train/test) and splits A to E (pile 0 to 4), plus group ids
    nearest_similarity.csv       nearest training similarity of every molecule in every split
  00_data_preparation/           notebook 00 + figures/
  experiment_0/                  median ruler
  experiment_1/                  ridge + RDKit fingerprint (Huang and Cole's method), splits H, A to E
  experiment_2/                  ridge + generic descriptors (i), ridge + Morgan (ii)
  experiment_3/                  ridge + physics descriptors (i), ridge + all descriptors (ii)
  experiment_4/                  random forest + generic (i), Morgan (ii), physics (iii)
  experiment_5/                  prediction intervals (split conformal, fixed vs adaptive)
  experiment_6/                  explaining single predictions
  summary/                       master table, charts and answers
```

Every experiment folder has a `figures/` subfolder with every plot (PNG, 200 dpi) and every results table (CSV).

## How to run

Open PowerShell in this folder, then:

```powershell
.\.venv\Scripts\Activate.ps1
```

```powershell
jupyter lab
```

Run `00_data_preparation/00_data_preparation.ipynb` first, then Experiments 0 to 6 in order, then `summary/summary_all_experiments.ipynb`. Experiment 3(ii) and Experiment 4 compare against earlier experiments, so keep that order.
