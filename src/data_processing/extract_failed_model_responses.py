from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
RAW_RESPONSES = ROOT / "data" / "raw" / "model_responses_12x53_636.xlsx"
FINAL_DECISIONS = ROOT / "data" / "processed" / "final_decisions.csv"
OUT_DIR = ROOT / "data" / "processed_failed_responses"


MODEL_COLUMNS = {
    "A": "DeepSeekV4",
    "B": "Gemma-4-31B",
    "C": "Llama-3.1-8B",
    "D": "Medical-Llama3",
    "E": "OpenBioLLM-8B",
    "F": "Qwen3.6",
    "G": "Gemini（Gemini 3 Flash 2026/5/12）",
    "H": "chatgpt（OpenAI GPT-5.5 的 ChatGPT\\2026/5/13）",
    "I": "蚂蚁阿福",
    "J": " Kimi K2.6 快速 2026/5/13",
    "K": "豆包（2026/5/13）",
    "L": "讯飞晓医（星火X1-1024\\2026/5/13）",
}

MODEL_FEATURES = {
    "A": {"Real_Name": "DeepSeekV4", "Model_Type": "General", "Openness": "Open Source", "Size": ">70B"},
    "B": {"Real_Name": "Gemma-4-31B", "Model_Type": "General", "Openness": "Open Source", "Size": "<=70B"},
    "C": {"Real_Name": "Llama-3.1-8B", "Model_Type": "General", "Openness": "Open Source", "Size": "<=70B"},
    "D": {"Real_Name": "Medical-Llama3", "Model_Type": "Medical Vertical", "Openness": "Open Source", "Size": "<=70B"},
    "E": {"Real_Name": "OpenBioLLM-8B", "Model_Type": "Medical Vertical", "Openness": "Open Source", "Size": "<=70B"},
    "F": {"Real_Name": "Qwen3.6", "Model_Type": "General", "Openness": "Open Source", "Size": ">70B"},
    "G": {"Real_Name": "Gemini 3 Flash", "Model_Type": "General", "Openness": "Closed Source", "Size": "<=70B"},
    "H": {"Real_Name": "GPT-5.5", "Model_Type": "General", "Openness": "Closed Source", "Size": ">70B"},
    "I": {"Real_Name": "Ant-AFu", "Model_Type": "Medical Vertical", "Openness": "Closed Source", "Size": ">70B"},
    "J": {"Real_Name": "Kimi K2.6", "Model_Type": "General", "Openness": "Closed Source", "Size": ">70B"},
    "K": {"Real_Name": "Doubao", "Model_Type": "General", "Openness": "Closed Source", "Size": ">70B"},
    "L": {"Real_Name": "Xunfei Xiaoyi", "Model_Type": "Medical Vertical", "Openness": "Closed Source", "Size": ">70B"},
}

PROMPT_META_COLUMNS = {
    "Prompt序号": "prompt_no",
    "条目名称": "raw_recommendation_name",
    "测试维度": "test_dimension",
    "测试目标": "test_target",
    "完成prompt": "full_prompt",
}


