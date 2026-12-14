# Report notes

Files in this folder:
- `TADF_BTech_Project_Report.docx`: the report in Word format, for editing.
- `TADF_BTech_Project_Report.pdf`: the report as a PDF, ready to print.
- `build_report.py`: rebuilds both. Run it from the TADF folder with `.venv\Scripts\python report\build_report.py`.
- `report_text.py`: the title page, declaration, certificate, abstract, acknowledgement, symbols and references.
- `report_chapters.py`: the text of Chapters 1 to 3.
- `report_results.py`: the text of Chapters 4 to 6 and the appendices.
- `common_versions.py`: the software versions shown in Table 4.6.
- `figures/`: the generated flowchart (Fig. 4.1) and the equation images. Every other figure is read from the notebook outputs.

The PDF was exported with Microsoft Word, because the LibreOffice install failed (winget exit code 12). `build_report.py` uses LibreOffice if it is installed and falls back to Word if not.

## Page count

- 76 pages in total.
- 15 preliminary pages, i to xv.
- Chapter 1 to the end of the appendices: 59 pages (1 to 59). This is 4 pages over the 40 to 55 target, because 14 notebook screenshots were added.
- References: pages 60 to 61.
- The List of Publications was removed at your request.

## Missing items

- **JupyterLab screenshot (Appendix 1)**: the screenshot you pasted in chat was not saved to disk. Save it as `report/figures/jupyterlab_main.png` and rebuild; it then appears automatically as a figure in Appendix 1, cited in the text.
- All **Date: ________** lines are blank on purpose.
- Every number in the report comes from a saved notebook output.

## Screenshots and Table 2.1

- `make_screenshots.py` renders 14 executed notebook cells in JupyterLab style, each with its heading, code and printed output, from the saved notebooks. They appear in Chapter 4 (notebook 00) and Chapter 5 (one per experiment, plus split H for Experiment 1).
- Table 2.1 is your novelty matrix, redrawn by `make_novelty_matrix.py`. Its "Partly" label ("reported for non-TADF dyes, scaffold split only") rests on Greenman et al. Their abstract confirms "rigorous splitting strategies" for dye absorption peaks but does not name a scaffold split; confirm in the paper (PMC8790778).

## Style revision

The whole text was checked against the Wren and Martin principles:
- synthesis of short sentences into compound or complex ones;
- transformation for clarity;
- deliberate voice;
- consistent tense: present for theory, past for methods and results;
- no ambiguous "it" or "this".

26 sentences were revised. The revisions are listed in `style_edits.py`.

## Code availability

The report gives the project repository, https://github.com/Ria1274/TADF-emission-strict-benchmark, in Section 4 and Appendix 1. Before submission, check that the repository holds the final notebooks and results.

## Page numbers

DTU guideline section 6 says page numbers bottom-centre, section 8.1 says top-right; I used top-right; confirm with supervisor.

To switch, set `PAGE_NUMBER_POSITION = "bottom-centre"` at the top of `build_report.py` and rebuild.

## References

All 19 references were checked against the publishers' records:
- Crossref for every journal paper (authors, title, journal, volume, issue, pages or article number, year, DOI)
- the arXiv API for Jablonka, Angelopoulos and Bates, and Srivastava and Kassetty
- the journal's own site (jmlr.org) for Pedregosa
- rdkit.org for RDKit

Corrections made:
- Greenman et al.: added vol. 13, no. 4, pp. 1152-1162.
- Ertl et al.: completed the title ("...and its application to the prediction of drug transport properties"), added no. 20 and the DOI.
- Deng et al.: listed all six authors and added the DOI.
- Added missing issue numbers, article numbers and DOIs to Uoyama, Wu, Lei, Hoerl, Breiman, Bajusz, Grimme and Huang 2024.

Citation contexts checked against the abstracts, with three passages corrected:
- **Uoyama**: the paper reports intrinsic fluorescence efficiency above 90% and external electroluminescence efficiency above 19%. The earlier "internal efficiencies close to 100%" was replaced.
- **Deng**: the summary now follows the abstract (representation-learning models performed modestly on most datasets; dataset size is essential).
- **Greenman**: the paper predicts the absorption peaks of dyes with message-passing networks and a TD-DFT auxiliary model, compared against a regression-tree baseline. The text no longer says "emission". In Table 2.1, ridge + Morgan is now marked N; forest + Morgan stays PD (a tree model on dye peaks).
- **Srivastava and Kassetty**: the wording now says that calibration molecules were drawn from the training scaffolds, and that the abstention score (not the interval width) tracked label variance.

Every reference is cited, and every citation has a reference, numbered in order of first citation.

## Things to check before submission

1. **Huang and Cole 2026**: the main paper was not read (paywall), but its Supporting Information (ci6c00425_si_001.pdf) was. The supplement confirms:
   - ridge regression on RDKit fingerprints
   - minPath 4, maxPath 10 and 65,536 bits (Section S3). RDKit counts path length in bonds, so the report now says "4 to 10 bonds".
   - the Sci. Data 2024 article number (80), now added to that reference

   Still unconfirmed, because these figures are in the main paper only: the 643 records, the single stratified random split and the errors below 0.13 eV. The same applies to the "P" marks in Table 2.1.
2. **Greenman et al. 2022**: the text now follows the abstract. The "PD" marks for forest + Morgan in Table 2.1 assume that their regression-tree baseline was trained on fingerprints; confirm in the paper (open access, PMC8790778).
3. **Deng et al. 2023**: the summary now follows the abstract.
4. **Wording of the declaration and certificate**: the DTU text is used exactly, with the singular/plural choices resolved for two students ("We", "students", "us", "Roll Nos."). The certificate says "Applied Physics" where the template has "[department]".
5. **Counts differ from the paper**: 651 rows against 643, 600 molecules against 593, 458 toluene rows against 452, and 442 toluene molecules against 437. Table 4.1 reports both openly.
6. **Molecule 325**: the worst prediction in Experiment 6 is recorded at 344 nm, which is unusually blue for a TADF emitter, even though the row is marked author-checked. It may be worth checking against its source paper (doi 10.1039/C9TC05917B).
7. **Two corrections to the RDKit descriptors** (Ipc replaced by log10, and PEOE_VSA set to missing for the germanium molecule) are stated in Section 4.3. Your supervisor may ask about them.
8. **Appendix numbering**: figures and tables in the appendices are numbered A1.1, A2.1, A3.1 and so on.
9. **The single quotation allowed**: the report contains no direct quotation from any paper.
10. **AI use**: the acknowledgement states that AI tools were used to assist in writing this report. No tool is named. The document metadata lists the two students as authors.
