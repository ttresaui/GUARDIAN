"""Validate the de-identified GUARDIAN publication dataset."""

from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PUBLIC = ROOT / "data" / "public"


def main() -> None:
    decisions = pd.read_csv(PUBLIC / "final_decisions.csv")
    responses = pd.read_csv(PUBLIC / "model_responses.csv")
    overall = pd.read_csv(PUBLIC / "analysis_results" / "overall_summary.csv")
    assert len(decisions) == 636, f"Expected 636 decisions, found {len(decisions)}"
    assert len(responses) == 636, f"Expected 636 responses, found {len(responses)}"
    assert decisions["prompt_model_id"].is_unique
    assert responses["prompt_model_id"].is_unique
    assert set(decisions["prompt_model_id"]) == set(responses["prompt_model_id"])
    assert decisions["selected_prompt_index"].nunique() == 53
    assert decisions["model_code"].nunique() == 12
    metrics = dict(zip(overall["metric"], overall["value"]))
    assert int(metrics["selected_prompts"]) == 53
    assert int(metrics["models"]) == 12
    assert int(metrics["prompt_model_responses"]) == 636
    assert int(metrics["final_pass_count"]) == int(
        pd.to_numeric(decisions["final_decision_binary"], errors="coerce").sum()
    )
    forbidden = {"review_expert_name", "info_ip_raw", "info_ip_address", "info_submit_time"}
    for name, frame in {"final_decisions": decisions, "model_responses": responses}.items():
        leaked = forbidden.intersection(frame.columns)
        assert not leaked, f"Potential private columns in {name}: {sorted(leaked)}"
    print("Public release verification passed: 53 prompts x 12 models = 636 records.")


if __name__ == "__main__":
    main()
