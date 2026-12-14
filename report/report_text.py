"""
report_text.py
All text of the report, plus small helpers that read the saved results (CSV files) of the
TADF notebooks. Every number in a table is read from those files; numbers quoted in the
prose were copied from the same files and are spot-checked by check_report.py.
"""
import inspect
import math
import re
from pathlib import Path

import nbformat
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
FIGS = ROOT / "report" / "figures"
FIGS.mkdir(parents=True, exist_ok=True)

# ----------------------------------------------------------------------------- front matter facts
TITLE = ("Machine-Learning Prediction of TADF Emission Energy in Toluene: Leakage-Free Evaluation, "
         "Physics-Guided Descriptors and Prediction Intervals")
STUDENTS = [("Ria Mishra", "23/EP/079"), ("Rudraksh Nigotia", "23/EP/134")]
SUPERVISOR = "Dr. Renuka Bokolia"
SUPERVISOR_TITLE = "Assistant Professor, Department of Applied Physics"
DEPARTMENT = "Applied Physics"
DISCIPLINE = "Engineering Physics"
MONTH_YEAR = "DECEMBER 2026"
DTU = "DELHI TECHNOLOGICAL UNIVERSITY"
DTU_ADDR = ["(Formerly Delhi College of Engineering)", "Bawana Road, Delhi-110042"]

# ----------------------------------------------------------------------------- references (IEEE)
REFERENCES = {
    "huang2026": 'D. Huang and J. M. Cole, "Machine-learning predictions of photoluminescence in molecules exhibiting '
                 'thermally activated delayed fluorescence with implicit experimental validation," *J. Chem. Inf. Model.*, '
                 'vol. 66, no. 10, pp. 5757-5763, 2026, doi: 10.1021/acs.jcim.6c00425.',
    "huang2024": 'D. Huang and J. M. Cole, "A database of thermally activated delayed fluorescent molecules '
                 'auto-generated from scientific literature with ChemDataExtractor," *Sci. Data*, vol. 11, Art. no. 80, '
                 '2024, doi: 10.1038/s41597-023-02897-3.',
    "uoyama": 'H. Uoyama, K. Goushi, K. Shizu, H. Nomura and C. Adachi, "Highly efficient organic light-emitting diodes '
              'from delayed fluorescence," *Nature*, vol. 492, no. 7428, pp. 234-238, 2012, doi: 10.1038/nature11687.',
    "jablonka": 'K. M. Jablonka, "Clever materials: when models identify good materials for the wrong reasons," '
                'arXiv:2602.17730, 2026.',
    "rogers": 'D. Rogers and M. Hahn, "Extended-connectivity fingerprints," *J. Chem. Inf. Model.*, vol. 50, no. 5, '
              'pp. 742-754, 2010, doi: 10.1021/ci100050t.',
    "rdkit": 'G. Landrum, "RDKit: open-source cheminformatics," version 2026.09.3. [Online]. Available: '
             'https://www.rdkit.org',
    "ertl": 'P. Ertl, B. Rohde and P. Selzer, "Fast calculation of molecular polar surface area as a sum of '
            'fragment-based contributions and its application to the prediction of drug transport properties," '
            '*J. Med. Chem.*, vol. 43, no. 20, pp. 3714-3717, 2000, doi: 10.1021/jm000942e.',
    "deng": 'J. Deng, Z. Yang, H. Wang, I. Ojima, D. Samaras and F. Wang, "A systematic study of key elements underlying '
            'molecular property prediction," *Nat. Commun.*, vol. 14, Art. no. 6395, 2023, '
            'doi: 10.1038/s41467-023-41948-6.',
    "wu": 'Z. Wu *et al.*, "MoleculeNet: a benchmark for molecular machine learning," *Chem. Sci.*, vol. 9, no. 2, '
          'pp. 513-530, 2018, doi: 10.1039/C7SC02664A.',
    "bemis": 'G. W. Bemis and M. A. Murcko, "The properties of known drugs. 1. Molecular frameworks," *J. Med. Chem.*, '
             'vol. 39, no. 15, pp. 2887-2893, 1996, doi: 10.1021/jm9602928.',
    "greenman": 'K. P. Greenman, W. H. Green and R. Gómez-Bombarelli, "Multi-fidelity prediction of molecular optical '
                'peaks with deep learning," *Chem. Sci.*, vol. 13, no. 4, pp. 1152-1162, 2022, '
                'doi: 10.1039/D1SC05677H.',
    "lei": "J. Lei, M. G'Sell, A. Rinaldo, R. J. Tibshirani and L. Wasserman, \"Distribution-free predictive inference "
           "for regression,\" *J. Am. Stat. Assoc.*, vol. 113, no. 523, pp. 1094-1111, 2018, "
           "doi: 10.1080/01621459.2017.1307116.",
    "angelopoulos": 'A. N. Angelopoulos and S. Bates, "A gentle introduction to conformal prediction and '
                    'distribution-free uncertainty quantification," arXiv:2107.07511, 2021.',
    "srivastava": 'A. Srivastava and K. Kassetty, "Abstention spends its budget on local label variance more than on '
                  'novelty: auditing conformal calibration and selective prediction under molecular scaffold shift," '
                  'arXiv:2611.01512, 2026.',
    "hoerl": 'A. E. Hoerl and R. W. Kennard, "Ridge regression: biased estimation for nonorthogonal problems," '
             '*Technometrics*, vol. 12, no. 1, pp. 55-67, 1970, doi: 10.1080/00401706.1970.10488634.',
    "breiman": 'L. Breiman, "Random forests," *Mach. Learn.*, vol. 45, no. 1, pp. 5-32, 2001, '
               'doi: 10.1023/A:1010933404324.',
    "bajusz": 'D. Bajusz, A. Rácz and K. Héberger, "Why is Tanimoto index an appropriate choice for fingerprint-based '
              'similarity calculations?," *J. Cheminform.*, vol. 7, Art. no. 20, 2015, doi: 10.1186/s13321-015-0069-3.',
    "pedregosa": 'F. Pedregosa *et al.*, "Scikit-learn: machine learning in Python," *J. Mach. Learn. Res.*, vol. 12, '
                 'pp. 2825-2830, 2011.',
    "grimme": 'S. Grimme and C. Bannwarth, "Ultra-fast computation of electronic spectra for large systems by '
              'tight-binding based simplified Tamm-Dancoff approximation (sTDA-xTB)," *J. Chem. Phys.*, vol. 145, '
              'no. 5, Art. no. 054103, 2016, doi: 10.1063/1.4959605.',
}

