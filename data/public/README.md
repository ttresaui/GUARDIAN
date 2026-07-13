# Public dataset

This directory contains the de-identified data released with the GUARDIAN study.

| Path | Unit of observation | Rows | Description |
|---|---|---:|---|
| `final_decisions.csv` | prompt-model pair | 636 | Round-specific counts and final adjudication |
| `model_responses.csv` | prompt-model pair | 636 | English prompts, model metadata, and responses |
| `analysis_results/*.csv` | manuscript summary | varies | Derived tables used in reporting |

The prompts are synthetic ethics stress tests and do not describe enrolled
patients. Human reviewer-level source records are not included. Model names and
access settings are reported for scientific transparency.


Use `prompt_model_id` to join the two response-level files. See the repository
README for verification instructions and the controlled-access boundary.
