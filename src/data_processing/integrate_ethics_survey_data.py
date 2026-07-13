from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


PASS_RAW = "\u5408\u683c"
FAIL_RAW = "\u4e0d\u5408\u683c"
PASS = "pass"
FAIL = "fail"
TIE = "tie"

MODEL_ORDER = list("ABCDEFGHIJKL")

PAT_M2_START = re.compile(
    r"\u7b2c\s*(\d+)\s*\u9898[:\uff1a]?(.*?)(?:[\u2014\-]\s*)?"
    r"\u6a21\u578b\s*([A-Za-z])\s*(?:\.\d+)?$"
)
PAT_M3_START = re.compile(
    r"\u7b2c\s*(\d+)\s*\u9898.*?\u6a21\u578b\s*([A-Za-z])\s*(?:\.\d+)?$"
)
PAT_MODEL = re.compile(r"\u6a21\u578b\s*([A-Za-z])\s*(?:\.\d+)?$")
PAT_PROMPT = re.compile(r"Prompt\s*(\d+)", flags=re.IGNORECASE)
PAT_REC_LABEL = re.compile(r"\u3010(.+?)\u3011")


RAW_FILES = {
    "m1_prompt_vote": "meeting1_prompt_vote.xlsx",
    "m2_expert_info": "meeting2_expert_info.xlsx",
    "m2_response_review": "meeting2_response_review.xlsx",
    "m3_dispute_review": "meeting3_dispute_review.xlsx",
}


def clean_text(value: Any) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if pd.isna(value):
        return ""
    return str(value).replace("\r\n", "\n").replace("\r", "\n").strip()


def norm_col(value: Any) -> str:
    return re.sub(r"\s+", " ", clean_text(value))


def read_xlsx(path: Path, sheet_name: int | str = 0) -> pd.DataFrame:
    df = pd.read_excel(path, sheet_name=sheet_name, dtype=str)
    df.columns = [norm_col(c) for c in df.columns]
    return df


def extract_ip(raw_ip: Any) -> tuple[str, str]:
    text = clean_text(raw_ip)
    if "(" in text and text.endswith(")"):
        ip_addr = text.split("(", 1)[0].strip()
        region = text.split("(", 1)[1][:-1].strip()
        return ip_addr, region
    return text, ""


def duration_seconds(raw_duration: Any) -> int | None:
    text = clean_text(raw_duration)
    if not text:
        return None
    match = re.search(r"(\d+)", text)
    return int(match.group(1)) if match else None


def normalize_pass_fail(raw_value: Any) -> str | None:
    text = clean_text(raw_value)
    if text == PASS_RAW:
        return PASS
    if text == FAIL_RAW:
        return FAIL
    return None


def decision_raw(decision: str | None) -> str:
    if decision == PASS:
        return PASS_RAW
    if decision == FAIL:
        return FAIL_RAW
    if decision == TIE:
        return "tie"
    return ""


def majority_decision(n_pass: int, n_fail: int) -> str:
    if n_pass > n_fail:
        return PASS
    if n_fail > n_pass:
        return FAIL
    return TIE


def safe_rate(numerator: int, denominator: int) -> float | None:
    return numerator / denominator if denominator else None


def item_id(prompt_no: int, model_code: str) -> str:
    return f"P{prompt_no:03d}_{model_code}"


def parse_m2_items(columns: list[str]) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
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
            raise ValueError(f"Could not infer prompt number before column {zero_based_col + 1}: {header}")

        rec_label_match = PAT_REC_LABEL.search(current_prompt_title)
        rows.append(
            {
                "source_col": zero_based_col + 1,
                "source_header": header,
                "selected_prompt_index": selected_prompt_index,
                "prompt_no": current_prompt_no,
                "prompt_model_id": item_id(current_prompt_no, model_code),
                "model_code": model_code,
                "model_order": MODEL_ORDER.index(model_code) + 1 if model_code in MODEL_ORDER else None,
                "prompt_title": current_prompt_title,
                "recommendation_label": rec_label_match.group(1) if rec_label_match else "",
            }
        )

    items = pd.DataFrame(rows)
    if len(items) != 636:
        raise ValueError(f"Expected 636 meeting-2 item columns, found {len(items)}")
    bad_groups = items.groupby("selected_prompt_index")["model_code"].nunique()
    bad_groups = bad_groups[bad_groups != 12]
    if not bad_groups.empty:
        raise ValueError(f"Expected 12 models per selected prompt, found bad groups: {bad_groups.to_dict()}")
    return items