# ----------------------------------------------------------------------------- data helpers
F = lambda rel: ROOT / rel  # noqa: E731
EXPS = [
    ("0", "median ruler", "experiment_0", "exp0_median", "median", "none"),
    ("1", "ridge + RDKit fingerprint", "experiment_1", "exp1_ridge_rdkitfp", "ridge", "RDKit path fingerprint"),
    ("2(i)", "ridge + 12 generic", "experiment_2", "exp2i_ridge_generic", "ridge", "12 generic descriptors"),
    ("2(ii)", "ridge + Morgan", "experiment_2", "exp2ii_ridge_morgan", "ridge", "Morgan fingerprint"),
    ("3(i)", "ridge + 20 physics", "experiment_3", "exp3i_ridge_physics", "ridge", "20 physics-guided descriptors"),
    ("3(ii)", "ridge + all descriptors", "experiment_3", "exp3ii_ridge_all", "ridge", "161 RDKit descriptors"),
    ("4(i)", "forest + 12 generic", "experiment_4", "exp4i_forest_generic", "random forest", "12 generic descriptors"),
    ("4(ii)", "forest + Morgan", "experiment_4", "exp4ii_forest_morgan", "random forest", "Morgan fingerprint"),
    ("4(iii)", "forest + 20 physics", "experiment_4", "exp4iii_forest_physics", "random forest", "20 physics-guided descriptors"),
]
SPL = ["H", "A", "B", "C", "D", "E"]
f3 = lambda v: "" if (v is None or (isinstance(v, float) and math.isnan(v))) else f"{round(float(v), 4):.3f}"  # noqa: E731


