"""Chapters 1 to 6 and the appendices."""
from report_text import (EXPS, F, ROOT, RES_HDR, RES_HDR_SH, f3, make_flowchart, result_rows, results, round_mae)
from report_results import chapter4, chapter5, chapter6, appendices
import pandas as pd

P = lambda t, **k: ("p", t, k) if k else ("p", t)  # noqa: E731


def chapter1():
    return [
        ("chapter", 1, "Introduction"),
        ("h2", "General"),
        P("Organic light-emitting diodes (OLEDs) now light the screens of most smartphones and many televisions. In an "
          "OLED, electrons and holes are injected from opposite electrodes into thin organic layers, where they meet on "
          "an emitter molecule and form an excited state. When the excited molecule returns to its ground state, it "
          "releases the energy as a photon, and the energy of that photon decides the colour that the viewer sees. The "
          "emitter therefore controls two things that matter most for a display: how much of the electrical energy "
          "becomes light, and what colour the light has."),
        P("Designing a new emitter is slow and costly. A candidate molecule must be planned, synthesised over several "
          "steps, purified and then characterised, and only at the end of this chain does the chemist learn whether it "
          "emits the intended colour. A reliable way to estimate the emission colour from the molecular structure "
          "alone, before any synthesis, would let researchers screen many ideas on a computer and spend laboratory time "
          "only on the most promising ones. Quantum-chemical calculations can provide such estimates, but they are "
          "expensive for the large molecules used in OLEDs and are not always accurate for excited states. Data-driven "
          "models, trained on measurements that are already published, offer a cheaper route, and this project asks "
          "how far that route can be trusted."),
        ("h2", "Thermally Activated Delayed Fluorescence in Brief"),
        P("When an electron and a hole combine, the spins of the two unpaired electrons can be arranged in four ways. "
          "One arrangement gives a singlet state with total spin zero, and three arrangements give triplet states with "
          "total spin one. Spin statistics therefore produce about 25% singlets and 75% triplets. In a conventional "
          "fluorescent emitter only the singlets emit light quickly, because the return from a triplet to the singlet "
          "ground state is spin-forbidden; the triplets, three quarters of all excitations, are largely wasted as heat."),
        P("Phosphorescent emitters solve this problem with heavy metals such as iridium or platinum, whose strong "
          "spin-orbit coupling makes triplet emission allowed. These metals are scarce and expensive, and stable blue "
          "phosphorescent emitters have proved difficult to make. Thermally activated delayed fluorescence (TADF) "
          "offers a metal-free alternative. If the energy gap between the lowest singlet and triplet states is small, "
          "of the order of the thermal energy at room temperature, triplets can be converted back into singlets by "
          "absorbing a little heat, a process called reverse intersystem crossing. The recycled singlets then emit as "
          "fluorescence that appears after a delay. Uoyama *et al.* showed in 2012 that purely organic molecules "
          "designed in this way can reach internal efficiencies close to 100% in OLEDs {cite:uoyama}, and TADF has "
          "since become one of the most active areas of emitter research."),
        ("h2", "Machine Learning for Molecules"),
        P("Machine learning builds a model that maps a description of a molecule to a property of interest, using "
          "examples whose property has already been measured. Once trained, such a model can predict the property of "
          "a new molecule in milliseconds. For TADF emitters, the examples come mainly from the scientific literature: "
          "thousands of papers report the emission peaks of newly made molecules, and text-mining tools can collect "
          "these values into databases {cite:huang2024}."),
        P("Literature-mined datasets have two features that make the evaluation of such models delicate. First, they "
          "are small, often a few hundred to a few thousand molecules, so a model can easily have more adjustable "
          "parameters than training examples. Second, they are organised in families. A typical paper reports a series "
          "of molecules that share a core and differ by one substituent, one donor unit or one linking position. If "
          "the dataset is split into training and test sets at random, most test molecules will have a close relative "
          "from the same paper in the training set. A model can then score well simply by recognising the relative and "
          "copying its value, without learning the chemistry that sets the emission energy. This form of data leakage "
          "does not make a model useless, but it can make the reported error much smaller than the error a chemist "
          "would meet when predicting a genuinely new molecule."),
        ("h2", "Motivation"),
        P("Huang and Cole recently assembled TadfPL, a dataset of 643 photoluminescence records of TADF molecules, and "
          "trained models that predict the emission peak from the structure {cite:huang2026}. They reported errors below "
          "0.13 eV, evaluated on a single stratified random split of the data. In parallel, Jablonka examined several "
          "materials datasets, including the emission wavelengths of TADF emitters, and found that models trained on "
          "chemical descriptors can predict the author, journal and year of a record well above chance; these "
          "bibliographic signals alone were sometimes enough to predict the property {cite:jablonka}. Jablonka "
          "therefore recommended routine falsification tests such as group splits."),
        P("These two results raise a direct question. How much of the reported accuracy of TADF emission models comes "
          "from chemistry, and how much from recognising members of the same family? The question matters in practice, "
          "because the purpose of such a model is to guide the discovery of molecules that do not yet exist, and those "
          "molecules will rarely have a near-copy in any training set. This project answers the question by re-testing "
          "TADF emission prediction under progressively stricter splits of the same data, and by comparing different "
          "ways of describing the molecules, including a set of descriptors chosen from the physics of the emission."),
        ("h2", "Objectives"),
        ("numbered", [
            "To prepare a clean, single-solvent (toluene) version of the TadfPL data with one row per molecule, and to "
            "report every count openly against the published figures.",
            "To build six train-test splits of increasing strictness, from random to publication-plus-similarity "
            "groups, and to measure how familiar the test molecules are in each.",
            "To reproduce the ridge-regression method of Huang and Cole on our data and to compare its error on their "
            "split with its error on our stricter splits.",
            "To compare five molecular representations, including a 20-descriptor set guided by the physics of "
            "charge-transfer emission, with linear and non-linear models.",
            "To check whether the learned weights of the physics-guided model agree with physical expectation.",
            "To attach calibrated prediction intervals to each prediction and to test whether a similarity-based "
            "warning identifies the predictions that should not be trusted.",
        ]),
        ("h2", "Organisation of the Report"),
        P("Chapter 2 reviews the literature on TADF emitters, data-driven TADF studies, molecular representations, "
          "evaluation under distribution shift and conformal prediction, and identifies the gap addressed here. "
          "Chapter 3 explains the physics of emission and the machine-learning ideas that the project relies on. "
          "Chapter 4 describes the data, the features, the splits, the models and the experimental design. Chapter 5 "
          "presents and discusses the results of Experiments 0 to 6. Chapter 6 states the conclusions, proposes a "
          "practical evaluation protocol and outlines future work. The appendices list the notebooks, the descriptor "
          "sets, detailed result tables and the key code."),
    ]


