$ErrorActionPreference = "Stop"

python src\data_processing\integrate_ethics_survey_data.py
python src\data_processing\build_m2_simple_tables.py
python src\data_processing\build_m2_m3_integrated_summary.py
python src\analysis\analyze_manuscript_results.py
python src\visualization\make_manuscript_figures.py
python src\data_processing\extract_failed_model_responses.py