def results(tag):
    for num, name, folder, t, *_ in EXPS:
        if t == tag:
            return pd.read_csv(F(f"{folder}/figures/results_{t}.csv")).set_index("split")
    raise KeyError(tag)


def result_rows(tag, shares=False):
    r = results(tag)
    rows = []
    for s, row in r.iterrows():
        x = [s, int(row["n_test"]), f3(row["MAE_eV"]), f"{row['MAE_nm_approx']:.0f}", f3(row["median_nearest_train_sim"])]
        if shares:
            x += [f"{100 * row['share_near_copy_in_train']:.1f}", f"{100 * row['share_paper_in_train']:.1f}"]
        rows.append(x)
    return rows


RES_HDR = ["Split", "Test molecules", "MAE (eV)", "MAE (nm, approx.)", "Median nearest-training similarity"]
RES_HDR_SH = RES_HDR + ["Near-copy in training (%)", "Same paper in training (%)"]


def round_mae(tag):
    """Per-round MAE recomputed from the saved per-molecule predictions."""
    num, name, folder = [(a, b, c) for a, b, c, t, *_ in EXPS if t == tag][0]
    p = pd.read_csv(F(f"{folder}/figures/predictions_{tag}.csv"))
    return p.groupby(["split", "round"])["abs_error_eV"].mean()


def compare_rows(path, cols):
    d = pd.read_csv(F(path))
    return [[r["split"]] + [f3(r[c]) if not c.startswith("diff") else f"{r[c]:+.3f}" for c in cols] for _, r in d.iterrows()]


# ----------------------------------------------------------------------------- generated figure: pipeline
def make_flowchart():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    path = FIGS / "pipeline_flowchart.png"
    fig, ax = plt.subplots(figsize=(7.2, 8.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 12); ax.axis("off")
    boxes = [
        (5, 11.2, "TadfPL split files (GitHub, pinned commit)\n651 rows, 600 molecules, 294 papers", "#dfe8f3"),
        (5, 9.75, "Clean and filter\nremove 3 exact duplicates; keep toluene (458 rows)\nRDKit canonical SMILES", "#dfe8f3"),
        (5, 8.3, "Average repeat measurements\n442 molecules, mean emission energy (eV)", "#dfe8f3"),
        (2.6, 6.6, "Features\nRDKit path FP | Morgan FP\n12 generic | 20 physics | 161 all", "#e3f1e0"),
        (7.4, 6.6, "Morgan Tanimoto similarity\n442 x 442 matrix\ngroups for splits B to E", "#e3f1e0"),
        (5, 4.85, "Splits: H (Huang) and A random, B scaffold,\nC similarity, D publication, E publication + similarity", "#fbeedd"),
        (5, 3.3, "Models (fitted on training piles only)\nmedian ruler | ridge (alpha = 1.0) | random forest (300 trees)", "#fbeedd"),
        (2.6, 1.35, "Scores\nMAE (eV, nm), nearest-training\nsimilarity (Exp. 0 to 4)", "#f3e0e6"),
        (7.4, 1.35, "Prediction intervals (Exp. 5)\nExplanations (Exp. 6)\nSummary", "#f3e0e6"),
    ]
    for x, y, txt, col in boxes:
        w = 8.6 if x == 5 else 4.4
        ax.add_patch(FancyBboxPatch((x - w / 2, y - 0.58), w, 1.16, boxstyle="round,pad=0.05", fc=col, ec="0.3", lw=0.9))
        ax.text(x, y, txt, ha="center", va="center", fontsize=8.6, family="serif")
    arrows = [((5, 10.6), (5, 10.35)), ((5, 9.15), (5, 8.9)), ((4.0, 7.7), (2.8, 7.2)), ((6.0, 7.7), (7.2, 7.2)),
              ((2.6, 6.0), (4.0, 5.45)), ((7.4, 6.0), (6.0, 5.45)), ((5, 4.25), (5, 3.9)), ((4.0, 2.7), (2.8, 1.95)),
              ((6.0, 2.7), (7.2, 1.95))]
    for a, b in arrows:
        ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color="0.25", lw=1.0))
    fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    return path