def chapter2():
    return [
        ("chapter", 2, "Literature Review"),
        ("h2", "Introduction"),
        P("This chapter surveys five bodies of work that meet in this project: the design of TADF emitters, the TadfPL "
          "data and earlier data-driven TADF studies, the ways in which molecules are turned into numbers, the "
          "evaluation of models when test data differ from training data, and conformal prediction for uncertainty. "
          "It closes by stating the gap that this project addresses."),
        ("h2", "TADF Emitters"),
        P("The design rule behind most TADF emitters follows from the need for a small singlet-triplet gap. The gap is "
          "proportional to the exchange interaction between the two unpaired electrons, which in turn depends on how "
          "much the highest occupied and lowest unoccupied orbitals overlap. Chemists reduce this overlap by joining an "
          "electron-rich donor unit, such as carbazole, phenoxazine or an acridan, to an electron-poor acceptor unit, "
          "such as a triazine, a sulfone, a ketone or a benzonitrile, usually with a strong twist between them. The "
          "highest occupied orbital then sits mainly on the donor and the lowest unoccupied orbital on the acceptor, "
          "and the lowest excited state has charge-transfer character. Uoyama *et al.* used carbazolyl dicyanobenzene "
          "molecules built on this principle to demonstrate highly efficient OLEDs based on delayed fluorescence "
          "{cite:uoyama}."),
        P("A second class, the multi-resonance (MR) emitters, achieves the orbital separation differently. In rigid, "
          "fused frameworks containing boron and nitrogen (or oxygen) atoms, the opposite electronic effects of these "
          "atoms place the two orbitals on alternating atoms of the same skeleton. MR emitters give narrow emission "
          "bands, often in the blue to green region. Because the charge moves only between neighbouring atoms, their "
          "emission energy follows different rules from the donor-acceptor class, and a model that treats every "
          "nitrogen as a donor may misjudge them."),
        ("h2", "TadfPL and Data-Driven TADF Work"),
        P("Huang and Cole built a database of TADF molecules automatically from the scientific literature with the "
          "text-mining tool ChemDataExtractor {cite:huang2024}. Text mining makes it possible to gather thousands of "
          "records quickly, but each record carries the context of its source paper, and a subset of records needs "
          "manual checking. From this resource the same authors prepared TadfPL, a set of 643 photoluminescence records "
          "with molecular structures, solvents and peak wavelengths, and trained models to predict the peak "
          "{cite:huang2026}. One of their simplest and most effective recipes combined ridge regression with an RDKit "
          "path fingerprint (paths of 4 to 10 atoms folded into 65,536 bits), and they reported errors below 0.13 eV "
          "on a stratified random test split. They also released their train, validation and test files, which we use "
          "here as split H."),
        ("h2", "Molecular Representations"),
        P("A model needs every molecule to be described by a fixed-length list of numbers. Two broad families are used. "
          "Fingerprints record which small structural pieces are present. The extended-connectivity or Morgan "
          "fingerprint describes the circular neighbourhood of every atom up to a chosen radius and hashes each "
          "neighbourhood into a bit {cite:rogers}. The RDKit path fingerprint instead enumerates linear and branched "
          "paths of bonded atoms within a chosen length range {cite:rdkit}. Descriptors, by contrast, are computed "
          "whole-molecule properties such as the molecular weight, the number of rings, the octanol-water partition "
          "coefficient or the topological polar surface area (TPSA), which is obtained as a sum of fragment "
          "contributions {cite:ertl}. RDKit provides about two hundred such descriptors {cite:rdkit}."),
        P("Deng *et al.* carried out a systematic study of the elements that control molecular property prediction "
          "{cite:deng}. Their work indicates that simple fixed representations such as fingerprints and descriptors "
          "remain strong baselines against learned representations, and that conclusions depend strongly on the "
          "dataset and on how it is split. This supports our choice of fixed representations and simple models, with "
          "the emphasis placed on evaluation."),
        ("h2", "Evaluation under Distribution Shift"),
        P("A model is useful only if it predicts molecules that differ from those it was trained on. The MoleculeNet "
          "benchmark made this concern standard by offering a scaffold split alongside the random split {cite:wu}. "
          "The scaffold is the Bemis-Murcko framework, the ring systems and the chains that link them, obtained by "
          "removing all side chains {cite:bemis}. Placing all molecules with the same scaffold on one side of the "
          "split prevents a model from seeing the exact framework of a test molecule. For optical properties of dyes, "
          "Greenman *et al.* trained deep models on experimental absorption and emission peaks, combined them with "
          "lower-cost computed values, and examined how the error grows when the test molecules are structurally "
          "distinct from the training molecules {cite:greenman}."),
        P("Jablonka sharpened the concern for literature data {cite:jablonka}. Across five tasks, including the emission "
          "wavelength of TADF emitters, models trained on ordinary chemical descriptors predicted bibliographic "
          "metadata such as the author, journal and year, and the predicted metadata alone could sometimes rival "
          "descriptor-based models of the property. The study argued that good benchmark scores do not prove "
          "chemical understanding and called for routine group and time splits and metadata ablations."),
        ("h2", "Conformal Prediction"),
        P("A point prediction says nothing about its own reliability. Conformal prediction provides intervals with a "
          "guaranteed average coverage under the single assumption that calibration and test data are exchangeable. "
          "In split conformal prediction, a model is fitted on one part of the data, its absolute errors are measured "
          "on a separate calibration part, and a quantile of those errors sets the interval radius {cite:lei}. "
          "Angelopoulos and Bates give an accessible introduction to the method and its variants, including "
          "intervals whose width is scaled by an estimate of difficulty {cite:angelopoulos}. Srivastava and Kassetty "
          "recently audited conformal calibration for molecular property models under a scaffold shift and found that "
          "coverage depends on where the calibration molecules come from: calibrating on molecules similar to the "
          "training set gave coverage below the target, while calibrating on novel scaffolds recovered it "
          "{cite:srivastava}. They also found that interval width tracked local label variance more than chemical "
          "novelty."),
        ("h2", "Research Gap"),
        P("The studies above establish that random splits can flatter molecular models and that literature data carry "
          "non-chemical signals. For TADF emission, however, we did not find a study that scores the same models and "
          "features under a ladder of splits from random to publication-plus-similarity groups, that compares a "
          "physics-guided descriptor set with fingerprints under these splits, and that attaches calibrated, "
          "similarity-aware intervals to the predictions. Table {tab:novelty} summarises this position for each "
          "experiment and split. The label \"no prior report found\" reflects our own literature search and is not "
          "proof that no such study exists."),
        ("table", "novelty",
         "Novelty matrix of the experiments of this project against the splits used (P = previously reported, "
         "PD = partly reported for non-TADF dyes, N = no prior report found in our literature search)",
         ["Experiment (model + features)", "H", "A", "B", "C", "D", "E"],
         [["0: median ruler", "N", "N", "N", "N", "N", "N"],
          ["1: ridge + RDKit path fingerprint", "P {cite:huang2026}", "P {cite:huang2026}", "N", "N", "N", "N"],
          ["2(i): ridge + 12 generic descriptors", "-", "N", "N", "N", "N", "N"],
          ["2(ii): ridge + Morgan fingerprint", "-", "PD {cite:greenman}", "PD {cite:greenman}", "N", "N", "N"],
          ["3(i): ridge + 20 physics-guided descriptors", "-", "N", "N", "N", "N", "N"],
          ["3(ii): ridge + all RDKit descriptors", "-", "N", "N", "N", "N", "N"],
          ["4(i): forest + 12 generic descriptors", "-", "N", "N", "N", "N", "N"],
          ["4(ii): forest + Morgan fingerprint", "-", "PD {cite:greenman}", "PD {cite:greenman}", "N", "N", "N"],
          ["4(iii): forest + 20 physics-guided descriptors", "-", "N", "N", "N", "N", "N"],
          ["5: conformal intervals (ridge + Morgan)", "-", "-", "-", "-", "-", "N"],
          ["6: per-prediction explanations (ridge + Morgan)", "-", "-", "-", "-", "-", "N"]],
         [5.4, 1.5, 1.5, 1.5, 1.2, 1.2, 1.2], 9),
        P("A dash in Table {tab:novelty} means that the combination was not run in this project. The labels for "
          "split A treat a random split as comparable to the stratified random split of Huang and Cole."),
    ]