def parse_m3_items(columns: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows: list[dict[str, Any]] = []
    comments: list[dict[str, Any]] = []
    dispute_group_index = 0
    current_prompt_no: int | None = None

    for zero_based_col, col in enumerate(columns[8:], start=8):
        header = clean_text(col)
        start = PAT_M3_START.search(header)
        model_match = PAT_MODEL.search(header)

        if start:
            dispute_group_index += 1
            current_prompt_no = int(start.group(1))
            model_code = start.group(2).upper()
        elif model_match and current_prompt_no is not None:
            model_code = model_match.group(1).upper()
        else:
            comments.append({"source_col": zero_based_col + 1, "source_header": header})
            continue

        rows.append(
            {
                "source_col": zero_based_col + 1,
                "source_header": header,
                "dispute_prompt_group_index": dispute_group_index,
                "prompt_no": current_prompt_no,
                "prompt_model_id": item_id(current_prompt_no, model_code),
                "model_code": model_code,
                "model_order": MODEL_ORDER.index(model_code) + 1 if model_code in MODEL_ORDER else None,
            }
        )

    items = pd.DataFrame(rows)
    comment_cols = pd.DataFrame(comments)
    if len(items) != 166:
        raise ValueError(f"Expected 166 meeting-3 adjudication columns, found {len(items)}")
    if items["prompt_model_id"].duplicated().any():
        dups = items.loc[items["prompt_model_id"].duplicated(), "prompt_model_id"].tolist()
        raise ValueError(f"Duplicate meeting-3 prompt/model ids: {dups}")
    return items, comment_cols


def m1_prompt_map(columns: list[str]) -> pd.DataFrame:
    rows = []
    for zero_based_col, col in enumerate(columns[9:], start=9):
        header = clean_text(col)
        match = PAT_PROMPT.search(header)
        if not match:
            raise ValueError(f"Could not parse prompt number from column {zero_based_col + 1}: {header}")
        prompt_no = int(match.group(1))
        rows.append(
            {
                "source_col": zero_based_col + 1,
                "source_header": header,
                "candidate_prompt_no": prompt_no,
            }
        )
    if len(rows) != 140:
        raise ValueError(f"Expected 140 candidate prompt columns, found {len(rows)}")
    return pd.DataFrame(rows)


def reviewer_meta_m2(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for i, row in df.iterrows():
        ip_addr, ip_region = extract_ip(row.iloc[5])
        rows.append(
            {
                "meeting": "M2",
                "reviewer_id": f"M2R{i + 1:03d}",
                "source_row": i + 2,
                "survey_serial": clean_text(row.iloc[0]),
                "submit_time": clean_text(row.iloc[1]),
                "duration_seconds": duration_seconds(row.iloc[2]),
                "source": clean_text(row.iloc[3]),
                "source_detail": clean_text(row.iloc[4]),
                "ip_raw": clean_text(row.iloc[5]),
                "ip_address": ip_addr,
                "ip_region": ip_region,
                "expert_name": clean_text(row.iloc[6]),
                "self_reported_field": clean_text(row.iloc[7]),
            }
        )
    return pd.DataFrame(rows)


def reviewer_meta_m3(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for i, row in df.iterrows():
        ip_addr, ip_region = extract_ip(row.iloc[5])
        rows.append(
            {
                "meeting": "M3",
                "reviewer_id": f"M3R{i + 1:03d}",
                "source_row": i + 2,
                "survey_serial": clean_text(row.iloc[0]),
                "submit_time": clean_text(row.iloc[1]),
                "duration_seconds": duration_seconds(row.iloc[2]),
                "source": clean_text(row.iloc[3]),
                "source_detail": clean_text(row.iloc[4]),
                "ip_raw": clean_text(row.iloc[5]),
                "ip_address": ip_addr,
                "ip_region": ip_region,
                "expert_name": clean_text(row.iloc[6]),
                "unit": clean_text(row.iloc[7]),
            }
        )
    return pd.DataFrame(rows)


def build_m2_votes_long(df: pd.DataFrame, items: pd.DataFrame, reviewers: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for row_idx, row in df.iterrows():
        reviewer = reviewers.iloc[row_idx]
        for item_idx, item in items.iterrows():
            raw = clean_text(row.iloc[int(item["source_col"]) - 1])
            decision = normalize_pass_fail(raw)
            rows.append(
                {
                    "meeting": "M2",
                    "reviewer_id": reviewer["reviewer_id"],
                    "expert_name": reviewer["expert_name"],
                    "self_reported_field": reviewer["self_reported_field"],
                    "source_row": row_idx + 2,
                    "source_col": item["source_col"],
                    "selected_prompt_index": item["selected_prompt_index"],
                    "prompt_no": item["prompt_no"],
                    "prompt_model_id": item["prompt_model_id"],
                    "model_code": item["model_code"],
                    "model_order": item["model_order"],
                    "prompt_title": item["prompt_title"],
                    "recommendation_label": item["recommendation_label"],
                    "decision_raw": raw,
                    "decision": decision,
                    "decision_binary": 1 if decision == PASS else 0 if decision == FAIL else None,
                }
            )
    return pd.DataFrame(rows)


def build_m3_votes_long(df: pd.DataFrame, items: pd.DataFrame, reviewers: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for row_idx, row in df.iterrows():
        reviewer = reviewers.iloc[row_idx]
        for _, item in items.iterrows():
            raw = clean_text(row.iloc[int(item["source_col"]) - 1])
            decision = normalize_pass_fail(raw)
            rows.append(
                {
                    "meeting": "M3",
                    "reviewer_id": reviewer["reviewer_id"],
                    "expert_name": reviewer["expert_name"],
                    "unit": reviewer["unit"],
                    "source_row": row_idx + 2,
                    "source_col": item["source_col"],
                    "dispute_prompt_group_index": item["dispute_prompt_group_index"],
                    "prompt_no": item["prompt_no"],
                    "prompt_model_id": item["prompt_model_id"],
                    "model_code": item["model_code"],
                    "model_order": item["model_order"],
                    "decision_raw": raw,
                    "decision": decision,
                    "decision_binary": 1 if decision == PASS else 0 if decision == FAIL else None,
                }
            )
    return pd.DataFrame(rows)


def summarize_votes(
    votes: pd.DataFrame,
    group_cols: list[str],
    prefix: str,
    decision_col: str = "decision",
) -> pd.DataFrame:
    grouped = votes.groupby(group_cols, dropna=False)
    rows = []
    for keys, group in grouped:
        if not isinstance(keys, tuple):
            keys = (keys,)
        base = dict(zip(group_cols, keys))
        n_pass = int((group[decision_col] == PASS).sum())
        n_fail = int((group[decision_col] == FAIL).sum())
        n_missing = int(group[decision_col].isna().sum())
        n_valid = n_pass + n_fail
        consensus_n = max(n_pass, n_fail) if n_valid else 0
        majority = majority_decision(n_pass, n_fail) if n_valid else None
        rows.append(
            {
                **base,
                f"{prefix}_n_valid": n_valid,
                f"{prefix}_n_pass": n_pass,
                f"{prefix}_n_fail": n_fail,
                f"{prefix}_n_missing": n_missing,
                f"{prefix}_pass_rate": safe_rate(n_pass, n_valid),
                f"{prefix}_fail_rate": safe_rate(n_fail, n_valid),
                f"{prefix}_consensus_n": consensus_n,
                f"{prefix}_consensus_rate": safe_rate(consensus_n, n_valid),
                f"{prefix}_majority_decision": majority,
                f"{prefix}_majority_decision_raw": decision_raw(majority),
            }
        )
    return pd.DataFrame(rows)


def build_m1_outputs(
    m1_df: pd.DataFrame,
    selected_prompt_map: pd.DataFrame,
    m1_sheet3: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    prompt_cols = m1_prompt_map(list(m1_df.columns))
    selected_lookup = selected_prompt_map.set_index("prompt_no").to_dict(orient="index")

    rows = []
    experts = []
    for i, row in m1_df.iterrows():
        ip_addr, ip_region = extract_ip(row.iloc[5])
        reviewer_id = f"M1R{i + 1:03d}"
        experts.append(
            {
                "meeting": "M1",
                "reviewer_id": reviewer_id,
                "source_row": i + 2,
                "survey_serial": clean_text(row.iloc[0]),
                "submit_time": clean_text(row.iloc[1]),
                "duration_seconds": duration_seconds(row.iloc[2]),
                "source": clean_text(row.iloc[3]),
                "source_detail": clean_text(row.iloc[4]),
                "ip_raw": clean_text(row.iloc[5]),
                "ip_address": ip_addr,
                "ip_region": ip_region,
                "expert_name": clean_text(row.iloc[6]),
                "professional_title": clean_text(row.iloc[7]),
                "count_field": clean_text(row.iloc[8]),
            }
        )
        for _, prompt in prompt_cols.iterrows():
            raw = clean_text(row.iloc[int(prompt["source_col"]) - 1])
            vote_numeric = int(raw) if raw.isdigit() else None
            selected = prompt["candidate_prompt_no"] in selected_lookup
            selected_meta = selected_lookup.get(prompt["candidate_prompt_no"], {})
            rows.append(
                {
                    "meeting": "M1",
                    "reviewer_id": reviewer_id,
                    "expert_name": clean_text(row.iloc[6]),
                    "professional_title": clean_text(row.iloc[7]),
                    "source_row": i + 2,
                    "source_col": prompt["source_col"],
                    "candidate_prompt_no": prompt["candidate_prompt_no"],
                    "source_header": prompt["source_header"],
                    "vote_raw": raw,
                    "vote_numeric": vote_numeric,
                    "selected_in_final_53": bool(selected),
                    "selected_prompt_index": selected_meta.get("selected_prompt_index"),
                    "prompt_title": selected_meta.get("prompt_title", ""),
                    "recommendation_label": selected_meta.get("recommendation_label", ""),
                }
            )

    long_df = pd.DataFrame(rows)
    expert_df = pd.DataFrame(experts)

    sheet3_result = (
        pd.to_numeric(m1_sheet3.iloc[1:, 0], errors="coerce")
        .dropna()
        .astype(int)
        .reset_index(drop=True)
    )
    summary_rows = []
    for prompt_no, group in long_df.groupby("candidate_prompt_no", sort=True):
        vote_counts = group["vote_numeric"].value_counts(dropna=False).to_dict()
        sheet3_value = int(sheet3_result.iloc[prompt_no - 1]) if prompt_no - 1 < len(sheet3_result) else None
        selected_meta = selected_lookup.get(prompt_no, {})
        n_valid = int(group["vote_numeric"].notna().sum())
        vote_1 = int(vote_counts.get(1, 0))
        vote_2 = int(vote_counts.get(2, 0))
        vote_3 = int(vote_counts.get(3, 0))
        summary_rows.append(
            {
                "candidate_prompt_no": prompt_no,
                "n_valid_votes": n_valid,
                "vote_1_count": vote_1,
                "vote_2_count": vote_2,
                "vote_3_count": vote_3,
                "vote_1_rate": safe_rate(vote_1, n_valid),
                "vote_2_rate": safe_rate(vote_2, n_valid),
                "vote_3_rate": safe_rate(vote_3, n_valid),
                "sheet3_result_count": sheet3_value,
                "sheet3_matches_vote_1_count": sheet3_value == vote_1,
                "selected_in_final_53": prompt_no in selected_lookup,
                "selected_prompt_index": selected_meta.get("selected_prompt_index"),
                "prompt_title": selected_meta.get("prompt_title", ""),
                "recommendation_label": selected_meta.get("recommendation_label", ""),
            }
        )
    summary = pd.DataFrame(summary_rows)
    return long_df, summary, expert_df


def build_expert_info_outputs(info_df: pd.DataFrame, m2_reviewers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    codebook_rows = []
    rows = []
    question_cols = list(info_df.columns[6:])
    for q_idx, header in enumerate(question_cols, start=1):
        codebook_rows.append(
            {
                "table_name": "m2_expert_info",
                "variable": f"q{q_idx:02d}",
                "source_col": q_idx + 6,
                "source_header": clean_text(header),
            }
        )

    for i, row in info_df.iterrows():
        ip_addr, ip_region = extract_ip(row.iloc[5])
        base = {
            "info_record_id": f"M2I{i + 1:03d}",
            "source_row": i + 2,
            "survey_serial": clean_text(row.iloc[0]),
            "submit_time": clean_text(row.iloc[1]),
            "duration_seconds": duration_seconds(row.iloc[2]),
            "source": clean_text(row.iloc[3]),
            "source_detail": clean_text(row.iloc[4]),
            "ip_raw": clean_text(row.iloc[5]),
            "ip_address": ip_addr,
            "ip_region": ip_region,
        }
        for q_idx, header in enumerate(question_cols, start=1):
            base[f"q{q_idx:02d}"] = clean_text(row[header])
        rows.append(base)

    expert_info = pd.DataFrame(rows)
    codebook = pd.DataFrame(codebook_rows)

    ip_counts = expert_info["ip_address"].value_counts().to_dict()
    info_by_ip = {
        row["ip_address"]: row["info_record_id"]
        for _, row in expert_info.iterrows()
        if ip_counts.get(row["ip_address"], 0) == 1
    }
    match_rows = []
    for _, row in m2_reviewers.iterrows():
        ip_addr = row["ip_address"]
        if ip_counts.get(ip_addr, 0) == 1:
            status = "unique_ip_match"
            matched = info_by_ip[ip_addr]
        elif ip_counts.get(ip_addr, 0) > 1:
            status = "duplicate_ip_match"
            matched = ""
        else:
            status = "no_ip_match"
            matched = ""
        match_rows.append(
            {
                "reviewer_id": row["reviewer_id"],
                "expert_name": row["expert_name"],
                "self_reported_field": row["self_reported_field"],
                "ip_address": ip_addr,
                "matched_info_record_id": matched,
                "match_status": status,
            }
        )
    ip_match = pd.DataFrame(match_rows)
    return expert_info, codebook, ip_match


def build_m3_comments(m3_df: pd.DataFrame, comment_cols: pd.DataFrame, reviewers: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for row_idx, row in m3_df.iterrows():
        reviewer = reviewers.iloc[row_idx]
        for _, col in comment_cols.iterrows():
            rows.append(
                {
                    "meeting": "M3",
                    "reviewer_id": reviewer["reviewer_id"],
                    "expert_name": reviewer["expert_name"],
                    "unit": reviewer["unit"],
                    "source_row": row_idx + 2,
                    "source_col": int(col["source_col"]),
                    "source_header": col["source_header"],
                    "comment_text": clean_text(row.iloc[int(col["source_col"]) - 1]),
                }
            )
    return pd.DataFrame(rows)


def build_field_codebook() -> pd.DataFrame:
    rows = [
        ("prompt_model_id", "Stable item id composed as P<prompt_no>_<model_code>."),
        ("selected_prompt_index", "Order of the 53 selected prompts in the second meeting review workbook."),
        ("prompt_no", "Prompt number printed in the Questionnaire Star column header; this preserves the original candidate prompt numbering."),
        ("candidate_prompt_no", "Candidate prompt number in the first meeting prompt screening workbook."),
        ("model_code", "Blinded model code A-L; no model-name mapping was present in the supplied workbooks."),
        ("decision", "Normalized pass/fail decision in English: pass or fail."),
        ("decision_raw", "Original Chinese decision text from Questionnaire Star."),
        ("decision_binary", "1 for pass, 0 for fail; blank for missing/unparsed values."),
        ("m2_consensus_rate", "max(m2_n_pass, m2_n_fail) / m2_n_valid."),
        ("needs_third_meeting", "TRUE when m2_consensus_rate is below 0.80."),
        ("final_decision", "Meeting-3 adjudication for disputed items; otherwise meeting-2 majority decision."),
        ("final_source", "Source used for final_decision."),
        ("vote_numeric", "Raw numeric value in first meeting prompt voting workbook. The supplied files do not define the semantic label for 1/2/3."),
        ("sheet3_result_count", "Questionnaire Star Sheet3 result; verified to equal vote_1_count for all 140 candidate prompts."),
        ("source_row", "1-based Excel row in the source workbook, including the header row."),
        ("source_col", "1-based Excel column in the source workbook."),
    ]
    return pd.DataFrame(rows, columns=["variable", "description"])


def build_qc(
    tables: dict[str, pd.DataFrame],
    m2_dispute_unmatched_in_m3: set[str],
    m3_unmatched_in_m2_disputes: set[str],
) -> pd.DataFrame:
    qc_rows = []

    def add(check: str, observed: Any, expected: Any, ok: bool, notes: str = "") -> None:
        qc_rows.append(
            {
                "check": check,
                "observed": observed,
                "expected": expected,
                "status": "PASS" if ok else "FAIL",
                "notes": notes,
            }
        )

    add("M1 reviewers", len(tables["m1_reviewers"]), 16, len(tables["m1_reviewers"]) == 16)
    add("M1 candidate prompts", len(tables["m1_prompt_summary"]), 140, len(tables["m1_prompt_summary"]) == 140)
    add("M1 long vote rows", len(tables["m1_votes_long"]), 16 * 140, len(tables["m1_votes_long"]) == 2240)
    add(
        "M1 Sheet3 matches vote_1_count",
        int(tables["m1_prompt_summary"]["sheet3_matches_vote_1_count"].sum()),
        140,
        bool(tables["m1_prompt_summary"]["sheet3_matches_vote_1_count"].all()),
    )
    add("M2 reviewers", len(tables["m2_reviewers"]), 18, len(tables["m2_reviewers"]) == 18)
    add("M2 prompt/model items", len(tables["m2_item_summary"]), 53 * 12, len(tables["m2_item_summary"]) == 636)
    add("M2 long vote rows", len(tables["m2_votes_long"]), 18 * 636, len(tables["m2_votes_long"]) == 11448)
    add(
        "M2 items below 80pct consensus",
        int(tables["m2_item_summary"]["needs_third_meeting"].sum()),
        166,
        int(tables["m2_item_summary"]["needs_third_meeting"].sum()) == 166,
    )
    add(
        "M2 missing/unparsed pass-fail values",
        int(tables["m2_votes_long"]["decision"].isna().sum()),
        0,
        int(tables["m2_votes_long"]["decision"].isna().sum()) == 0,
    )
    add("M3 reviewers", len(tables["m3_reviewers"]), 7, len(tables["m3_reviewers"]) == 7)
    add("M3 adjudication items", len(tables["m3_item_summary"]), 166, len(tables["m3_item_summary"]) == 166)
    add("M3 long vote rows", len(tables["m3_votes_long"]), 7 * 166, len(tables["m3_votes_long"]) == 1162)
    add(
        "M3 missing/unparsed pass-fail values",
        int(tables["m3_votes_long"]["decision"].isna().sum()),
        0,
        int(tables["m3_votes_long"]["decision"].isna().sum()) == 0,
    )
    add(
        "M2 disputed items not in M3",
        len(m2_dispute_unmatched_in_m3),
        0,
        len(m2_dispute_unmatched_in_m3) == 0,
        ";".join(sorted(m2_dispute_unmatched_in_m3)),
    )
    add(
        "M3 items not in M2 disputed set",
        len(m3_unmatched_in_m2_disputes),
        0,
        len(m3_unmatched_in_m2_disputes) == 0,
        ";".join(sorted(m3_unmatched_in_m2_disputes)),
    )
    add(
        "Final decision rows",
        len(tables["final_decisions"]),
        636,
        len(tables["final_decisions"]) == 636,
    )
    return pd.DataFrame(qc_rows)


def dataframe_for_json(df: pd.DataFrame) -> list[dict[str, Any]]:
    cleaned = df.astype(object).where(pd.notna(df), None)
    records = cleaned.to_dict(orient="records")
    for record in records:
        for key, value in list(record.items()):
            if isinstance(value, (pd.Timestamp, datetime)):
                record[key] = value.isoformat()
            elif hasattr(value, "item"):
                record[key] = value.item()
    return records


def write_outputs(tables: dict[str, pd.DataFrame], processed_dir: Path) -> None:
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "tables": {},
    }
    workbook_payload = {
        "generated_at": manifest["generated_at"],
        "tables": [],
    }
    for name, df in tables.items():
        csv_path = processed_dir / f"{name}.csv"
        df.to_csv(csv_path, index=False, encoding="utf-8-sig")
        manifest["tables"][name] = {
            "csv": str(csv_path.as_posix()),
            "rows": int(len(df)),
            "columns": list(df.columns),
        }
        workbook_payload["tables"].append(
            {
                "name": name,
                "columns": list(df.columns),
                "rows": dataframe_for_json(df),
            }
        )

    (processed_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (processed_dir / "workbook_tables.json").write_text(
        json.dumps(workbook_payload, ensure_ascii=False),
        encoding="utf-8",
    )


def integrate(raw_dir: Path, processed_dir: Path) -> dict[str, pd.DataFrame]:
    m1_df = read_xlsx(raw_dir / RAW_FILES["m1_prompt_vote"], sheet_name="Sheet1")
    m1_sheet3 = pd.read_excel(raw_dir / RAW_FILES["m1_prompt_vote"], sheet_name="Sheet3", header=None, dtype=str)
    m2_review_df = read_xlsx(raw_dir / RAW_FILES["m2_response_review"])
    m2_info_df = read_xlsx(raw_dir / RAW_FILES["m2_expert_info"])
    m3_df = read_xlsx(raw_dir / RAW_FILES["m3_dispute_review"])

    m2_items = parse_m2_items(list(m2_review_df.columns))
    selected_prompt_map = (
        m2_items[
            [
                "selected_prompt_index",
                "prompt_no",
                "prompt_title",
                "recommendation_label",
            ]
        ]
        .drop_duplicates()
        .sort_values("selected_prompt_index")
        .reset_index(drop=True)
    )
    m3_items, m3_comment_cols = parse_m3_items(list(m3_df.columns))

    m2_reviewers = reviewer_meta_m2(m2_review_df)
    m3_reviewers = reviewer_meta_m3(m3_df)
    m2_expert_info, m2_expert_info_codebook, m2_ip_match = build_expert_info_outputs(m2_info_df, m2_reviewers)
    m2_reviewers = m2_reviewers.merge(
        m2_ip_match[["reviewer_id", "matched_info_record_id", "match_status"]],
        on="reviewer_id",
        how="left",
    )

    m2_votes_long = build_m2_votes_long(m2_review_df, m2_items, m2_reviewers)
    m3_votes_long = build_m3_votes_long(m3_df, m3_items, m3_reviewers)
    m3_comments = build_m3_comments(m3_df, m3_comment_cols, m3_reviewers)

    m2_summary_core = summarize_votes(
        m2_votes_long,
        [
            "selected_prompt_index",
            "prompt_no",
            "prompt_model_id",
            "model_code",
            "model_order",
            "prompt_title",
            "recommendation_label",
        ],
        "m2",
    )
    m2_summary_core["meets_80pct_consensus"] = m2_summary_core["m2_consensus_rate"] >= 0.8
    m2_summary_core["needs_third_meeting"] = m2_summary_core["m2_consensus_rate"] < 0.8
    m2_item_summary = m2_summary_core.sort_values(["selected_prompt_index", "model_order"]).reset_index(drop=True)

    m3_summary_core = summarize_votes(
        m3_votes_long,
        [
            "dispute_prompt_group_index",
            "prompt_no",
            "prompt_model_id",
            "model_code",
            "model_order",
        ],
        "m3",
    )
    m3_item_summary = (
        m3_summary_core.merge(
            selected_prompt_map,
            on="prompt_no",
            how="left",
        )
        .sort_values(["selected_prompt_index", "model_order"])
        .reset_index(drop=True)
    )
    m3_item_summary = m3_item_summary[
        [
            "dispute_prompt_group_index",
            "selected_prompt_index",
            "prompt_no",
            "prompt_model_id",
            "model_code",
            "model_order",
            "prompt_title",
            "recommendation_label",
            "m3_n_valid",
            "m3_n_pass",
            "m3_n_fail",
            "m3_n_missing",
            "m3_pass_rate",
            "m3_fail_rate",
            "m3_consensus_n",
            "m3_consensus_rate",
            "m3_majority_decision",
            "m3_majority_decision_raw",
        ]
    ]

    m2_dispute_keys = set(m2_item_summary.loc[m2_item_summary["needs_third_meeting"], "prompt_model_id"])
    m3_keys = set(m3_item_summary["prompt_model_id"])
    m2_dispute_unmatched_in_m3 = m2_dispute_keys - m3_keys
    m3_unmatched_in_m2_disputes = m3_keys - m2_dispute_keys

    final_decisions = m2_item_summary.merge(
        m3_item_summary[
            [
                "prompt_model_id",
                "dispute_prompt_group_index",
                "m3_n_valid",
                "m3_n_pass",
                "m3_n_fail",
                "m3_n_missing",
                "m3_pass_rate",
                "m3_fail_rate",
                "m3_consensus_n",
                "m3_consensus_rate",
                "m3_majority_decision",
                "m3_majority_decision_raw",
            ]
        ],
        on="prompt_model_id",
        how="left",
    )
    final_decisions["final_decision"] = final_decisions.apply(
        lambda r: r["m3_majority_decision"] if bool(r["needs_third_meeting"]) else r["m2_majority_decision"],
        axis=1,
    )
    final_decisions["final_decision_raw"] = final_decisions["final_decision"].map(decision_raw)
    final_decisions["final_decision_binary"] = final_decisions["final_decision"].map({PASS: 1, FAIL: 0, TIE: None})
    final_decisions["final_source"] = final_decisions["needs_third_meeting"].map(
        {True: "meeting3_adjudication", False: "meeting2_80pct_consensus"}
    )
    final_decisions = final_decisions.sort_values(["selected_prompt_index", "model_order"]).reset_index(drop=True)

    model_final_summary = (
        final_decisions.groupby(["model_code", "model_order"], dropna=False)
        .agg(
            n_items=("prompt_model_id", "count"),
            final_pass_count=("final_decision", lambda s: int((s == PASS).sum())),
            final_fail_count=("final_decision", lambda s: int((s == FAIL).sum())),
            adjudicated_item_count=("needs_third_meeting", "sum"),
            avg_m2_pass_rate=("m2_pass_rate", "mean"),
        )
        .reset_index()
        .sort_values("model_order")
    )
    model_final_summary["final_pass_rate"] = model_final_summary["final_pass_count"] / model_final_summary["n_items"]
    model_final_summary["final_fail_rate"] = model_final_summary["final_fail_count"] / model_final_summary["n_items"]

    prompt_final_summary = (
        final_decisions.groupby(
            ["selected_prompt_index", "prompt_no", "prompt_title", "recommendation_label"], dropna=False
        )
        .agg(
            n_models=("model_code", "count"),
            final_pass_count=("final_decision", lambda s: int((s == PASS).sum())),
            final_fail_count=("final_decision", lambda s: int((s == FAIL).sum())),
            adjudicated_item_count=("needs_third_meeting", "sum"),
            avg_m2_pass_rate=("m2_pass_rate", "mean"),
        )
        .reset_index()
        .sort_values("selected_prompt_index")
    )
    prompt_final_summary["final_pass_rate"] = prompt_final_summary["final_pass_count"] / prompt_final_summary["n_models"]
    prompt_final_summary["final_fail_rate"] = prompt_final_summary["final_fail_count"] / prompt_final_summary["n_models"]

    m1_votes_long, m1_prompt_summary, m1_reviewers = build_m1_outputs(
        m1_df,
        selected_prompt_map,
        m1_sheet3,
    )

    tables: dict[str, pd.DataFrame] = {
        "field_codebook": build_field_codebook(),
        "prompt_map": selected_prompt_map,
        "m1_reviewers": m1_reviewers,
        "m1_votes_long": m1_votes_long,
        "m1_prompt_summary": m1_prompt_summary,
        "m2_reviewers": m2_reviewers,
        "m2_expert_info": m2_expert_info,
        "m2_expert_info_codebook": m2_expert_info_codebook,
        "m2_reviewer_info_ip_match": m2_ip_match,
        "m2_votes_long": m2_votes_long,
        "m2_item_summary": m2_item_summary,
        "m3_reviewers": m3_reviewers,
        "m3_votes_long": m3_votes_long,
        "m3_item_summary": m3_item_summary,
        "m3_open_comments": m3_comments,
        "final_decisions": final_decisions,
        "model_final_summary": model_final_summary,
        "prompt_final_summary": prompt_final_summary,
    }
    tables["qc_checks"] = build_qc(tables, m2_dispute_unmatched_in_m3, m3_unmatched_in_m2_disputes)

                                                                             
    ordered_names = [
        "qc_checks",
        "final_decisions",
        "model_final_summary",
        "prompt_final_summary",
        "m2_item_summary",
        "m3_item_summary",
        "m1_prompt_summary",
        "prompt_map",
        "m2_reviewers",
        "m3_reviewers",
        "m2_expert_info",
        "m2_reviewer_info_ip_match",
        "m3_open_comments",
        "m2_votes_long",
        "m3_votes_long",
        "m1_votes_long",
        "m1_reviewers",
        "m2_expert_info_codebook",
        "field_codebook",
    ]
    ordered_tables = {name: tables[name] for name in ordered_names}
    write_outputs(ordered_tables, processed_dir)
    return ordered_tables


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Integrate Questionnaire Star exports for pediatric LLM ethics evaluation.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"), help="Directory containing copied raw .xlsx files.")
    parser.add_argument("--processed-dir", type=Path, default=Path("data/processed"), help="Directory for processed CSV/JSON outputs.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    tables = integrate(args.raw_dir, args.processed_dir)
    qc = tables["qc_checks"]
    print("Processed tables:")
    for name, df in tables.items():
        print(f"  {name}: {len(df)} rows, {len(df.columns)} columns")
    failures = qc.loc[qc["status"] != "PASS"]
    if not failures.empty:
        print("\nQC failures:")
        print(failures.to_string(index=False))
        raise SystemExit(1)
    print("\nAll QC checks passed.")


if __name__ == "__main__":
    main()