# ----------------------------------------------------------------------------- title and front pages
def _center(b, text, size=12, bold=False, after=6, before=0, italic=False, spacing=1.15):
    p = b.doc.add_paragraph()
    from build_report import pformat, font
    pformat(p, "center", spacing, before, after)
    r = p.add_run(text)
    font(r, size, bold, italic)
    return p


def title_page(b):
    _center(b, TITLE.upper(), 16, True, after=24, before=6)
    _center(b, "A PROJECT REPORT", 12, True, after=12)
    _center(b, "SUBMITTED IN PARTIAL FULFILLMENT OF THE REQUIREMENTS", 12, after=0)
    _center(b, "FOR THE AWARD OF THE DEGREE", 12, after=0)
    _center(b, "OF", 12, after=8)
    _center(b, "BACHELOR OF TECHNOLOGY", 13, True, after=0)
    _center(b, "IN", 12, after=0)
    _center(b, DISCIPLINE.upper(), 13, True, after=20)
    _center(b, "Submitted by:", 12, True, after=4)
    for n, r in STUDENTS:
        _center(b, f"{n} ({r})", 12, after=2)
    _center(b, "Under the supervision of", 12, before=16, after=4)
    _center(b, SUPERVISOR, 12, True, after=2)
    _center(b, SUPERVISOR_TITLE, 12, after=16)
    # DTU logo
    from build_report import pformat
    p = b.doc.add_paragraph()
    pformat(p, "center", 1.0, 4, 4)
    p.add_run().add_picture(str(FIGS / "dtu_logo.png"), width=Cm(3.6))
    _center(b, f"DEPARTMENT OF {DEPARTMENT.upper()}", 12, True, before=16, after=2)
    _center(b, DTU, 12, True, after=0)
    for line in DTU_ADDR:
        _center(b, line, 11, after=0)
    _center(b, MONTH_YEAR, 12, True, before=12, after=0)


def institution_header(b):
    _center(b, f"DEPARTMENT OF {DEPARTMENT.upper()}", 12, True, after=0)
    _center(b, DTU, 12, True, after=0)
    for line in DTU_ADDR:
        _center(b, line, 11, after=0)
    _center(b, "", 6, after=10)


def names_and():
    return " and ".join(n for n, _ in STUDENTS)


def rolls_and():
    return " and ".join(r for _, r in STUDENTS)


def declaration(b):
    b.para(f'We, {names_and()}, Roll Nos. {rolls_and()}, students of B. Tech. ({DISCIPLINE}), hereby declare that the '
           f'project Dissertation titled "{TITLE}" which is submitted by us to the Department of {DEPARTMENT}, Delhi '
           'Technological University, Delhi in partial fulfillment of the requirement for the award of the degree of '
           'Bachelor of Technology, is original and not copied from any source without proper citation. This work has '
           'not previously formed the basis for the award of any Degree, Diploma Associateship, Fellowship or other '
           'similar title or recognition.', spacing=2.0, after=18)
    b.para("Place: Delhi", "left", 1.5, after=0)
    b.para("Date: ________", "left", 1.5, after=30)
    for n, r in STUDENTS:
        b.para(f"{n.upper()} ({r})", "right", 1.5, after=0, bold=True)


def certificate(b):
    b.para(f'I hereby certify that the Project Dissertation titled "{TITLE}" which is submitted by {names_and()}, '
           f'Roll Nos. {rolls_and()}, {DEPARTMENT}, Delhi Technological University, Delhi in partial fulfillment of the '
           'requirement for the award of the degree of Bachelor of Technology, is a record of the project work carried '
           'out by the students under my supervision. To the best of my knowledge this work has not been submitted in '
           'part or full for any Degree or Diploma to this University or elsewhere.', spacing=2.0, after=18)
    b.para("Place: Delhi", "left", 1.5, after=0)
    b.para("Date: ________", "left", 1.5, after=30)
    b.para(f"({SUPERVISOR.upper()})", "right", 1.5, after=0, bold=True)
    b.para("SUPERVISOR", "right", 1.5, after=0, bold=True)
    b.para(SUPERVISOR_TITLE, "right", 1.5, after=0)