def chapter3():
    physics = [
        ("Donor strength", "fr_aniline", "aryl-amine (aniline-type) nitrogen groups", "-"),
        ("Donor strength", "NumAliphaticHeterocycles", "non-aromatic rings containing a heteroatom", "-"),
        ("Donor strength", "fr_ether", "ether oxygens (C-O-C)", "-"),
        ("Donor strength", "MinPartialCharge", "most negative Gasteiger charge", "+"),
        ("Acceptor strength", "NumHAcceptors", "N and O atoms with lone pairs", "-"),
        ("Acceptor strength", "fr_Ar_N", "aromatic nitrogens", "-"),
        ("Acceptor strength", "fr_nitrile", "cyano (C≡N) groups", "-"),
        ("Acceptor strength", "fr_sulfone", "sulfone (SO_{2}) groups", "-"),
        ("Acceptor strength", "fr_C_O_noCOO", "ketone-type C=O groups", "-"),
        ("Acceptor strength", "fr_halogen", "halogen atoms", "-"),
        ("Acceptor strength", "MaxPartialCharge", "most positive Gasteiger charge", "-"),
        ("Acceptor strength", "MaxEStateIndex", "largest electrotopological state", "-"),
        ("CT polarity", "TPSA", "topological polar surface area", "-"),
        ("Boron / MR", "PEOE_VSA13", "surface area of strongly positive atoms", "+"),
        ("Conjugation and size", "NumAromaticCarbocycles", "all-carbon aromatic rings", "-"),
        ("Conjugation and size", "fr_bicyclic", "fused ring systems", "-"),
        ("Conjugation and size", "FractionCSP3", "fraction of sp^{3} carbons", "+"),
        ("Twist and rigidity", "NumRotatableBonds", "freely rotating single bonds", "-"),
        ("Twist and rigidity", "NumSpiroAtoms", "spiro junction atoms", "+"),
        ("Twist and rigidity", "fr_aryl_methyl", "methyl groups on aromatic rings", "+"),
    ]
    return [
        ("chapter", 3, "Theoretical Background"),
        ("h2", "Physics of Emission"),
        ("h3", "Photon energy and wavelength"),
        P("Light of wavelength λ consists of photons of energy"),
        ("eq", "planck", r"E = \dfrac{hc}{\lambda}"),
        P("where h is the Planck constant and c is the speed of light. With E in electronvolts and λ in nanometres, "
          "Equation ({eq:planck}) becomes"),
        ("eq", "ev", r"E\,(\mathrm{eV}) = \dfrac{1239.84}{\lambda\,(\mathrm{nm})} \approx \dfrac{1240}{\lambda\,(\mathrm{nm})}"),
        P("so that green light at 500 nm carries about 2.48 eV. This project predicts the energy rather than the "
          "wavelength, because energy differences correspond directly to the electronic quantities discussed below. "
          "Equation ({eq:ev}) also shows that a fixed energy error corresponds to a larger wavelength error at long "
          "wavelengths, a point used in Section 3.2.6."),
        ("h3", "Orbitals, excited states and the Stokes shift"),
        P("In a simple orbital picture, the ground state S_{0} has all electrons paired in the lowest orbitals. The "
          "highest occupied molecular orbital (HOMO) and the lowest unoccupied molecular orbital (LUMO) bound the "
          "optical gap. Absorbing a photon promotes an electron from the HOMO to the LUMO and creates an excited state. "
          "Before it emits, the excited molecule relaxes: bonds lengthen or shorten and nearby solvent molecules "
          "reorient. Emission therefore occurs from a relaxed geometry at lower energy than absorption, and the "
          "difference"),
        ("eq", "stokes", r"\Delta_{\mathrm{Stokes}} = E_{\mathrm{abs}} - E_{\mathrm{em}}"),
        P("is the Stokes shift. The quantity predicted in this project is the peak of the photoluminescence band, "
          "E_{em}."),
        ("h3", "Conjugation and the particle in a box"),
        P("Delocalised π electrons in a conjugated system behave roughly like a particle confined in a one-dimensional "
          "box of length L, whose allowed energies are"),
        ("eq", "box", r"E_n = \dfrac{n^2 h^2}{8 m_e L^2}, \qquad n = 1, 2, 3, \ldots"),
        P("where m_{e} is the electron mass. A longer box lowers every level and narrows the gaps between them, which "
          "is why extending the conjugation of a donor or acceptor generally shifts the emission to lower energy, that "
          "is, towards the red."),
        ("h3", "Singlets, triplets and reverse intersystem crossing"),
        P("The spin multiplicity of a state with total spin quantum number S is"),
        ("eq", "mult", r"\mathrm{multiplicity} = 2S + 1"),
        P("so that S = 0 gives a singlet and S = 1 a triplet. For two unpaired electrons in the same pair of orbitals, "
          "the singlet lies above the triplet by twice the exchange integral J:"),
        ("eq", "dest", r"\Delta E_{\mathrm{ST}} = E(S_1) - E(T_1) = 2J"),
        P("J is large when the two orbitals overlap and small when they are separated in space, which is why "
          "donor-acceptor molecules with little HOMO-LUMO overlap have small gaps. Intersystem crossing (ISC) converts "
          "singlets into triplets; reverse intersystem crossing (RISC) converts triplets back into singlets. RISC is "
          "uphill by ΔE_{ST}, and its rate follows a Boltzmann factor,"),
        ("eq", "boltz", r"k_{\mathrm{RISC}} \propto \exp\!\left(-\dfrac{\Delta E_{\mathrm{ST}}}{k_B T}\right)"),
        P("where k_{B}T ≈ 0.026 eV at room temperature. A gap of 0.1 eV or less therefore allows efficient thermal "
          "up-conversion of triplets, the essence of TADF."),
        ("h3", "The charge-transfer energy"),
        P("In a donor-acceptor TADF molecule, the emitting state is a charge-transfer (CT) state in which an electron "
          "has moved from the donor to the acceptor. A useful first estimate of its energy, in the spirit of the "
          "Weller relation, is"),
        ("eq", "ct", r"E_{\mathrm{CT}} \approx IP(D) - EA(A) - \dfrac{e^2}{4\pi\varepsilon_0 \varepsilon_r r_{DA}}"),
        P("where IP(D) is the ionisation potential of the donor, EA(A) the electron affinity of the acceptor and the "
          "last term the Coulomb attraction between the separated charges at distance r_{DA} in a medium of relative "
          "permittivity ε_{r}. Equation ({eq:ct}) explains the main design rules: a stronger donor (smaller IP) or a "
          "stronger acceptor (larger EA) gives a smaller gap and redder light. The twist between donor and acceptor "
          "changes their coupling and therefore shifts the energy moderately. Multi-resonance emitters do not follow "
          "this simple picture."),
        ("h3", "Solvatochromism and vibrations"),
        P("A CT state carries a large dipole moment. A polar solvent reorganises around that dipole and lowers the "
          "energy of the excited state, so the same molecule emits at a longer wavelength in a polar solvent. This "
          "solvatochromism can shift the peak by tenths of an electronvolt. To compare molecules fairly, this project "
          "uses measurements in a single solvent, toluene, which is nearly non-polar and is the most common solvent "
          "in the dataset. Molecular vibrations mainly broaden the band and contribute to the Stokes shift and to "
          "non-radiative losses; they influence the position of the peak much less than the electronic factors above."),
        ("h2", "Machine Learning Fundamentals"),
        ("h3", "Supervised regression"),
        P("In supervised regression, each example i has a feature vector x_{i} and a measured target y_{i}, here the "
          "emission energy. A model is a function f that returns a prediction ŷ = f(x). It is fitted on a training set "
          "and judged on a test set of molecules that it has not seen. The goal is generalisation: a small error on "
          "new molecules, not merely on the training molecules."),
        ("h3", "Overfitting and the baseline"),
        P("A model with many adjustable parameters can fit the training data almost perfectly, including its noise, "
          "and then predict new data poorly. This is overfitting. The risk is high here, because some feature sets "
          "contain thousands of features for about 350 training molecules. To judge whether a model has learned "
          "anything at all, we also use a baseline that ignores the structure and always predicts the median energy "
          "of the training molecules. We call it the median ruler: any useful model must beat it."),
        ("h3", "Linear least squares and ridge regression"),
        P("A linear model predicts"),
        ("eq", "linear", r"\hat{y} = w_0 + \sum_{j=1}^{p} w_j x_j"),
        P("Ordinary least squares chooses the weights that minimise the sum of squared errors,"),
        ("eq", "ols", r"\min_{w}\; \sum_{i=1}^{n} \left(y_i - \hat{y}_i\right)^2"),
        P("When the number of features p exceeds the number of molecules n, this problem has infinitely many exact "
          "solutions, and correlated features can receive huge weights of opposite sign. Ridge regression adds a "
          "penalty on the size of the weights {cite:hoerl}:"),
        ("eq", "ridge", r"\min_{w}\; \sum_{i=1}^{n} \left(y_i - \hat{y}_i\right)^2 + \alpha \sum_{j=1}^{p} w_j^2"),
        P("The penalty strength α trades closeness of fit against small, stable weights, and it shares credit among "
          "correlated features instead of letting one of them dominate. In this project α = 1.0 for every ridge model, "
          "fixed in advance and never tuned on test data. Because a ridge prediction is a sum of contributions, it can "
          "also be explained term by term, which Experiment 6 uses."),
        ("h3", "Decision trees and random forests"),
        P("A decision tree predicts by asking a sequence of yes-or-no questions about the features, such as whether a "
          "molecule has more than eight aromatic rings, and returning the mean target of the training molecules that "
          "reach the same leaf. A single deep tree overfits. A random forest grows B trees, each on a bootstrap sample "
          "of the training molecules and with a random subset of features considered at each split, and averages "
          "them {cite:breiman}:"),
        ("eq", "forest", r"\hat{y}(x) = \dfrac{1}{B} \sum_{b=1}^{B} T_b(x)"),
        P("Averaging many decorrelated trees reduces variance. Unlike a linear model, a forest can represent "
          "interactions, for example an effect of an acceptor that depends on which donor is present, but it cannot "
          "predict values outside the range seen in training. We use B = 300 trees and a fixed random seed of 42 "
          "{cite:pedregosa}."),
        ("h3", "Standardisation"),
        P("Descriptors have very different scales, from fractions to molecular weights in the thousands. Before ridge "
          "regression, each descriptor is standardised,"),
        ("eq", "z", r"z_j = \dfrac{x_j - \mu_j^{\mathrm{train}}}{\sigma_j^{\mathrm{train}}}"),
        P("using the mean and standard deviation of the training molecules only, so that the penalty treats every "
          "descriptor fairly. Missing values are filled with the training median in the same way. Computing these "
          "statistics on all molecules would let information from the test set leak into training."),
        ("h3", "Mean absolute error"),
        P("Accuracy is measured by the mean absolute error,"),
        ("eq", "mae", r"\mathrm{MAE} = \dfrac{1}{n} \sum_{i=1}^{n} \left| y_i - \hat{y}_i \right|"),
        P("in electronvolts. Differentiating Equation ({eq:ev}) gives an approximate wavelength error,"),
        ("eq", "dlam", r"\Delta\lambda \approx \dfrac{\lambda^2}{1240}\,\Delta E"),
        P("so that at 500 nm an error of 0.1 eV corresponds to about 20 nm."),
        ("h3", "Cross-validation and data leakage"),
        P("With only a few hundred molecules, a single test set gives a noisy estimate. In k-fold cross-validation the "
          "molecules are divided into k piles; in each of k rounds one pile is the test set and the others form the "
          "training set, so that every molecule is predicted exactly once by a model that did not see it. We use "
          "k = 5. Data leakage occurs when information about the test molecules reaches the model during training, "
          "either through preprocessing statistics or, more subtly, through near-identical relatives of the test "
          "molecules in the training piles. The splits of Section 3.5 are designed to control the second kind."),
        ("h2", "Molecular Representations"),
        ("h3", "SMILES"),
        P("A SMILES string writes a molecule as a line of text. Atoms are given by their symbols, lower-case letters "
          "denote aromatic atoms, branches appear in parentheses and ring closures are marked by digits. Toluene, a "
          "benzene ring carrying a methyl group, is written Cc1ccccc1. Because one molecule can be written in several "
          "ways, all strings were rewritten in RDKit's canonical form {cite:rdkit}."),
        ("h3", "Morgan fingerprint"),
        P("The Morgan fingerprint assigns to every atom an identifier for its neighbourhood at radius 0 (the atom "
          "itself), radius 1 (with its direct neighbours) and radius 2 (with neighbours of neighbours), and hashes each "
          "distinct neighbourhood into one of 2048 bits {cite:rogers}. Identical neighbourhoods set the same bit, so "
          "symmetry reduces the count. For toluene (Fig. {fig:toluene}), notebook 00 found 11 set bits: 3 at radius 0 "
          "(the methyl carbon, the ring carbon bearing it, and a ring CH shared by five atoms), 4 at radius 1 and 4 at "
          "radius 2. Because many neighbourhoods are folded into a limited number of bits, two different patterns can "
          "set the same bit, an event called a bit collision."),
        ("fig", "toluene", ["00_data_preparation/figures/toluene_atoms.png"],
         "Toluene with RDKit atom numbers, the worked example used for the Morgan fingerprint (11 set bits)", 6.5),
        ("h3", "RDKit path fingerprint"),
        P("The RDKit path fingerprint enumerates paths of bonded atoms, here between 4 and 10 atoms long, and hashes "
          "each path into one of 65,536 bits {cite:rdkit}. These are the settings of Huang and Cole {cite:huang2026}. "
          "Longer paths can capture larger units such as a whole carbazole attached to a phenylene linker. Across our "
          "molecules a median of 5977 bits were set per molecule, so the matrix is stored in sparse form."),
        ("h3", "Descriptor sets"),
        P("Three descriptor sets were used. The generic set contains 12 common properties, such as molecular weight, "
          "ring counts, TPSA {cite:ertl} and the octanol-water partition coefficient (Appendix 2). The full set "
          "contains every RDKit descriptor that is not constant across our molecules, 161 in total. The physics-guided "
          "set contains 20 descriptors chosen to stand in for the factors of Section 3.1: donor strength, acceptor "
          "strength, CT polarity, boron multi-resonance character, conjugation and size, and twist and rigidity "
          "(Table {tab:physics}). The table also lists the sign of the effect on emission energy that physics leads us "
          "to expect, which Experiment 3(i) tests."),
        ("table", "physics", "The 20 physics-guided descriptors, the factor each represents and the expected sign of "
         "its effect on the emission energy (- redder, + bluer)",
         ["Physical factor", "Descriptor", "What it counts or measures", "Expected sign"],
         [list(x) for x in physics], [3.3, 4.4, 5.6, 1.6], 9),
        P("These are two-dimensional proxies computed from the structural formula. They contain no orbital energies, "
          "no twist angles and no vibrational information, and RDKit perceives the nitrogen atoms of B/N "
          "multi-resonance cores as ordinary aryl amines, so such cores resemble strong donors to these descriptors."),
        ("h2", "Tanimoto Similarity"),
        P("The similarity of two molecules A and B is measured by the Tanimoto coefficient of their Morgan "
          "fingerprints {cite:bajusz},"),
        ("eq", "tanimoto", r"T(A,B) = \dfrac{c}{a + b - c}"),
        P("where a and b are the numbers of bits set in A and B, and c is the number set in both. T equals 1 for "
          "identical fingerprints and 0 when no bit is shared. As a worked example from notebook 00, toluene and "
          "ethylbenzene share 7 bits out of 18 set in either, giving T = 7/18 = 0.389, while toluene and "
          "4-methylpyridine share 7 out of 17, giving 0.412. In this work, two molecules with T ≥ 0.65 are called "
          "near-copies. The same similarity is used to build the splits and to measure how familiar each test "
          "molecule is: its nearest-training similarity is its highest T to any training molecule."),
        ("h2", "Train-Test Splits"),
        P("Six splits are compared. Split H is the split of Huang and Cole: their train and validation files form the "
          "training set and their test file the test set, used once. The other five use five-fold cross-validation "
          "and differ in what they keep together."),
        ("bullets", [
            "**A, random.** Molecules are shuffled and dealt into five piles; relatives can fall on both sides.",
            "**B, scaffold.** Molecules with the same Bemis-Murcko scaffold {cite:bemis} form a group (Fig. "
            "{fig:scaffold}); groups are never split.",
            "**C, similarity.** Every pair with T ≥ 0.65 is linked, and links are chained: if A is linked to B and B "
            "to C, all three form one group, even if A and C are not similar. Chaining is computed with a union-find "
            "algorithm. No test molecule can then have a near-copy in training.",
            "**D, publication.** Molecules reported by the same paper (DOI) form a group, again chained, so that no "
            "test molecule has a same-paper sibling in training.",
            "**E, publication + similarity.** Both kinds of link are chained together. This is the strictest split "
            "and the closest to predicting a truly new molecule.",
        ]),
        ("fig", "scaffold", ["00_data_preparation/figures/scaffold_example.png"],
         "A molecule from the dataset (left) and its Bemis-Murcko scaffold (right)", 11),
        P("For splits B to E, scikit-learn's GroupKFold assigns whole groups to the five piles {cite:pedregosa}."),
        ("h2", "Split Conformal Prediction"),
        P("A prediction interval [ŷ - q, ŷ + q] should contain the true value with a target probability, here 90%. "
          "Its quality is described by two numbers that must always be reported together: the coverage, the fraction "
          "of test molecules whose true value falls inside their interval, and the width, 2q. In split conformal "
          "prediction {cite:lei,angelopoulos}, the model is fitted on one part of the data and its absolute errors "
          "on a separate calibration set of n molecules are sorted. The radius is"),
        ("eq", "q", r"q = e_{(k)}, \qquad k = \lceil (n+1)(1-\alpha_c) \rceil"),
        P("where e_{(k)} is the k-th smallest calibration error and 1 - α_{c} = 0.90. If the test molecules are exchangeable with the calibration molecules, the fixed "
          "interval ŷ ± q covers at least 90% of them on average. To widen intervals for unfamiliar molecules, we also "
          "use a scale"),
        ("eq", "scale", r"s(x) = \left(1 - T_{\mathrm{nn}}(x)\right) + \delta"),
        P("where T_{nn}(x) is the nearest similarity of x to the molecules used to fit the model and δ = 0.1 is an "
          "offset chosen by us to keep the width positive. The calibration errors are divided by s, their quantile "
          "q_{s} is found as in Equation ({eq:q}), and the adaptive interval is"),
        ("eq", "adaptive", r"\hat{y}(x) \pm q_s\, s(x)"),
    ]


def chapters():
    return chapter1() + chapter2() + chapter3() + chapter4() + chapter5() + chapter6() + appendices()
