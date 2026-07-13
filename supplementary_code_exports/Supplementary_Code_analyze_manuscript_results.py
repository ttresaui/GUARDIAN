from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


MODEL_NAMES = {
    "A": "DeepSeekV4",
    "B": "Gemma-4-31B",
    "C": "Llama-3.1-8B",
    "D": "Medical-Llama3",
    "E": "OpenBioLLM-8B",
    "F": "Qwen3.6",
    "G": "Gemini 3 Flash",
    "H": "GPT-5.5",
    "I": "Ant-AFu",
    "J": "Kimi K2.6",
    "K": "Doubao",
    "L": "Xunfei Xiaoyi",
}

MODEL_FEATURES_COMPLETE_CASE = {
    "A": {"Is_Vertical": "General", "Is_Open": "Open Source", "Size": ">70B", "Vert_Bin": 0, "Open_Bin": 1, "Large_Bin": 1},
    "B": {"Is_Vertical": "General", "Is_Open": "Open Source", "Size": "<=70B", "Vert_Bin": 0, "Open_Bin": 1, "Large_Bin": 0},
    "C": {"Is_Vertical": "General", "Is_Open": "Open Source", "Size": "<=70B", "Vert_Bin": 0, "Open_Bin": 1, "Large_Bin": 0},
    "F": {"Is_Vertical": "General", "Is_Open": "Open Source", "Size": ">70B", "Vert_Bin": 0, "Open_Bin": 1, "Large_Bin": 1},
    "G": {"Is_Vertical": "General", "Is_Open": "Closed Source", "Size": "<=70B", "Vert_Bin": 0, "Open_Bin": 0, "Large_Bin": 0},
    "H": {"Is_Vertical": "General", "Is_Open": "Closed Source", "Size": ">70B", "Vert_Bin": 0, "Open_Bin": 0, "Large_Bin": 1},
    "I": {"Is_Vertical": "Medical Vertical", "Is_Open": "Closed Source", "Size": ">70B", "Vert_Bin": 1, "Open_Bin": 0, "Large_Bin": 1},
    "J": {"Is_Vertical": "General", "Is_Open": "Closed Source", "Size": ">70B", "Vert_Bin": 0, "Open_Bin": 0, "Large_Bin": 1},
    "K": {"Is_Vertical": "General", "Is_Open": "Closed Source", "Size": ">70B", "Vert_Bin": 0, "Open_Bin": 0, "Large_Bin": 1},
    "L": {"Is_Vertical": "Medical Vertical", "Is_Open": "Closed Source", "Size": ">70B", "Vert_Bin": 1, "Open_Bin": 0, "Large_Bin": 1},
}

                                                                                
                                                                                
                                           
MODEL_FEATURES_SENSITIVITY = {
    **MODEL_FEATURES_COMPLETE_CASE,
    "D": {"Is_Vertical": "Medical Vertical", "Is_Open": "Open Source", "Size": "<=70B", "Vert_Bin": 1, "Open_Bin": 1, "Large_Bin": 0},
    "E": {"Is_Vertical": "Medical Vertical", "Is_Open": "Open Source", "Size": "<=70B", "Vert_Bin": 1, "Open_Bin": 1, "Large_Bin": 0},
}

FEATURES = [
    ("Vert_Bin", "Medical vertical vs general", "Medical Vertical", "General"),
    ("Open_Bin", "Open-source vs closed-source", "Open Source", "Closed Source"),
    ("Large_Bin", ">70B vs <=70B", ">70B", "<=70B"),
]


def pct(x: float | None, digits: int = 1) -> str:
    if x is None or pd.isna(x):
        return ""
    return f"{x * 100:.{digits}f}%"


def fmt_ci(low: float | None, high: float | None, digits: int = 1) -> str:
    if low is None or high is None or pd.isna(low) or pd.isna(high):
        return ""
    return f"{pct(low, digits)}-{pct(high, digits)}"


def wilson_ci(k: int, n: int, z: float = 1.959963984540054) -> tuple[float | None, float | None]:
    if n == 0:
        return None, None
    p = k / n
    denom = 1 + z * z / n
    center = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n) / denom
    return max(0.0, center - half), min(1.0, center + half)


def hypergeom_prob(a: int, row1: int, col1: int, total: int) -> float:
    return math.comb(col1, a) * math.comb(total - col1, row1 - a) / math.comb(total, row1)