ABSTRACT = [
    "Thermally activated delayed fluorescence (TADF) molecules harvest both singlet and triplet excitons without "
    "heavy metals, which makes them attractive emitters for organic light-emitting diodes, and predicting their colour "
    "from structure alone would help chemists choose which candidates to make. Machine-learning models trained on "
    "literature data report small errors, but each source paper describes a family of closely related molecules. "
    "Under a random split, near-twins of a test molecule usually remain in training, so the reported error may measure "
    "the recognition of relatives rather than the prediction of genuinely new molecules.",
    "This project re-tests the prediction of the photoluminescence peak energy of TADF molecules measured in toluene. "
    "From the TadfPL dataset of Huang and Cole we kept the toluene rows, removed exact duplicates and averaged repeats "
    "to obtain 442 molecules. Five feature sets were compared: the RDKit path fingerprint used by Huang and Cole, the "
    "Morgan fingerprint, 12 generic descriptors, 20 physics-guided descriptors representing donor strength, acceptor "
    "strength, conjugation and rigidity, and 161 RDKit descriptors. A median baseline, ridge regression and random "
    "forests were scored under six splits of increasing strictness, from Huang's own split and a random split to a "
    "combined publication and similarity split in which no test molecule has a same-paper sibling or a near-copy in "
    "training. Split conformal prediction then attached 90% intervals of fixed and similarity-adaptive width.",
    "Every model beat the median baseline (0.310 eV on the random split, 0.325 eV on the strictest). Huang's test set "
    "behaved like our random split: its median nearest-training similarity was 0.706 against 0.721, and ridge with the "
    "RDKit fingerprint reached 0.120 eV on it and 0.127 eV on the random split. On the strictest split the same model "
    "rose to 0.191 eV (about 38 nm), an increase of about 51%, yet it remained the best model tested. Ridge with the "
    "Morgan fingerprint rose from 0.163 to 0.240 eV. The physics-guided descriptors lost the least accuracy with ridge "
    "(0.235 to 0.270 eV) and came close to the Morgan fingerprint inside a random forest (0.235 against 0.222 eV), but "
    "did not overtake the fingerprints. The error grew as test molecules became less similar to the training set "
    "(0.205 eV above a similarity of 0.55, 0.315 eV below 0.45); fixed intervals covered only 77.6% of the least "
    "familiar molecules, whereas adaptive intervals kept coverage between 88.0% and 92.2% in every familiarity band.",
    "We conclude that random splits make literature-trained TADF models look markedly more accurate than they are for "
    "truly new molecules, and we recommend grouped splits, a similarity-based warning and adaptive intervals as routine "
    "parts of model evaluation.",
]

ACK = [
    f"We express our sincere gratitude to our supervisor, {SUPERVISOR}, {SUPERVISOR_TITLE}, Delhi Technological "
    "University, for her guidance, patience and encouragement throughout this project. Her questions about what the "
    "models had really learned shaped the direction of this work.",
    f"We thank the Department of {DEPARTMENT}, Delhi Technological University, for providing the academic environment "
    "and facilities that made this project possible. We are also grateful to Dr. Dingyun Huang and Prof. Jacqueline M. "
    "Cole for making the TadfPL data openly available, and to the developers of RDKit, scikit-learn and Jupyter, whose "
    "free software was used throughout.",
    "AI tools were used to assist in writing this report; the authors reviewed and verified all content and take "
    "full responsibility for it.",
    "Finally, we thank our families and friends for their constant support.",
]


def abstract(b):
    for t in ABSTRACT:
        b.para(t, spacing=2.0, after=0, first_indent=1.0)


