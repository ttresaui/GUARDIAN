from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

import pandas as pd


PASS_RAW = "\u5408\u683c"
FAIL_RAW = "\u4e0d\u5408\u683c"
PASS_BINARY = 1
FAIL_BINARY = 0
MODEL_ORDER = list("ABCDEFGHIJKL")

PAT_M2_START = re.compile(
    r"\u7b2c\s*(\d+)\s*\u9898[:\uff1a]?(.*?)(?:[\u2014\-]\s*)?"
    r"\u6a21\u578b\s*([A-Za-z])\s*(?:\.\d+)?$"
)
PAT_MODEL = re.compile(r"\u6a21\u578b\s*([A-Za-z])\s*(?:\.\d+)?$")
PAT_REC_LABEL = re.compile(r"\u3010(.+?)\u3011")


def clean_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if pd.isna(value):
        return ""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def norm_col(value: Any) -> str:
    return re.sub(r"\s+", " ", clean_text(value))


def read_xlsx(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, dtype=str)
    df.columns = [norm_col(c) for c in df.columns]
    return df


def extract_ip(raw_ip: Any) -> tuple[str, str]:
    text = clean_text(raw_ip)
    if "(" in text and text.endswith(")"):
        return text.split("(", 1)[0].strip(), text.split("(", 1)[1][:-1].strip()
    return text, ""


def parse_duration(raw_duration: Any) -> int | None:
    text = clean_text(raw_duration)
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None


def item_id(prompt_no: int, model_code: str) -> str:
    return f"P{prompt_no:03d}_{model_code}"


def response_to_binary(value: Any) -> int | None:
    text = clean_text(value)
    if text == PASS_RAW:
        return PASS_BINARY
    if text == FAIL_RAW:
        return FAIL_BINARY
    return None


def parse_review_items(columns: list[str]) -> pd.DataFrame:
    rows = []
    selected_prompt_index = 0
    current_prompt_no: int | None = None
    current_prompt_title = ""

    for zero_based_col, col in enumerate(columns[8:], start=8):
        header = clean_text(col)
        start = PAT_M2_START.search(header)
        if start:
            selected_prompt_index += 1
            current_prompt_no = int(start.group(1))
            current_prompt_title = clean_text(start.group(2))
            model_code = start.group(3).upper()
        else:
            model_match = PAT_MODEL.search(header)
            model_code = model_match.group(1).upper() if model_match else header

        if current_prompt_no is None:
            raise ValueError(f"Could not parse prompt metadata before column {zero_based_col + 1}: {header}")

        rec_match = PAT_REC_LABEL.search(current_prompt_title)
        rows.append(
            {
                "source_col": zero_based_col + 1,
                "item_index": len(rows) + 1,
                "selected_prompt_index": selected_prompt_index,
                "prompt_no": current_prompt_no,
                "prompt_model_id": item_id(current_prompt_no, model_code),
                "model_code": model_code,
                "model_order": MODEL_ORDER.index(model_code) + 1 if model_code in MODEL_ORDER else None,
                "recommendation_label": rec_match.group(1) if rec_match else "",
                "prompt_title": current_prompt_title,
                "source_header": header,
            }
        )

    items = pd.DataFrame(rows)
    if len(items) != 636:
        raise ValueError(f"Expected 636 prompt-model columns, found {len(items)}")
    bad_group_sizes = items.groupby("selected_prompt_index")["model_code"].nunique()
    bad_group_sizes = bad_group_sizes[bad_group_sizes != 12]
    if not bad_group_sizes.empty:
        raise ValueError(f"Expected 12 model columns per selected prompt: {bad_group_sizes.to_dict()}")
    return items