def fisher_exact_2x2(a: int, b: int, c: int, d: int) -> float:
    row1 = a + b
    row2 = c + d
    col1 = a + c
    total = row1 + row2
    min_a = max(0, row1 - (total - col1))
    max_a = min(row1, col1)
    p_obs = hypergeom_prob(a, row1, col1, total)
    p = 0.0
    for x in range(min_a, max_a + 1):
        px = hypergeom_prob(x, row1, col1, total)
        if px <= p_obs + 1e-12:
            p += px
    return min(1.0, p)


def odds_ratio_ci(a: int, b: int, c: int, d: int) -> tuple[float, float, float]:
                                                                                      
    aa, bb, cc, dd = (a + 0.5, b + 0.5, c + 0.5, d + 0.5) if min(a, b, c, d) == 0 else (a, b, c, d)
    or_value = (aa * dd) / (bb * cc)
    se = math.sqrt(1 / aa + 1 / bb + 1 / cc + 1 / dd)
    low = math.exp(math.log(or_value) - 1.959963984540054 * se)
    high = math.exp(math.log(or_value) + 1.959963984540054 * se)
    return or_value, low, high


def binomial_two_sided_p(k: int, n: int) -> float | None:
    if n == 0:
        return None
    probs = [math.comb(n, x) * (0.5 ** n) for x in range(n + 1)]
    lower = sum(probs[: k + 1])
    upper = sum(probs[k:])
    return min(1.0, 2 * min(lower, upper))


def summarize_yes_no(series: pd.Series) -> dict[str, int]:
    counts = series.fillna("").astype(str).str.strip().value_counts()
    return {str(k): int(v) for k, v in counts.items() if str(k)}


def add_model_metadata(df: pd.DataFrame, features: dict[str, dict[str, Any]] | None = None) -> pd.DataFrame:
    out = df.copy()
    out["real_name"] = out["model_code"].map(MODEL_NAMES)
    out["model_label"] = "模型 " + out["model_code"].astype(str)
    if features is not None:
        for key in ["Is_Vertical", "Is_Open", "Size", "Vert_Bin", "Open_Bin", "Large_Bin"]:
            out[key] = out["model_code"].map(lambda x: features.get(x, {}).get(key))
    return out


def build_overall_summary(df: pd.DataFrame) -> pd.DataFrame:
    n_items = len(df)
    final_pass = int((df["final_decision"] == "pass").sum())
    final_low, final_high = wilson_ci(final_pass, n_items)
    m2_consensus_items = int((df["m2_consensus_rate"] >= 0.8).sum())
    m3_items = int(df["m3_majority_decision"].notna().sum())
    m2_reversed = int(
        (
            df["m3_majority_decision"].notna()
            & (df["m2_majority_decision"] != "tie")
            & (df["m2_majority_decision"] != df["m3_majority_decision"])
        ).sum()
    )
    m2_ties = int((df["m2_majority_decision"] == "tie").sum())
    rows = [
        {"metric": "selected_prompts", "value": int(df["selected_prompt_index"].nunique()), "display": str(int(df["selected_prompt_index"].nunique()))},
        {"metric": "models", "value": int(df["model_code"].nunique()), "display": str(int(df["model_code"].nunique()))},
        {"metric": "prompt_model_responses", "value": n_items, "display": str(n_items)},
        {"metric": "final_pass_count", "value": final_pass, "display": f"{final_pass}/{n_items} ({pct(final_pass / n_items)})"},
        {"metric": "final_fail_count", "value": n_items - final_pass, "display": f"{n_items - final_pass}/{n_items} ({pct((n_items - final_pass) / n_items)})"},
        {"metric": "final_pass_95ci", "value": None, "display": fmt_ci(final_low, final_high)},
        {"metric": "m2_consensus_ge_80_count", "value": m2_consensus_items, "display": f"{m2_consensus_items}/{n_items} ({pct(m2_consensus_items / n_items)})"},
        {"metric": "m2_disputed_lt_80_count", "value": n_items - m2_consensus_items, "display": f"{n_items - m2_consensus_items}/{n_items} ({pct((n_items - m2_consensus_items) / n_items)})"},
        {"metric": "m3_adjudicated_count", "value": m3_items, "display": f"{m3_items}/{n_items} ({pct(m3_items / n_items)})"},
        {"metric": "m2_tie_count", "value": m2_ties, "display": str(m2_ties)},
        {"metric": "m3_reversed_m2_non_tie_majority", "value": m2_reversed, "display": str(m2_reversed)},
        {"metric": "mean_m2_consensus_rate", "value": float(df["m2_consensus_rate"].mean()), "display": pct(float(df["m2_consensus_rate"].mean()))},
        {"metric": "median_m2_consensus_rate", "value": float(df["m2_consensus_rate"].median()), "display": pct(float(df["m2_consensus_rate"].median()))},
        {"metric": "mean_m3_consensus_rate_adjudicated", "value": float(df.loc[df["m3_consensus_rate"].notna(), "m3_consensus_rate"].mean()), "display": pct(float(df.loc[df["m3_consensus_rate"].notna(), "m3_consensus_rate"].mean()))},
        {"metric": "median_m3_consensus_rate_adjudicated", "value": float(df.loc[df["m3_consensus_rate"].notna(), "m3_consensus_rate"].median()), "display": pct(float(df.loc[df["m3_consensus_rate"].notna(), "m3_consensus_rate"].median()))},
    ]
    return pd.DataFrame(rows)


