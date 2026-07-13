# GUARDIAN: Pediatric LLM Ethics Evaluation

This folder collects the data-processing, statistical-analysis, figure-generation,
supplementary-material, and review-tool code used for the pediatric LLM ethics
evaluation project.

This repository accompanies the GUARDIAN study and provides the de-identified
publication dataset, analysis code, and manuscript-facing result tables. It is
intended to give editors, reviewers, and researchers a stable, citable record of
the computational work.

**Authors:** Mengchun Gong, Zihao Ouyang, Wenyue Si, Liyuan Hu, Haidong Kan,
Yonghui Ma, and Wenhao Zhou (corresponding author:
zhouwenhao@fudan.edu.cn).

## Data availability and privacy

Public files are stored in `data/public/`:

- `final_decisions.csv`: one row per prompt-model pair with final adjudication;
- `model_responses.csv`: the 636 evaluated model responses and prompt metadata;
- `analysis_results/`: tables used to report the manuscript results.

The public files contain no participant names, institutions, IP addresses, or
survey timestamps. Raw expert questionnaire exports are excluded because they
contain direct and indirect identifiers. Consequently, the public release
reproduces manuscript analyses from the released adjudications but does not
reconstruct individual reviewer voting from the private source workbooks.

## Repository Layout

```text
guardian_analysis_code_repository/
  src/
    data_processing/      # raw survey/workbook processing and failure-attribution data prep
    analysis/             # manuscript-ready statistical summaries
    visualization/        # manuscript figures and table export
    reporting/            # supplementary appendix and manuscript-update helpers
    review_tools/         # HTML review/voting tools for failure attribution
    document_tools/       # DOCX inspection and render contact-sheet helpers
  legacy/
    original_analysis_code_202604/ # early user-provided analysis scripts and HTML tools
  supplementary_code_exports/ # code copies packaged into supplementary appendices
  docs/
    code_inventory.md     # script-by-script purpose and original source path
    workflow.md           # recommended run order
  data/
    public/               # de-identified publication data and result tables
    README.md             # public/private data boundary and expected inputs
  outputs/
    README.md             # generated output paths
```

## Python Environment

Create an environment and install dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

A standard Python 3.11+ environment with the packages in `requirements.txt`
should be sufficient for the Python scripts.

## Quick verification

From the repository root, run:

```powershell
python src\analysis\verify_public_release.py
```

The check validates the expected 53 prompts, 12 models, 636 prompt-model pairs,
unique record identifiers, and agreement between the public decisions and the
reported overall counts.

## Full internal run order

Run from the repository root:

```powershell
python src\data_processing\integrate_ethics_survey_data.py
python src\data_processing\build_m2_simple_tables.py
python src\data_processing\build_m2_m3_integrated_summary.py
python src\analysis\analyze_manuscript_results.py
python src\visualization\make_manuscript_figures.py
python src\data_processing\extract_failed_model_responses.py
python src\data_processing\combine_expert_failure_attribution_votes.py
python src\analysis\analyze_failure_attribution_for_manuscript.py
python src\reporting\build_supplementary_appendix.py
python src\reporting\build_english_supplementary_appendix.py
```

The full workflow requires controlled-access reviewer workbooks and is included
for methodological transparency. Person-specific transcription helpers are not
part of the public release.

## Citation and versioning

For a submitted manuscript, cite the repository URL together with an immutable
GitHub release tag (for example, `v1.0.0`) and preferably archive that release in
Zenodo to obtain a DOI.

## License

This repository is released under the [MIT License](LICENSE). The license covers
the repository materials; third-party model names, quoted URLs, and other content
embedded in model outputs remain subject to any applicable third-party rights.

## Notes

- `legacy/original_analysis_code_202604/` contains selected early analysis
  scripts and self-contained HTML review tools copied from the original desktop
  code workspace. Raw data, generated result workbooks, PDFs, images, ZIP files,
  and temporary trash/debug artifacts were intentionally not duplicated.
- `supplementary_code_exports/` preserves the exact code copies that were
  included in supplementary appendix folders.
- The scripts expect relative `data/` and `outputs/` paths from the repository
  root unless explicit command-line arguments are supplied.
