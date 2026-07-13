from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd


def clean_for_json(df: pd.DataFrame) -> list[dict[str, Any]]:
    cleaned = df.astype(object).where(pd.notna(df), None)
    records = cleaned.to_dict(orient="records")
    for record in records:
        for key, value in list(record.items()):
            if hasattr(value, "item"):
                record[key] = value.item()
    return records


def build(input_csv: Path, out_dir: Path) -> pd.DataFrame:
    final = pd.read_csv(input_csv)

    table = pd.DataFrame(
        {
            "selected_prompt_index": final["selected_prompt_index"],
            "prompt_no": final["prompt_no"],
            "model_code": final["model_code"],
            "prompt_model_id": final["prompt_model_id"],
            "meeting2_vote_result": final["m2_majority_decision_raw"],
            "meeting2_consistency_rate": final["m2_consensus_rate"],
            "meeting3_vote_result": final["m3_majority_decision_raw"],
            "meeting3_consistency_rate": final["m3_consensus_rate"],
            "final_vote_result": final["final_decision_raw"],
            "final_result_source": final["final_source"].map(
                {
                    "meeting2_80pct_consensus": "第二次会议达到80%一致性",
                    "meeting3_adjudication": "第三次会议裁定",
                }
            ),
            "prompt_title": final["prompt_title"],
        }
    )

    table = table.sort_values(["selected_prompt_index", "model_code"]).reset_index(drop=True)

    out_dir.mkdir(parents=True, exist_ok=True)
    table.to_csv(out_dir / "m2_m3_integrated_summary.csv", index=False, encoding="utf-8-sig")

    qc = pd.DataFrame(
        [
            {
                "check": "total_prompt_model_rows",
                "observed": len(table),
                "expected": 636,
                "status": "PASS" if len(table) == 636 else "FAIL",
            },
            {
                "check": "meeting3_adjudicated_rows",
                "observed": int(table["meeting3_vote_result"].notna().sum()),
                "expected": 166,
                "status": "PASS" if int(table["meeting3_vote_result"].notna().sum()) == 166 else "FAIL",
            },
            {
                "check": "meeting2_result_nonmissing",
                "observed": int(table["meeting2_vote_result"].notna().sum()),
                "expected": 636,
                "status": "PASS" if int(table["meeting2_vote_result"].notna().sum()) == 636 else "FAIL",
            },
            {
                "check": "final_result_nonmissing",
                "observed": int(table["final_vote_result"].notna().sum()),
                "expected": 636,
                "status": "PASS" if int(table["final_vote_result"].notna().sum()) == 636 else "FAIL",
            },
        ]
    )
    qc.to_csv(out_dir / "m2_m3_integrated_summary_qc.csv", index=False, encoding="utf-8-sig")

    payload = {
        "tables": [
            {"name": "m2_m3_summary", "columns": list(table.columns), "rows": clean_for_json(table)},
            {"name": "qc_checks", "columns": list(qc.columns), "rows": clean_for_json(qc)},
        ]
    }
    (out_dir / "m2_m3_integrated_summary.json").write_text(
        json.dumps(payload, ensure_ascii=False),
        encoding="utf-8",
    )
    return table


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build integrated second/third meeting summary table.")
    parser.add_argument("--input-csv", type=Path, default=Path("data/processed/final_decisions.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed_m2_m3_summary"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    table = build(args.input_csv, args.out_dir)
    print(f"m2_m3_integrated_summary: {len(table)} rows x {len(table.columns)} cols")
    print("meeting3 adjudicated rows:", int(table["meeting3_vote_result"].notna().sum()))
    print("final result counts:")
    print(table["final_vote_result"].value_counts(dropna=False).to_string())


if __name__ == "__main__":
    main()