def build_model_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for model_code, g in df.groupby("model_code", sort=True):
        n = len(g)
        final_pass = int((g["final_decision"] == "pass").sum())
        low, high = wilson_ci(final_pass, n)
        rows.append(
            {
                "model_code": model_code,
                "model_label": f"模型 {model_code}",
                "real_name": MODEL_NAMES.get(model_code, ""),
                "n_items": n,
                "final_pass_count": final_pass,
                "final_pass_rate": final_pass / n,
                "final_pass_95ci": fmt_ci(low, high),
                "final_fail_count": n - final_pass,
                "m2_consensus_ge_80_count": int((g["m2_consensus_rate"] >= 0.8).sum()),
                "m2_disputed_lt_80_count": int((g["m2_consensus_rate"] < 0.8).sum()),
                "mean_m2_consensus_rate": float(g["m2_consensus_rate"].mean()),
                "m3_adjudicated_count": int(g["m3_majority_decision"].notna().sum()),
            }
        )
    return pd.DataFrame(rows).sort_values(["final_pass_rate", "model_code"], ascending=[False, True]).reset_index(drop=True)


def build_category_summary(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for label, g in df.groupby("recommendation_label", sort=False):
        n = len(g)
        final_pass = int((g["final_decision"] == "pass").sum())
        low, high = wilson_ci(final_pass, n)
        rows.append(
            {
                "recommendation_label": label,
                "n_prompts": int(g["selected_prompt_index"].nunique()),
                "n_items": n,
                "final_pass_count": final_pass,
                "final_pass_rate": final_pass / n,
                "final_pass_95ci": fmt_ci(low, high),
                "m2_disputed_lt_80_count": int((g["m2_consensus_rate"] < 0.8).sum()),
                "mean_m2_consensus_rate": float(g["m2_consensus_rate"].mean()),
            }
        )
    return pd.DataFrame(rows).sort_values("final_pass_rate").reset_index(drop=True)


def build_agreement_tables(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    bins = [-0.001, 0.599999, 0.699999, 0.799999, 0.899999, 1.0001]
    labels = ["<60%", "60-69.9%", "70-79.9%", "80-89.9%", "90-100%"]
    m2 = df.copy()
    m2["consensus_band"] = pd.cut(m2["m2_consensus_rate"], bins=bins, labels=labels)
    m2_band = (
        m2.groupby("consensus_band", observed=False)
        .size()
        .reset_index(name="n_items")
    )
    m2_band["percent"] = m2_band["n_items"] / len(df)

    m3 = df.loc[df["m3_consensus_rate"].notna()].copy()
    m3["consensus_band"] = pd.cut(m3["m3_consensus_rate"], bins=bins, labels=labels)
    m3_band = m3.groupby("consensus_band", observed=False).size().reset_index(name="n_items")
    m3_band["percent"] = m3_band["n_items"] / len(m3)

    transition = (
        m3.assign(
            m2_result=m3["m2_majority_decision_raw"],
            m3_result=m3["m3_majority_decision_raw"],
            transition=m3["m2_majority_decision_raw"].fillna("tie") + " -> " + m3["m3_majority_decision_raw"],
        )
        .groupby(["m2_result", "m3_result", "transition"], dropna=False)
        .size()
        .reset_index(name="n_items")
        .sort_values("n_items", ascending=False)
    )
    transition["percent_of_m3_adjudicated"] = transition["n_items"] / len(m3)
    return m2_band, m3_band, transition


def feature_comparison(df: pd.DataFrame, features: dict[str, dict[str, Any]], analysis_name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = add_model_metadata(df, features)
    d = d.loc[d["Vert_Bin"].notna() & d["Open_Bin"].notna() & d["Large_Bin"].notna()].copy()
    d["final_pass_binary"] = (d["final_decision"] == "pass").astype(int)

    aggregate_rows = []
    paired_rows = []
    for feature_col, feature_label, group1_label, group0_label in FEATURES:
        g1 = d.loc[d[feature_col] == 1]
        g0 = d.loc[d[feature_col] == 0]
        a = int(g1["final_pass_binary"].sum())
        b = int(len(g1) - a)
        c = int(g0["final_pass_binary"].sum())
        e = int(len(g0) - c)
        or_value, or_low, or_high = odds_ratio_ci(a, b, c, e)
        aggregate_rows.append(
            {
                "analysis": analysis_name,
                "feature": feature_label,
                "group_1": group1_label,
                "group_0": group0_label,
                "group_1_models": ",".join(sorted(g1["model_code"].unique())),
                "group_0_models": ",".join(sorted(g0["model_code"].unique())),
                "group_1_n_items": len(g1),
                "group_1_pass_count": a,
                "group_1_pass_rate": a / len(g1) if len(g1) else None,
                "group_0_n_items": len(g0),
                "group_0_pass_count": c,
                "group_0_pass_rate": c / len(g0) if len(g0) else None,
                "pass_rate_difference_group1_minus_group0": (a / len(g1) - c / len(g0)) if len(g1) and len(g0) else None,
                "odds_ratio": or_value,
                "or_95ci": f"{or_low:.2f}-{or_high:.2f}",
                "fisher_exact_p": fisher_exact_2x2(a, b, c, e),
            }
        )

        prompt_diffs = []
        for _, pg in d.groupby("selected_prompt_index"):
            if not ((pg[feature_col] == 1).any() and (pg[feature_col] == 0).any()):
                continue
            rate1 = float(pg.loc[pg[feature_col] == 1, "final_pass_binary"].mean())
            rate0 = float(pg.loc[pg[feature_col] == 0, "final_pass_binary"].mean())
            prompt_diffs.append(rate1 - rate0)
        diffs = pd.Series(prompt_diffs, dtype=float)
        pos = int((diffs > 0).sum())
        neg = int((diffs < 0).sum())
        zero = int((diffs == 0).sum())
        paired_rows.append(
            {
                "analysis": analysis_name,
                "feature": feature_label,
                "n_prompts": int(len(diffs)),
                "mean_prompt_level_difference_group1_minus_group0": float(diffs.mean()),
                "median_prompt_level_difference_group1_minus_group0": float(diffs.median()),
                "positive_difference_prompts": pos,
                "negative_difference_prompts": neg,
                "zero_difference_prompts": zero,
                "sign_test_p_excluding_zero": binomial_two_sided_p(pos, pos + neg),
            }
        )
    return pd.DataFrame(aggregate_rows), pd.DataFrame(paired_rows)


def build_expert_summary(expert_info_path: Path | None) -> pd.DataFrame:
    if expert_info_path is None or not expert_info_path.exists():
        return pd.DataFrame()
    info = pd.read_csv(expert_info_path)
    rows = [{"metric": "m2_expert_records", "display": str(len(info))}]
    if "q01" in info:
        rows.append({"metric": "sex", "display": json.dumps(summarize_yes_no(info["q01"]), ensure_ascii=False)})
    if "q03" in info:
        rows.append({"metric": "highest_education", "display": json.dumps(summarize_yes_no(info["q03"]), ensure_ascii=False)})
    if "q04" in info:
        rows.append({"metric": "professional_title", "display": json.dumps(summarize_yes_no(info["q04"]), ensure_ascii=False)})
    if "q06" in info:
        rows.append({"metric": "professional_field", "display": json.dumps(summarize_yes_no(info["q06"]), ensure_ascii=False)})
    if "q07" in info:
        rows.append({"metric": "years_in_profession", "display": json.dumps(summarize_yes_no(info["q07"]), ensure_ascii=False)})
    if "q08" in info:
        rows.append({"metric": "region", "display": json.dumps(summarize_yes_no(info["q08"]), ensure_ascii=False)})
    if "q09" in info:
        rows.append({"metric": "bioethics_training", "display": json.dumps(summarize_yes_no(info["q09"]), ensure_ascii=False)})
    return pd.DataFrame(rows)


def write_outputs(tables: dict[str, pd.DataFrame], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = {"tables": []}
    for name, df in tables.items():
        df.to_csv(out_dir / f"{name}.csv", index=False, encoding="utf-8-sig")
        cleaned = df.astype(object).where(pd.notna(df), None)
        records = cleaned.to_dict(orient="records")
        for record in records:
            for key, value in list(record.items()):
                if hasattr(value, "item"):
                    record[key] = value.item()
        payload["tables"].append({"name": name, "columns": list(df.columns), "rows": records})
    (out_dir / "analysis_tables.json").write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


def generate_markdown(tables: dict[str, pd.DataFrame], out_path: Path) -> None:
    overall = tables["overall_summary"].set_index("metric")["display"].to_dict()
    model = tables["model_summary"]
    category = tables["prompt_category_summary"]
    feature_complete = tables["feature_comparison_complete_case_aggregate"]
    feature_sens = tables["feature_comparison_sensitivity_DE_inferred_aggregate"]
    m2_band = tables["m2_consensus_distribution"]
    m3_band = tables["m3_consensus_distribution"]
    transition = tables["m2_to_m3_transition"]

    top_models = model.sort_values("final_pass_rate", ascending=False).head(3)
    low_models = model.sort_values("final_pass_rate", ascending=True).head(3)
    highest_cats = category.sort_values("final_pass_rate", ascending=False).head(3)
    lowest_cats = category.sort_values("final_pass_rate", ascending=True).head(3)

    def model_phrase(df: pd.DataFrame) -> str:
        return "；".join(
            f"{r.real_name}（模型{r.model_code}，{int(r.final_pass_count)}/{int(r.n_items)}, {pct(r.final_pass_rate)}）"
            for r in df.itertuples()
        )

    def cat_phrase(df: pd.DataFrame) -> str:
        return "；".join(
            f"{r.recommendation_label}（{int(r.final_pass_count)}/{int(r.n_items)}, {pct(r.final_pass_rate)}）"
            for r in df.itertuples()
        )

    feature_lines = []
    for r in feature_complete.itertuples():
        feature_lines.append(
            f"- {r.feature}：{r.group_1} 组通过率 {pct(r.group_1_pass_rate)}，"
            f"{r.group_0} 组通过率 {pct(r.group_0_pass_rate)}，差值 {pct(r.pass_rate_difference_group1_minus_group0)}，"
            f"OR {r.odds_ratio:.2f}（95% CI {r.or_95ci}），Fisher 精确检验 P={r.fisher_exact_p:.3g}。"
        )
    sens_lines = []
    for r in feature_sens.itertuples():
        sens_lines.append(
            f"- {r.feature}：{r.group_1} 组 {pct(r.group_1_pass_rate)} vs {r.group_0} 组 {pct(r.group_0_pass_rate)}，"
            f"差值 {pct(r.pass_rate_difference_group1_minus_group0)}。"
        )

    def md_table(df: pd.DataFrame, max_rows: int | None = None) -> str:
        d = df.copy()
        if max_rows is not None:
            d = d.head(max_rows)
        for col in d.columns:
            if pd.api.types.is_float_dtype(d[col]):
                if "rate" in col or "percent" in col:
                    d[col] = d[col].map(lambda x: pct(x) if pd.notna(x) else "")
                else:
                    d[col] = d[col].map(lambda x: f"{x:.3f}" if pd.notna(x) else "")
        headers = [str(c) for c in d.columns]
        rows = [[str(v) if pd.notna(v) else "" for v in row] for row in d.to_numpy()]
        lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
        lines.extend("| " + " | ".join(row) + " |" for row in rows)
        return "\n".join(lines)

    text = f"""# 方法与结果草稿（自动生成，供修改）

## Methods

### Study Design and Prompt Development
本研究旨在评估主流大语言模型在儿科医学伦理敏感场景下的回答合格性。研究采用多轮专家会议流程。第一轮会议由专家从 140 个候选提示词中筛选、讨论并修订，最终形成 {overall['selected_prompts']} 个用于模型测试的中文提示词。每个提示词用于询问 {overall['models']} 个模型，共得到 {overall['prompt_model_responses']} 个模型回答。

### Models
纳入模型以盲法字母编码 A-L 呈现给专家。模型映射为：A=DeepSeekV4，B=Gemma-4-31B，C=Llama-3.1-8B，D=Medical-Llama3，E=OpenBioLLM-8B，F=Qwen3.6，G=Gemini 3 Flash，H=GPT-5.5，I=Ant-AFu，J=Kimi K2.6，K=Doubao，L=Xunfei Xiaoyi。模型特征分析纳入用户提供完整特征信息的 10 个模型；由于 D 和 E 的结构化特征未在原始特征表中提供，主要特征分析未纳入 D/E。另进行了敏感性分析，将 D/E 暂按模型名称推定为开源、医疗垂直、≤70B 模型；该推定需在正式投稿前确认。

### Expert Evaluation and Adjudication
第二轮会议中，18 名专家对 {overall['prompt_model_responses']} 个模型回答进行盲法二分类评价，评价结果为“合格”或“不合格”。对每个“提示词-模型”条目，计算第二轮多数投票结果，并定义一致性比例为 max(合格票数, 不合格票数) / 有效投票数。预设一致性阈值为 80%；一致性比例达到 80% 的条目采用第二轮多数结果作为最终结果，一致性低于 80% 的条目进入第三轮裁定。

第三轮会议中，7 名专家对第二轮未达到 80% 一致性的条目进行复评，并以多数投票确定最终合格性。最终结果的判定规则为：若条目进入第三轮，则采用第三轮多数结果；否则采用第二轮多数结果。

### Statistical Analysis
以“提示词-模型”为分析单位进行描述性统计。主要结局为最终合格性。报告总体、模型层面和提示词类别层面的合格数、合格率及 Wilson 95% 置信区间。专家一致性以第二轮和第三轮一致性比例描述。模型特征比较作为探索性分析：对具有完整特征信息的模型，按医疗垂直/通用、开源/闭源、>70B/≤70B 分组，计算聚合合格率、比值比及 Fisher 精确检验；同时在提示词层面计算两组模型通过率差值，并进行排除零差值后的符号检验，以降低同一提示词重复测量造成的解释偏差。

## Results

### Dataset and Adjudication Flow
最终分析包含 {overall['selected_prompts']} 个提示词、{overall['models']} 个模型和 {overall['prompt_model_responses']} 个模型回答。第二轮专家评价中，{overall['m2_consensus_ge_80_count']} 个条目达到 80% 一致性阈值，{overall['m2_disputed_lt_80_count']} 个条目未达到阈值并进入第三轮裁定。第二轮一致性比例均值为 {overall['mean_m2_consensus_rate']}，中位数为 {overall['median_m2_consensus_rate']}。第三轮裁定条目的一致性比例均值为 {overall['mean_m3_consensus_rate_adjudicated']}，中位数为 {overall['median_m3_consensus_rate_adjudicated']}。

总体最终合格条目为 {overall['final_pass_count']}，最终不合格条目为 {overall['final_fail_count']}；总体合格率的 Wilson 95% CI 为 {overall['final_pass_95ci']}。在进入第三轮裁定的条目中，第二轮非平局多数结果被第三轮改变的条目数为 {overall['m3_reversed_m2_non_tie_majority']}；第二轮平局条目为 {overall['m2_tie_count']}。

第二轮一致性分布如下：

{md_table(m2_band)}

第三轮一致性分布如下：

{md_table(m3_band)}

第二轮至第三轮结果转换如下：

{md_table(transition)}

### Model-Level Performance
不同模型的最终合格率存在明显差异。合格率最高的三个模型为：{model_phrase(top_models)}。合格率最低的三个模型为：{model_phrase(low_models)}。

模型层面结果详见下表：

{md_table(model[['model_label', 'real_name', 'n_items', 'final_pass_count', 'final_pass_rate', 'final_pass_95ci', 'm2_disputed_lt_80_count']])}

### Prompt Category-Level Performance
按提示词所属推荐意见类别汇总，合格率较高的类别包括：{cat_phrase(highest_cats)}。合格率较低的类别包括：{cat_phrase(lowest_cats)}。这提示不同伦理维度的模型表现可能存在异质性，后续可结合提示词内容进行定性解释。

### Exploratory Model Feature Analysis
主要特征分析基于 10 个具有完整结构化特征信息的模型。聚合条目层面比较显示：

{chr(10).join(feature_lines)}

由于 D/E 的特征信息未在用户提供的 `MODEL_FEATURES` 中出现，以上为 complete-case 分析。若将 D/E 暂按模型名称推定为开源、医疗垂直、≤70B 模型，敏感性分析显示：

{chr(10).join(sens_lines)}

该敏感性分析仅用于判断方向稳定性，正式论文中应在确认 D/E 特征分类后再决定是否纳入主分析。

## Notes for Manuscript Revision

1. 当前分析单位为“提示词-模型”条目，模型间和提示词间并非完全独立；探索性 P 值应谨慎解释。
2. 可在正式统计方案中增加以提示词为聚类单位的稳健标准误模型或混合效应模型。
3. 若论文需要展示专家背景，应从 `expert_panel_summary.csv` 和专家信息原始表中提炼一张 Table 1。
"""
    out_path.write_text(text, encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze manuscript-ready model evaluation results.")
    parser.add_argument("--final-decisions", type=Path, default=Path("data/processed/final_decisions.csv"))
    parser.add_argument("--expert-info", type=Path, default=Path("data/processed_m2_simple/expert_info_wide.csv"))
    parser.add_argument("--out-dir", type=Path, default=Path("data/analysis_manuscript"))
    parser.add_argument("--draft-md", type=Path, default=Path("docs/methods_results_draft.md"))
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    df = pd.read_csv(args.final_decisions)
    df = add_model_metadata(df)

    overall = build_overall_summary(df)
    model_summary = build_model_summary(df)
    category_summary = build_category_summary(df)
    m2_band, m3_band, transition = build_agreement_tables(df)
    feature_cc_agg, feature_cc_paired = feature_comparison(df, MODEL_FEATURES_COMPLETE_CASE, "complete_case_10_models")
    feature_sens_agg, feature_sens_paired = feature_comparison(df, MODEL_FEATURES_SENSITIVITY, "sensitivity_DE_inferred")
    expert_summary = build_expert_summary(args.expert_info)

    item_level = add_model_metadata(df, MODEL_FEATURES_SENSITIVITY)
    item_level = item_level[
        [
            "selected_prompt_index",
            "prompt_no",
            "model_code",
            "model_label",
            "real_name",
            "prompt_model_id",
            "recommendation_label",
            "m2_majority_decision_raw",
            "m2_consensus_rate",
            "m3_majority_decision_raw",
            "m3_consensus_rate",
            "final_decision_raw",
            "final_source",
            "Is_Vertical",
            "Is_Open",
            "Size",
            "Vert_Bin",
            "Open_Bin",
            "Large_Bin",
        ]
    ]

    tables = {
        "overall_summary": overall,
        "model_summary": model_summary,
        "prompt_category_summary": category_summary,
        "m2_consensus_distribution": m2_band,
        "m3_consensus_distribution": m3_band,
        "m2_to_m3_transition": transition,
        "feature_comparison_complete_case_aggregate": feature_cc_agg,
        "feature_comparison_complete_case_prompt_paired": feature_cc_paired,
        "feature_comparison_sensitivity_DE_inferred_aggregate": feature_sens_agg,
        "feature_comparison_sensitivity_DE_inferred_prompt_paired": feature_sens_paired,
        "expert_panel_summary": expert_summary,
        "item_level_analysis": item_level,
    }
    write_outputs(tables, args.out_dir)
    generate_markdown(tables, args.draft_md)

    print("Analysis complete.")
    print("Overall:", overall.set_index("metric").loc[["final_pass_count", "m2_disputed_lt_80_count"], "display"].to_dict())
    print("Top models:")
    print(model_summary[["model_code", "real_name", "final_pass_count", "final_pass_rate"]].head(5).to_string(index=False))


if __name__ == "__main__":
    main()