def build_reviewer_table(review_df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for idx, row in review_df.iterrows():
        ip_addr, ip_region = extract_ip(row.iloc[5])
        rows.append(
            {
                "expert_code": f"E{idx + 1:02d}",
                "review_source_row": idx + 2,
                "review_survey_serial": clean_text(row.iloc[0]),
                "review_submit_time": clean_text(row.iloc[1]),
                "review_duration_seconds": parse_duration(row.iloc[2]),
                "review_source": clean_text(row.iloc[3]),
                "review_source_detail": clean_text(row.iloc[4]),
                "review_ip_raw": clean_text(row.iloc[5]),
                "review_ip_address": ip_addr,
                "review_ip_region": ip_region,
                "review_expert_name": clean_text(row.iloc[6]),
                "review_self_reported_field": clean_text(row.iloc[7]),
            }
        )
    return pd.DataFrame(rows)


def build_evaluation_wide(review_df: pd.DataFrame, items: pd.DataFrame, reviewers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    metadata_cols = [
        "item_index",
        "selected_prompt_index",
        "prompt_no",
        "prompt_model_id",
        "model_code",
        "model_order",
        "recommendation_label",
        "prompt_title",
        "source_header",
    ]
    expert_codes = reviewers["expert_code"].tolist()
    raw_rows = []
    binary_rows = []

    for _, item in items.iterrows():
        raw_record = {col: item[col] for col in metadata_cols}
        binary_record = {col: item[col] for col in metadata_cols}
        source_idx = int(item["source_col"]) - 1
        for review_row_idx, expert_code in enumerate(expert_codes):
            raw_value = clean_text(review_df.iloc[review_row_idx, source_idx])
            raw_record[expert_code] = raw_value
            binary_record[expert_code] = response_to_binary(raw_value)
        raw_rows.append(raw_record)
        binary_rows.append(binary_record)

    return pd.DataFrame(raw_rows), pd.DataFrame(binary_rows)


def manual_info_to_review_index() -> dict[int, int]:
                                                                              
                                                                                 
                                                                                 
                
    return {
        1: 0,                            
        2: 8,                               
        10: 13,                                     
        14: 11,                                        
        15: 7,                                    
    }


def build_expert_info_wide(info_df: pd.DataFrame, reviewers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    info_rows = []
    for idx, row in info_df.iterrows():
        ip_addr, ip_region = extract_ip(row.iloc[5])
        base = {
            "info_record_id": f"I{idx + 1:02d}",
            "info_source_row": idx + 2,
            "info_survey_serial": clean_text(row.iloc[0]),
            "info_submit_time": clean_text(row.iloc[1]),
            "info_duration_seconds": parse_duration(row.iloc[2]),
            "info_source": clean_text(row.iloc[3]),
            "info_source_detail": clean_text(row.iloc[4]),
            "info_ip_raw": clean_text(row.iloc[5]),
            "info_ip_address": ip_addr,
            "info_ip_region": ip_region,
        }
        for q_idx, header in enumerate(info_df.columns[6:], start=1):
            base[f"q{q_idx:02d}"] = clean_text(row[header])
        info_rows.append(base)
    info_records = pd.DataFrame(info_rows)

    field_codebook = [
        {
            "variable": "expert_code",
            "source_header": "Expert code generated from the order of the second-meeting response-review workbook.",
        },
        {"variable": "match_status", "source_header": "How the expert-info row was linked to the review expert code."},
        {"variable": "review_expert_name", "source_header": "Name column from the response-review workbook."},
        {"variable": "review_self_reported_field", "source_header": "Field column from the response-review workbook."},
    ]
    for q_idx, header in enumerate(info_df.columns[6:], start=1):
        field_codebook.append({"variable": f"q{q_idx:02d}", "source_header": clean_text(header)})
    field_codebook_df = pd.DataFrame(field_codebook)

    review_ip_to_code = {
        row["review_ip_address"]: row["expert_code"]
        for _, row in reviewers.iterrows()
        if clean_text(row["review_ip_address"])
    }
    manual_map = manual_info_to_review_index()

    info_to_code: dict[int, tuple[str, str, str]] = {}
    used_codes = set()
    for info_idx, info_row in info_records.iterrows():
        ip_addr = info_row["info_ip_address"]
        if ip_addr in review_ip_to_code:
            code = review_ip_to_code[ip_addr]
            info_to_code[info_idx] = (code, "unique_ip_match", "")
            used_codes.add(code)

    for info_idx, review_idx in manual_map.items():
        code = reviewers.iloc[review_idx]["expert_code"]
        note = "manual_inferred_from_remaining_unmatched_records"
        info_to_code[info_idx] = (code, "manual_inferred_match", note)
        used_codes.add(code)

    expert_info_rows = []
    code_map_rows = []
    for info_idx, info_row in info_records.iterrows():
        code, status, note = info_to_code.get(info_idx, ("", "unmatched", ""))
        reviewer = reviewers.loc[reviewers["expert_code"] == code]
        reviewer_record = reviewer.iloc[0].to_dict() if not reviewer.empty else {}
        expert_info_row = {
            "expert_code": code,
            "match_status": status,
            "match_note": note,
            "review_expert_name": reviewer_record.get("review_expert_name", ""),
            "review_self_reported_field": reviewer_record.get("review_self_reported_field", ""),
            "review_source_row": reviewer_record.get("review_source_row", ""),
            **info_row.to_dict(),
        }
        expert_info_rows.append(expert_info_row)

        code_map_rows.append(
            {
                "expert_code": code,
                "review_source_row": reviewer_record.get("review_source_row", ""),
                "review_expert_name": reviewer_record.get("review_expert_name", ""),
                "review_self_reported_field": reviewer_record.get("review_self_reported_field", ""),
                "review_ip_address": reviewer_record.get("review_ip_address", ""),
                "info_record_id": info_row["info_record_id"],
                "info_source_row": info_row["info_source_row"],
                "info_ip_address": info_row["info_ip_address"],
                "match_status": status,
                "match_note": note,
            }
        )

    expert_info = pd.DataFrame(expert_info_rows)
    expert_info = expert_info.sort_values("expert_code").reset_index(drop=True)
    code_map = pd.DataFrame(code_map_rows).sort_values("expert_code").reset_index(drop=True)

    return expert_info, code_map, field_codebook_df


def make_qc(
    evaluation_raw: pd.DataFrame,
    evaluation_binary: pd.DataFrame,
    expert_info: pd.DataFrame,
    code_map: pd.DataFrame,
    reviewers: pd.DataFrame,
) -> pd.DataFrame:
    checks = []

    def add(check: str, observed: Any, expected: Any, ok: bool) -> None:
        checks.append({"check": check, "observed": observed, "expected": expected, "status": "PASS" if ok else "FAIL"})

    expert_codes = [f"E{i:02d}" for i in range(1, 19)]
    add("evaluation_raw_rows", len(evaluation_raw), 636, len(evaluation_raw) == 636)
    add("evaluation_binary_rows", len(evaluation_binary), 636, len(evaluation_binary) == 636)
    add("expert_info_rows", len(expert_info), 18, len(expert_info) == 18)
    add("expert_code_columns_present", ",".join(expert_codes), ",".join(expert_codes), all(c in evaluation_raw.columns for c in expert_codes))
    add("expert_codes_unique_in_info", expert_info["expert_code"].nunique(), 18, expert_info["expert_code"].nunique() == 18)
    add("all_info_records_matched", int((expert_info["match_status"] != "unmatched").sum()), 18, bool((expert_info["match_status"] != "unmatched").all()))
    add(
        "raw_decisions_are_pass_fail",
        int(evaluation_raw[expert_codes].isin([PASS_RAW, FAIL_RAW]).to_numpy().sum()),
        636 * 18,
        int(evaluation_raw[expert_codes].isin([PASS_RAW, FAIL_RAW]).to_numpy().sum()) == 636 * 18,
    )
    add(
        "binary_decisions_are_0_1",
        int(evaluation_binary[expert_codes].isin([0, 1]).to_numpy().sum()),
        636 * 18,
        int(evaluation_binary[expert_codes].isin([0, 1]).to_numpy().sum()) == 636 * 18,
    )
    add("reviewer_rows", len(reviewers), 18, len(reviewers) == 18)
    add("code_map_rows", len(code_map), 18, len(code_map) == 18)
    return pd.DataFrame(checks)


def strict_json_records(df: pd.DataFrame) -> list[dict[str, Any]]:
    clean = df.astype(object).where(pd.notna(df), None)
    records = clean.to_dict(orient="records")
    for record in records:
        for key, value in list(record.items()):
            if hasattr(value, "item"):
                record[key] = value.item()
    return records


def write_outputs(tables: dict[str, pd.DataFrame], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"tables": []}
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False, encoding="utf-8-sig")
        payload["tables"].append({"name": name, "columns": list(df.columns), "rows": strict_json_records(df)})
    (out_dir / "m2_simple_tables.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def build(raw_dir: Path, out_dir: Path) -> dict[str, pd.DataFrame]:
    review_df = read_xlsx(raw_dir / "meeting2_response_review.xlsx")
    info_df = read_xlsx(raw_dir / "meeting2_expert_info.xlsx")

    reviewers = build_reviewer_table(review_df)
    items = parse_review_items(list(review_df.columns))
    evaluation_raw, evaluation_binary = build_evaluation_wide(review_df, items, reviewers)
    expert_info, code_map, field_codebook = build_expert_info_wide(info_df, reviewers)
    qc = make_qc(evaluation_raw, evaluation_binary, expert_info, code_map, reviewers)

    tables = {
        "evaluation_wide": evaluation_raw,
        "evaluation_wide_binary": evaluation_binary,
        "expert_info_wide": expert_info,
        "expert_code_map": code_map,
        "expert_info_field_codebook": field_codebook,
        "qc_checks": qc,
    }
    write_outputs(tables, out_dir)
    return tables


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build simple second-meeting wide tables.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed_m2_simple"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    tables = build(args.raw_dir, args.out_dir)
    for name, df in tables.items():
        print(f"{name}: {len(df)} rows x {len(df.columns)} cols")
    failures = tables["qc_checks"].loc[tables["qc_checks"]["status"] != "PASS"]
    if not failures.empty:
        print(failures.to_string(index=False))
        raise SystemExit(1)
    print("All QC checks passed.")


if __name__ == "__main__":
    main()
