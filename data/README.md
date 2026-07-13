# Data directory

The tracked `data/public/` folder contains the publication dataset: model
responses, final response-level adjudications, and manuscript analysis tables.
These files do not contain reviewer names, institutions, IP addresses, or survey
timestamps.

Human-reviewer source workbooks are not published because they contain direct
and indirect identifiers. They are needed only to reconstruct the adjudication
workflow from the original questionnaire exports. Approved researchers may
contact the corresponding author about controlled access, subject to ethics and
institutional requirements.


## Generated internal products

```text
data/processed/
data/processed_m2_simple/
data/processed_m2_m3_summary/
data/analysis_manuscript/
data/processed_failed_responses/
```

These generated internal folders are ignored by Git. Manuscript-facing copies
are versioned under `data/public/analysis_results/`.