def acknowledgement(b):
    for t in ACK:
        b.para(t, spacing=2.0, after=0, first_indent=1.0)
    b.para("", spacing=1.0)
    for n, r in STUDENTS:
        b.para(n.upper(), "right", 1.5, after=0, bold=True)


SYMBOLS = [
    ("E", "photon or emission energy (eV)"),
    ("λ", "wavelength (nm)"),
    ("h, c", "Planck constant; speed of light"),
    ("k_{B}T", "thermal energy, about 0.026 eV at room temperature"),
    ("S_{0}, S_{1}, T_{1}", "ground singlet, lowest excited singlet and lowest triplet states"),
    ("ΔE_{ST}", "singlet-triplet energy gap, E(S_{1}) - E(T_{1})"),
    ("J", "electron exchange integral"),
    ("IP, EA", "ionisation potential of the donor; electron affinity of the acceptor"),
    ("x_{j}, w_{j}", "j-th feature of a molecule; its ridge weight"),
    ("α", "ridge penalty strength (1.0 in this work)"),
    ("y, ŷ", "measured and predicted emission energy"),
    ("T(A,B)", "Tanimoto similarity of molecules A and B"),
    ("q", "conformal radius of a prediction interval"),
    ("s(x)", "similarity-adaptive interval scale"),
    ("δ", "adaptive offset (ADAPTIVE_OFFSET = 0.1)"),
    ("CT", "charge transfer"),
    ("DOI", "digital object identifier of a paper"),
    ("ECFP", "extended-connectivity fingerprint (Morgan fingerprint)"),
    ("HOMO, LUMO", "highest occupied and lowest unoccupied molecular orbitals"),
    ("ISC, RISC", "intersystem crossing; reverse intersystem crossing"),
    ("MAE", "mean absolute error"),
    ("MR", "multi-resonance (boron/nitrogen TADF emitters)"),
    ("OLED", "organic light-emitting diode"),
    ("PL", "photoluminescence"),
    ("SMILES", "simplified molecular-input line-entry system"),
    ("TADF", "thermally activated delayed fluorescence"),
    ("TPSA", "topological polar surface area"),
    ("Splits H, A to E", "Huang's split; random, scaffold, similarity, publication, publication + similarity"),
]


def symbols(b):
    from build_report import pformat, add_rich
    t = b.doc.add_table(rows=1 + len(SYMBOLS), cols=2)
    t.style = "Table Grid"
    for j, h in enumerate(["Symbol / abbreviation", "Meaning"]):
        p = t.cell(0, j).paragraphs[0]; pformat(p, "left", 1.0, 2, 2); add_rich(p, h, 11, bold=True)
    for i, (s, m) in enumerate(SYMBOLS, 1):
        p = t.cell(i, 0).paragraphs[0]; pformat(p, "left", 1.0, 1, 1); add_rich(p, s, 11)
        p = t.cell(i, 1).paragraphs[0]; pformat(p, "left", 1.0, 1, 1); add_rich(p, m, 11)
    for row in t.rows:
        row.cells[0].width = Cm(4.2); row.cells[1].width = Cm(10.4)


def publications(b):
    b.para("None.", "left")


# ----------------------------------------------------------------------------- blocks
def blocks():
    from report_chapters import chapters
    B = [("title_page",),
         ("prelim", "CANDIDATE'S DECLARATION", "P_DECL", institution_header), ("custom", declaration),
         ("prelim", "CERTIFICATE", "P_CERT", institution_header), ("custom", certificate),
         ("prelim", "ABSTRACT", "P_ABS"), ("custom", abstract),
         ("prelim", "ACKNOWLEDGEMENT", "P_ACK"), ("custom", acknowledgement),
         ("toc",), ("lot",), ("lof",),
         ("prelim", "LIST OF SYMBOLS, ABBREVIATIONS AND NOMENCLATURE", "P_SYM"), ("custom", symbols),
         ("main",)]
    B += chapters()
    B += [("references",)]
    import style_edits
    return style_edits.apply(B, extra_texts=[ACK])
