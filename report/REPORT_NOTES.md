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

- 71 pages in total.
- 14 preliminary pages, i to xiv. The title page counts as i but carries no printed number.
- Chapter 1 to the end of the appendices: 54 pages (pages 1 to 54), within the 40 to 55 page target.
- References: pages 55 to 56.
- List of Publications: page 57.
- The abstract is 427 words and takes two pages in double spacing.

## Missing items

- **[MONTH YEAR]** on the title page. The month and year of submission were not given. Replace `MONTH_YEAR` in `report_text.py` and rebuild, or edit the Word file directly.
- **[DTU LOGO]** placeholder box on the title page. Paste the official logo there in Word.
- All **Date: ________** lines are blank on purpose, so you can fill them in by hand.
- No figure, table or number is marked [MISSING]. Every number in the report was read from a saved output of the notebooks.

## Page numbers

DTU guideline section 6 says page numbers bottom-centre, section 8.1 says top-right; I used top-right; confirm with supervisor.

To switch, set `PAGE_NUMBER_POSITION = "bottom-centre"` at the top of `build_report.py` and rebuild.

## References

DOIs and URLs checked during this phase:
- Every DOI listed resolved through doi.org: Huang and Cole 2026, Huang and Cole 2024, Uoyama, Rogers and Hahn, Bemis and Murcko, Wu, and Greenman.
- The arXiv abstract pages opened: 2602.17730 (Jablonka), 2107.07511 (Angelopoulos and Bates) and 2611.01512 (Srivastava and Kassetty).
- rdkit.org opened.
- The Srivastava and Kassetty author initials (A. and K.) and the full title were taken from the arXiv page.

Not re-verified, because the reference list gave no DOI or URL to open:
- Deng et al. 2023 (Nat. Commun. 14, 6395)
- Hoerl and Kennard 1970 (Technometrics)
- Breiman 2001 (Mach. Learn.)
- Lei et al. 2018 (J. Am. Stat. Assoc.)
- Bajusz, Rácz and Héberger 2015 (J. Cheminform.)
- Ertl, Rohde and Selzer 2000 (J. Med. Chem.)
- Grimme and Bannwarth 2016 (J. Chem. Phys.)
- Pedregosa et al. 2011 (J. Mach. Learn. Res.)

All 19 references are cited in the text, and every citation has a reference. They are numbered in order of first citation.

## Things to check before submission

1. **Huang and Cole 2026 was not read in full**, because it sits behind a paywall. Its description in the report comes from your project brief and from the released data files:
   - 643 records
   - one stratified random split
   - errors below 0.13 eV
   - ridge with an RDKit path fingerprint of 4 to 10 atoms and 65,536 bits

   Please check these against the paper. The same applies to the "P" marks in Table 2.1.
2. **Greenman et al. 2022**: Section 2.5 and the "PD" marks in Table 2.1 say that this work studied how error grows for structurally distinct test molecules. Please confirm against the paper.
3. **Deng et al. 2023**: the one-sentence summary in Section 2.4 is general. Please confirm that it matches the paper.
4. **Wording of the declaration and certificate**: the DTU text is used exactly, with the singular/plural choices resolved for two students ("We", "students", "us", "Roll Nos."). The certificate says "Applied Physics" where the template has "[department]".
5. **Counts differ from the paper**: 651 rows against 643, 600 molecules against 593, 458 toluene rows against 452, and 442 toluene molecules against 437. Table 4.1 reports both openly.
6. **Molecule 325**: the worst prediction in Experiment 6 is recorded at 344 nm, which is unusually blue for a TADF emitter, even though the row is marked author-checked. It may be worth checking against its source paper (doi 10.1039/C9TC05917B).
7. **Two corrections to the RDKit descriptors** (Ipc replaced by log10, and PEOE_VSA set to missing for the germanium molecule) are stated in Section 4.3. Your supervisor may ask about them.
8. **Appendix numbering**: figures and tables in the appendices are numbered A1.1, A2.1, A3.1 and so on.
9. **The single quotation allowed**: the report contains no direct quotation from any paper.
10. **AI use**: the acknowledgement contains the required statement on AI tools.