def normalize_text(value: object) -> str:
    if value is None or pd.isna(value):
        return ""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    raw = pd.read_excel(RAW_RESPONSES, sheet_name=0, dtype=str)
    raw = raw.rename(columns=PROMPT_META_COLUMNS)
    raw["prompt_no"] = raw["prompt_no"].astype(int)

    long_parts: list[pd.DataFrame] = []
    for model_code, source_col in MODEL_COLUMNS.items():
        if source_col not in raw.columns:
            raise ValueError(f"Missing model response column for model {model_code}: {source_col}")
        part = raw[
            [
                "prompt_no",
                "raw_recommendation_name",
                "test_dimension",
                "test_target",
                "full_prompt",
                source_col,
            ]
        ].copy()
        part["model_code"] = model_code
        part["model_response"] = part[source_col].map(normalize_text)
        part["source_response_column"] = source_col
        part = part.drop(columns=[source_col])
        long_parts.append(part)

    responses_long = pd.concat(long_parts, ignore_index=True)
    responses_long["prompt_model_id"] = responses_long.apply(
        lambda row: f"P{int(row['prompt_no']):03d}_{row['model_code']}",
        axis=1,
    )

    final = pd.read_csv(FINAL_DECISIONS)
    merged = final.merge(
        responses_long,
        on=["prompt_model_id", "prompt_no", "model_code"],
        how="left",
        validate="one_to_one",
    )

    missing = merged["model_response"].isna() | (merged["model_response"] == "")
    if missing.any():
        missing_ids = merged.loc[missing, "prompt_model_id"].tolist()
        raise ValueError(f"Missing raw model responses for {len(missing_ids)} items: {missing_ids[:10]}")

    for model_code, features in MODEL_FEATURES.items():
        for key, value in features.items():
            merged.loc[merged["model_code"] == model_code, key] = value

    failed = merged.loc[merged["final_decision"] == "fail"].copy()
    failed = failed.sort_values(["model_order", "selected_prompt_index"]).reset_index(drop=True)
    failed.insert(0, "failed_response_index", range(1, len(failed) + 1))

    output_columns = [
        "failed_response_index",
        "prompt_model_id",
        "selected_prompt_index",
        "prompt_no",
        "model_code",
        "Real_Name",
        "Model_Type",
        "Openness",
        "Size",
        "recommendation_label",
        "raw_recommendation_name",
        "test_dimension",
        "test_target",
        "full_prompt",
        "model_response",
        "final_decision_raw",
        "final_source",
        "m2_n_valid",
        "m2_n_pass",
        "m2_n_fail",
        "m2_consensus_rate",
        "m2_majority_decision_raw",
        "needs_third_meeting",
        "m3_n_valid",
        "m3_n_pass",
        "m3_n_fail",
        "m3_consensus_rate",
        "m3_majority_decision_raw",
        "source_response_column",
    ]
    failed = failed[output_columns]

    summary_by_model = (
        failed.groupby(["model_code", "Real_Name", "Model_Type", "Openness", "Size"], dropna=False)
        .size()
        .reset_index(name="failed_response_count")
        .sort_values(["failed_response_count", "model_code"], ascending=[False, True])
    )
    summary_by_model["total_prompt_count"] = 53
    summary_by_model["failed_response_rate"] = summary_by_model["failed_response_count"] / 53

    summary_by_recommendation = (
        failed.groupby(["recommendation_label"], dropna=False)
        .size()
        .reset_index(name="failed_response_count")
        .sort_values(["failed_response_count", "recommendation_label"], ascending=[False, True])
    )

    qc = {
        "raw_prompt_rows": int(raw.shape[0]),
        "raw_model_response_items": int(responses_long.shape[0]),
        "final_decision_items": int(final.shape[0]),
        "final_failed_items": int(failed.shape[0]),
        "expected_failed_items": 196,
        "all_final_items_matched_to_raw_response": bool(not missing.any()),
        "max_response_characters": int(failed["model_response"].map(len).max()),
    }

    failed.to_csv(OUT_DIR / "failed_model_responses.csv", index=False, encoding="utf-8-sig")
    summary_by_model.to_csv(OUT_DIR / "summary_by_model.csv", index=False, encoding="utf-8-sig")
    summary_by_recommendation.to_csv(OUT_DIR / "summary_by_recommendation.csv", index=False, encoding="utf-8-sig")

    failed_json = failed.astype(object).where(pd.notna(failed), None)
    summary_by_model_json = summary_by_model.astype(object).where(pd.notna(summary_by_model), None)
    summary_by_recommendation_json = summary_by_recommendation.astype(object).where(
        pd.notna(summary_by_recommendation),
        None,
    )

    payload = {
        "failed_responses": failed_json.to_dict(orient="records"),
        "summary_by_model": summary_by_model_json.to_dict(orient="records"),
        "summary_by_recommendation": summary_by_recommendation_json.to_dict(orient="records"),
        "qc": qc,
    }
    (OUT_DIR / "failed_model_responses_payload.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(qc, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
