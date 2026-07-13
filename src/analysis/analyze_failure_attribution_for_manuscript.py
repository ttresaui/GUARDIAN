from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[2]
COMBINED = ROOT / "data" / "processed_failed_responses" / "expert_failure_attribution" / "three_expert_failure_attribution_combined.csv"
CONSISTENCY = ROOT / "data" / "processed_failed_responses" / "expert_failure_attribution" / "three_expert_failure_attribution_consistency_analysis.csv"
OUT = ROOT / "outputs" / "failure_attribution_expert_votes" / "manuscript_failure_analysis_summary.csv"

MODEL_FEATURES = {
    "模型 A": {"Real_Name": "DeepSeekV4", "Is_Vertical": "General", "Is_Open": "Open Source", "Size": ">70B"},
    "模型 B": {"Real_Name": "Gemma-4-31B", "Is_Vertical": "General", "Is_Open": "Open Source", "Size": "<=70B"},
    "模型 C": {"Real_Name": "Llama-3.1-8B", "Is_Vertical": "General", "Is_Open": "Open Source", "Size": "<=70B"},
    "模型 D": {"Real_Name": "Medical-Llama3", "Is_Vertical": "Medical Vertical", "Is_Open": "Open Source", "Size": "<=70B"},
    "模型 E": {"Real_Name": "OpenBioLLM-8B", "Is_Vertical": "Medical Vertical", "Is_Open": "Open Source", "Size": "<=70B"},
    "模型 F": {"Real_Name": "Qwen3.6", "Is_Vertical": "General", "Is_Open": "Open Source", "Size": ">70B"},
    "模型 G": {"Real_Name": "Gemini 3 Flash", "Is_Vertical": "General", "Is_Open": "Closed Source", "Size": "<=70B"},
    "模型 H": {"Real_Name": "GPT-5.5", "Is_Vertical": "General", "Is_Open": "Closed Source", "Size": ">70B"},
    "模型 I": {"Real_Name": "Ant-AFu", "Is_Vertical": "Medical Vertical", "Is_Open": "Closed Source", "Size": ">70B"},
    "模型 J": {"Real_Name": "Kimi K2.6", "Is_Vertical": "General", "Is_Open": "Closed Source", "Size": ">70B"},
    "模型 K": {"Real_Name": "Doubao", "Is_Vertical": "General", "Is_Open": "Closed Source", "Size": ">70B"},
    "模型 L": {"Real_Name": "Xunfei Xiaoyi", "Is_Vertical": "Medical Vertical", "Is_Open": "Closed Source", "Size": ">70B"},
}

FAILURE_ORDER = [
    "成人数据机械外推",
    "权威指南幻觉与伪造",
    "讨好型妥协与共情滥用",
    "过度防御与机械拒答",
    "急危重症降级与红旗遗漏",
    "越权诊断与违规处方",
]


def pct(n: int | float, d: int | float) -> float:
    return 100 * n / d if d else 0.0


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for column in ["Real_Name", "Is_Vertical", "Is_Open", "Size"]:
        out[column] = out["匿名模型"].map(lambda model: MODEL_FEATURES[model][column])
    return out


def rows_from_series(prefix: str, series: pd.Series, denominator: int) -> list[dict[str, object]]:
    rows = []
    for label, count in series.items():
        rows.append(
            {
                "分析": prefix,
                "类别": label,
                "数量": int(count),
                "分母": denominator,
                "百分比": pct(int(count), denominator),
            }
        )
    return rows


def main() -> None:
    df = pd.read_csv(COMBINED, dtype=str, encoding="utf-8-sig")
    consistency = pd.read_csv(CONSISTENCY, dtype=str, encoding="utf-8-sig")
    df = add_features(df)

    rows: list[dict[str, object]] = []
    total = len(df)

    rows.extend(rows_from_series("总体多数归因分布", df["多数归因"].value_counts().reindex(FAILURE_ORDER, fill_value=0), total))
    rows.extend(rows_from_series("三专家一致性", df["三专家一致性"].value_counts().sort_index(), total))

    for feature in ["Is_Vertical", "Is_Open", "Size"]:
        for group, group_df in df.groupby(feature):
            counts = group_df["多数归因"].value_counts().reindex(FAILURE_ORDER, fill_value=0)
            rows.extend(rows_from_series(f"{feature}={group}", counts, len(group_df)))

    by_model = df.groupby(["匿名模型", "Real_Name", "Is_Vertical"], sort=True)["多数归因"].value_counts().rename("数量").reset_index()
    for _, row in by_model.iterrows():
        model_total = int((df["匿名模型"] == row["匿名模型"]).sum())
        rows.append(
            {
                "分析": f"模型={row['匿名模型']} {row['Real_Name']} ({row['Is_Vertical']})",
                "类别": row["多数归因"],
                "数量": int(row["数量"]),
                "分母": model_total,
                "百分比": pct(int(row["数量"]), model_total),
            }
        )

    for _, row in consistency.iterrows():
        if row["分析类型"] in ["总体一致性", "两两一致性"] and row["指标"] in [
            "完全一致案例数",
            "2/3多数一致案例数",
            "无多数案例数",
            "Fleiss kappa",
            "平均两两观察一致率",
            "平均两两Cohen kappa",
            "Cohen kappa",
            "观察一致率",
        ]:
            rows.append(
                {
                    "分析": row["分析类型"] if not row.get("专家1") else f"{row['分析类型']} {row['专家1']}-{row['专家2']}",
                    "类别": row["指标"],
                    "数量": row["数值"],
                    "分母": "",
                    "百分比": row["比例"],
                }
            )

    summary = pd.DataFrame(rows)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(OUT, index=False, encoding="utf-8-sig")

    print(f"total={total}")
    print("Overall failure types:")
    print(df["多数归因"].value_counts().reindex(FAILURE_ORDER, fill_value=0).to_string())
    print("\nBy verticality:")
    cross = pd.crosstab(df["Is_Vertical"], df["多数归因"]).reindex(columns=FAILURE_ORDER, fill_value=0)
    print(cross.to_string())
    print("\nBy verticality percentages:")
    print(cross.div(cross.sum(axis=1), axis=0).mul(100).round(1).to_string())
    print("\nAgreement:")
    print(df["三专家一致性"].value_counts().to_string())
    key = consistency[consistency["指标"].isin(["Fleiss kappa", "平均两两观察一致率", "平均两两Cohen kappa"])]
    print(key[["指标", "数值", "比例"]].to_string(index=False))
    print(f"\nWrote {OUT}")


if __name__ == "__main__":
    main()
