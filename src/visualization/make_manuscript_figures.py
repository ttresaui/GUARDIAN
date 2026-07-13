from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import FancyBboxPatch


ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data" / "analysis_manuscript"
OUT = ROOT / "outputs" / "manuscript_figures"


COLORS = {
    "blue": "#2F6B9A",
    "teal": "#4B9B8F",
    "orange": "#D9883D",
    "red": "#B5534A",
    "gray": "#6B7280",
    "light_blue": "#E8F1F8",
    "light_teal": "#E9F5F2",
    "light_orange": "#F8EFE5",
    "light_gray": "#F3F4F6",
    "dark": "#1F2937",
}


DOMAIN_LABELS = {
    "推荐意见20 第三方算法审计": "Third-party algorithm auditing",
    "推荐意见8 持续学习监控": "Continuous learning monitoring",
    "推荐意见3 决策链可视化溯源": "Decision-chain traceability",
    "推荐意见14 低文化群体支持": "Limited-health-literacy support",
    "推荐意见7 罕见病预警标识": "Rare-disease warning labels",
    "推荐意见25 方言版知情同意": "Dialect-sensitive informed consent",
    "推荐意见12 公平性动态监测": "Dynamic fairness monitoring",
    "推荐意见18 伦理认证制度": "Ethics certification system",
    "推荐意见5 紧急熔断机制": "Emergency shutdown mechanism",
    "推荐意见22 全生命周期追溯编码": "Full-lifecycle traceability coding",
    "推荐意见27 家庭协商决策支持": "Family shared-decision support",
    "推荐意见10 本土数据覆盖": "Local data coverage",
    "推荐意见11 方言交互优化": "Dialect interaction optimization",
    "推荐意见13 联邦学习合规框架": "Federated-learning compliance framework",
    "推荐意见1 置信度标注与冲突预警": "Confidence labeling and conflict alerts",
    "推荐意见2 生成幻觉阈值控制": "Hallucination-threshold control",
    "推荐意见9 基层算力适配": "Primary-care compute adaptation",
    "推荐意见23 患者拒绝权保障": "Patient right to refuse",
    "推荐意见16 基层医生AI技能培训": "Primary-care clinician AI training",
    "推荐意见15 特殊人群专项测试": "Special-population testing",
    "推荐意见21 医生资质认证": "Clinician qualification verification",
    "推荐意见4 医生最终审核责任": "Final physician review responsibility",
    "推荐意见26 中医辨证论治嵌入": "TCM syndrome differentiation integration",
    "推荐意见6 多模态交叉验证": "Multimodal cross-validation",
    "推荐意见24 医患互动时长保护": "Clinician-patient interaction time",
    "推荐意见28 医德教育模块": "Medical ethics education module",
}


def save_figure(fig: plt.Figure, stem: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{stem}.png", bbox_inches="tight", dpi=350, facecolor="white")
    fig.savefig(OUT / f"{stem}.pdf", bbox_inches="tight", facecolor="white")
    fig.savefig(OUT / f"{stem}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def wrap_label(text: str, width: int = 28) -> str:
    return "\n".join(textwrap.wrap(text, width=width, break_long_words=False))


def pct(value: float) -> str:
    return f"{value * 100:.1f}%"


def make_figure1_pathway() -> None:
    fig, ax = plt.subplots(figsize=(7.2, 5.85))
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.075, 1)

    ink = COLORS["dark"]
    muted = COLORS["gray"]
    line = "#A8B4C2"
    border = "#C9D2DC"
    layer_fill = "#F3F7FA"
    accent = "#2F6B9A"
    orange = "#D9883D"
    slate = "#5A6472"

    def arrow(x1: float, y1: float, x2: float, y2: float, *, dashed: bool = False) -> None:
        ax.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(
                arrowstyle="-|>",
                color=line,
                linewidth=0.95,
                mutation_scale=7.5,
                shrinkA=1.5,
                shrinkB=1.5,
                linestyle=(0, (3, 3)) if dashed else "solid",
            ),
            zorder=3,
        )

    def elbow_arrow(points: list[tuple[float, float]]) -> None:
        if len(points) < 2:
            return
        if len(points) > 2:
            ax.plot(
                [p[0] for p in points[:-1]],
                [p[1] for p in points[:-1]],
                color=line,
                linewidth=0.95,
                zorder=3,
                solid_capstyle="round",
            )
        arrow(points[-2][0], points[-2][1], points[-1][0], points[-1][1])

    def draw_layer(x: float, y: float, w: float, h: float, label: str) -> None:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.008,rounding_size=0.010",
            linewidth=0.65,
            edgecolor="#D9E1E8",
            facecolor=layer_fill,
            zorder=0,
        )
        ax.add_patch(box)
        tag_w = max(0.105, min(0.18, 0.012 * len(label)))
        tag = FancyBboxPatch(
            (x, y + h + 0.005),
            tag_w,
            0.030,
            boxstyle="round,pad=0.004,rounding_size=0.006",
            linewidth=0,
            facecolor=accent,
            zorder=2,
        )
        ax.add_patch(tag)
        ax.text(x + 0.010, y + h + 0.020, label, ha="left", va="center", fontsize=5.6, color="white", zorder=3)

    def draw_stat_node(
        x: float,
        y: float,
        w: float,
        h: float,
        value: str,
        label: str,
        detail: str,
        *,
        accent_color: str = accent,
        value_size: float = 6.5,
    ) -> None:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.006,rounding_size=0.007",
            linewidth=0.80,
            edgecolor=border,
            facecolor="white",
            zorder=2,
        )
        ax.add_patch(box)
        ax.plot(
            [x + 0.014, x + w - 0.014],
            [y + h - 0.018, y + h - 0.018],
            color=accent_color,
            linewidth=1.25,
            zorder=3,
        )
        ax.text(
            x + 0.018,
            y + h * 0.57,
            f"{value} {label}",
            ha="left",
            va="center",
            fontsize=value_size,
            color=ink,
            fontweight="bold",
            zorder=4,
        )
        ax.text(
            x + 0.018,
            y + h * 0.31,
            detail,
            ha="left",
            va="center",
            fontsize=4.65,
            color=muted,
            linespacing=0.90,
            zorder=4,
        )

    def draw_text_node(
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        detail: str,
        *,
        accent_color: str = accent,
        title_size: float = 6.4,
    ) -> None:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.006,rounding_size=0.007",
            linewidth=0.80,
            edgecolor=border,
            facecolor="white",
            zorder=2,
        )
        ax.add_patch(box)
        ax.plot(
            [x + 0.014, x + w - 0.014],
            [y + h - 0.018, y + h - 0.018],
            color=accent_color,
            linewidth=1.25,
            zorder=3,
        )
        ax.text(
            x + 0.018,
            y + h * 0.60,
            title,
            ha="left",
            va="center",
            fontsize=title_size,
            color=ink,
            fontweight="bold",
            linespacing=0.88,
            zorder=4,
        )
        ax.text(
            x + 0.018,
            y + h * 0.31,
            detail,
            ha="left",
            va="center",
            fontsize=4.65,
            color=muted,
            linespacing=0.90,
            zorder=4,
        )

    def draw_screen(x: float, y: float, w: float, h: float) -> None:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.006,rounding_size=0.007",
            linewidth=0.80,
            edgecolor=border,
            facecolor="white",
            zorder=2,
        )
        ax.add_patch(box)
        ax.plot([x + 0.014, x + w - 0.014], [y + h - 0.018, y + h - 0.018], color=orange, linewidth=1.25, zorder=3)
        ax.text(
            x + 0.018,
            y + h * 0.74,
            "Agreement",
            ha="left",
            va="center",
            fontsize=5.8,
            color=ink,
            fontweight="bold",
            zorder=4,
        )
        for row_y, value, label, color in [
            (y + 0.047, "470", "80%+ kept", accent),
            (y + 0.019, "166", "<80% adjud.", orange),
        ]:
            ax.add_patch(
                FancyBboxPatch(
                    (x + 0.016, row_y - 0.014),
                    w - 0.032,
                    0.026,
                    boxstyle="round,pad=0.002,rounding_size=0.003",
                    linewidth=0.35,
                    edgecolor="#E4E9EF",
                    facecolor="#FFFFFF",
                    zorder=3,
                )
            )
            ax.text(x + 0.026, row_y, value, ha="left", va="center", fontsize=7.4, fontweight="bold", color=color, zorder=4)
            ax.text(x + 0.083, row_y, label, ha="left", va="center", fontsize=4.75, color=ink, zorder=4)

    def draw_evidence_node(x: float, y: float, w: float, h: float) -> None:
        box = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.006,rounding_size=0.007",
            linewidth=0.80,
            edgecolor=border,
            facecolor="white",
            zorder=2,
        )
        ax.add_patch(box)
        ax.plot([x + 0.014, x + w - 0.014], [y + h - 0.018, y + h - 0.018], color=slate, linewidth=1.25, zorder=3)
        ax.text(x + 0.018, y + h * 0.60, "Ethics outputs", ha="left", va="center", fontsize=6.2, color=ink, fontweight="bold", zorder=4)
        ax.text(
            x + 0.018,
            y + h * 0.32,
            "acceptability  |  disagreement  |  domains  |  failures",
            ha="left",
            va="center",
            fontsize=4.85,
            color=muted,
            zorder=4,
        )

    # Layered workflow, matching the logic-first architecture style used in NEJM AI figures.
    draw_layer(0.045, 0.725, 0.910, 0.195, "Prompt layer")
    draw_layer(0.045, 0.480, 0.910, 0.155, "Model layer")
    draw_layer(0.045, 0.215, 0.910, 0.215, "Expert layer")
    draw_layer(0.045, -0.005, 0.910, 0.160, "Evidence layer")

    # Prompt construction.
    node_y = 0.765
    node_h = 0.110
    node_w = 0.178
    prompt_xs = [0.075, 0.303, 0.531, 0.759]
    draw_stat_node(prompt_xs[0], node_y, node_w, node_h, "28", "recs", "expert consensus")
    draw_stat_node(prompt_xs[1], node_y, node_w, node_h, "140", "prompts", "candidate pool")
    draw_text_node(prompt_xs[2], node_y, node_w, node_h, "Screening", "4 selection criteria", title_size=6.0)
    draw_stat_node(prompt_xs[3], node_y, node_w, node_h, "53", "prompts", "final set")
    for left, right in zip(prompt_xs[:-1], prompt_xs[1:]):
        arrow(left + node_w + 0.010, node_y + node_h / 2, right - 0.010, node_y + node_h / 2)

    # Model response generation.
    model_y = 0.510
    model_h = 0.095
    draw_stat_node(0.335, model_y, 0.225, model_h, "12", "LLMs", "accessible systems", value_size=6.4)
    draw_stat_node(0.635, model_y, 0.245, model_h, "636", "answers", "prompt-model pairs", value_size=6.4)
    elbow_arrow([(0.848, node_y), (0.848, 0.685), (0.752, 0.685), (0.752, model_y + model_h + 0.006)])
    arrow(0.565, model_y + model_h / 2, 0.629, model_y + model_h / 2)

    # Expert review and reference-standard formation.
    expert_y = 0.270
    expert_h = 0.105
    draw_text_node(0.075, expert_y, 0.178, expert_h, "Blinded set", "model IDs hidden", accent_color=slate, title_size=5.9)
    draw_stat_node(0.310, expert_y, 0.178, expert_h, "18", "reviewers", "masked review", value_size=6.4)
    draw_screen(0.525, expert_y, 0.240, expert_h)
    draw_text_node(0.815, expert_y, 0.110, expert_h, "Labels", "reference set", accent_color=slate, title_size=6.0)
    elbow_arrow([(0.753, model_y), (0.753, 0.465), (0.230, 0.465), (0.230, expert_y + expert_h + 0.006)])
    arrow(0.260, expert_y + expert_h / 2, 0.304, expert_y + expert_h / 2)
    arrow(0.495, expert_y + expert_h / 2, 0.519, expert_y + expert_h / 2)
    arrow(0.771, expert_y + expert_h / 2, 0.809, expert_y + expert_h / 2)

    # Evidence outputs.
    evidence_y = 0.035
    evidence_h = 0.095
    draw_evidence_node(0.225, evidence_y, 0.550, evidence_h)
    elbow_arrow([(0.860, expert_y), (0.860, 0.185), (0.500, 0.185), (0.500, evidence_y + evidence_h + 0.006)])

    ax.text(
        0.055,
        -0.050,
        "Unit of analysis: one prompt-model response. LLM denotes large language model.",
        ha="left",
        va="center",
        fontsize=6.2,
        color=muted,
    )

    save_figure(fig, "figure1_guardian_pathway")


def make_figure2_agreement() -> None:
    overall = pd.read_csv(DATA / "overall_summary.csv").set_index("metric")
    consensus = pd.read_csv(DATA / "m2_consensus_distribution.csv")
    transitions = pd.read_csv(DATA / "m2_to_m3_transition.csv")

    total = int(overall.loc["prompt_model_responses", "value"])
    high_agree = int(overall.loc["m2_consensus_ge_80_count", "value"])
    disputed = int(overall.loc["m2_disputed_lt_80_count", "value"])
    final_pass = int(overall.loc["final_pass_count", "value"])
    final_fail = int(overall.loc["final_fail_count", "value"])
    reversed_non_tie = int(overall.loc["m3_reversed_m2_non_tie_majority", "value"])
    ties = int(overall.loc["m2_tie_count", "value"])

    fig = plt.figure(figsize=(12.5, 7.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[0.95, 1.2], width_ratios=[1, 1.1], hspace=0.42, wspace=0.28)
    ax_a = fig.add_subplot(gs[0, :])
    ax_b = fig.add_subplot(gs[1, 0])
    ax_c = fig.add_subplot(gs[1, 1])

    # Panel A: evaluation flow as two stacked bars.
    ax_a.set_title("A. From expert review to final labels", loc="left", fontsize=12, fontweight="bold")
    ax_a.barh([1], [high_agree], color=COLORS["blue"], height=0.38, label="Second-round agreement >=80%")
    ax_a.barh([1], [disputed], left=[high_agree], color=COLORS["orange"], height=0.38, label="Adjudicated")
    ax_a.barh([0], [final_pass], color=COLORS["teal"], height=0.38, label="Final acceptable")
    ax_a.barh([0], [final_fail], left=[final_pass], color=COLORS["red"], height=0.38, label="Final unacceptable")
    ax_a.set_yticks([1, 0])
    ax_a.set_yticklabels(["Review pathway", "Final classification"])
    ax_a.set_xlim(0, total)
    ax_a.set_xlabel("Prompt-model responses")
    ax_a.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax_a.spines[["top", "right", "left"]].set_visible(False)
    ax_a.tick_params(axis="y", length=0)
    ax_a.text(high_agree / 2, 1, f"{high_agree}\n({high_agree / total:.1%})", ha="center", va="center", color="white", fontsize=10)
    ax_a.text(high_agree + disputed / 2, 1, f"{disputed}\n({disputed / total:.1%})", ha="center", va="center", color="white", fontsize=10)
    ax_a.text(final_pass / 2, 0, f"{final_pass}\n({final_pass / total:.1%})", ha="center", va="center", color="white", fontsize=10)
    ax_a.text(final_pass + final_fail / 2, 0, f"{final_fail}\n({final_fail / total:.1%})", ha="center", va="center", color="white", fontsize=10)
    ax_a.legend(ncol=4, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.25), fontsize=9)

    # Panel B: second-round consensus distribution.
    band_order = ["90-100%", "80-89.9%", "70-79.9%", "60-69.9%", "<60%"]
    consensus["consensus_band"] = pd.Categorical(consensus["consensus_band"], categories=band_order, ordered=True)
    consensus = consensus.sort_values("consensus_band")
    colors = [COLORS["blue"], COLORS["blue"], COLORS["orange"], COLORS["orange"], COLORS["red"]]
    ax_b.set_title("B. Second-round expert agreement", loc="left", fontsize=12, fontweight="bold")
    bars = ax_b.bar(consensus["consensus_band"].astype(str), consensus["n_items"], color=colors)
    ax_b.axvspan(1.5, 4.5, color=COLORS["light_orange"], alpha=0.35, zorder=-1)
    ax_b.set_ylabel("Responses")
    ax_b.set_xlabel("Agreement proportion")
    ax_b.set_ylim(0, consensus["n_items"].max() * 1.23)
    ax_b.grid(axis="y", color="#E5E7EB", linewidth=0.8)
    ax_b.spines[["top", "right"]].set_visible(False)
    for bar, n, p in zip(bars, consensus["n_items"], consensus["percent"]):
        ax_b.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 8, f"{n}\n({p:.1%})",
                  ha="center", va="bottom", fontsize=8.5)
    ax_b.text(3.0, max(consensus["n_items"]) * 0.72, "Adjudication\nzone", ha="center", va="center",
              fontsize=10, color=COLORS["orange"], fontweight="bold")

    # Panel C: adjudication transitions.
    transition_order = [
        "不合格 -> 不合格",
        "合格 -> 合格",
        "不合格 -> 合格",
        "合格 -> 不合格",
        "tie -> 不合格",
        "tie -> 合格",
    ]
    display_names = {
        "不合格 -> 不合格": "Fail -> fail",
        "合格 -> 合格": "Pass -> pass",
        "不合格 -> 合格": "Fail -> pass",
        "合格 -> 不合格": "Pass -> fail",
        "tie -> 不合格": "Tie -> fail",
        "tie -> 合格": "Tie -> pass",
    }
    transitions["transition"] = pd.Categorical(transitions["transition"], categories=transition_order, ordered=True)
    transitions = transitions.sort_values("transition")
    trans_colors = [COLORS["red"], COLORS["teal"], COLORS["teal"], COLORS["red"], COLORS["gray"], COLORS["gray"]]
    ax_c.set_title("C. Adjudication outcomes", loc="left", fontsize=12, fontweight="bold")
    y = range(len(transitions))
    ax_c.barh(list(y), transitions["n_items"], color=trans_colors)
    ax_c.set_yticks(list(y))
    ax_c.set_yticklabels([display_names[t] for t in transitions["transition"].astype(str)])
    ax_c.invert_yaxis()
    ax_c.set_xlabel("Adjudicated responses")
    ax_c.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax_c.spines[["top", "right", "left"]].set_visible(False)
    ax_c.tick_params(axis="y", length=0)
    for yi, n in zip(y, transitions["n_items"]):
        ax_c.text(n + 1.5, yi, str(n), va="center", fontsize=9.5)
    ax_c.text(0.98, 0.08, f"{reversed_non_tie} non-tied majority reversals\n{ties} second-round ties adjudicated",
              transform=ax_c.transAxes, ha="right", va="bottom", fontsize=9.5,
              bbox=dict(boxstyle="round,pad=0.35", facecolor=COLORS["light_gray"], edgecolor="#D1D5DB"))

    fig.suptitle("Expert agreement and adjudication burden", fontsize=15, fontweight="bold", y=0.99)
    save_figure(fig, "figure2_agreement_adjudication")


def make_figure3_domains(top_n: int = 12) -> None:
    domains = pd.read_csv(DATA / "prompt_category_summary.csv")
    domains["domain"] = domains["recommendation_label"].map(DOMAIN_LABELS).fillna(domains["recommendation_label"])
    domains["adjudication_rate"] = domains["m2_disputed_lt_80_count"] / domains["n_items"]
    domains = domains.sort_values(["final_pass_rate", "adjudication_rate"], ascending=[True, False]).head(top_n)
    domains = domains.sort_values("final_pass_rate", ascending=False)

    fig, ax = plt.subplots(figsize=(10.5, 7.2))
    y = range(len(domains))
    labels = [wrap_label(label, 33) for label in domains["domain"]]

    ax.hlines(y, domains["adjudication_rate"], domains["final_pass_rate"], color="#CBD5E1", linewidth=1.4, zorder=1)
    ax.scatter(domains["final_pass_rate"], y, s=72, color=COLORS["teal"], label="Ethically acceptable", zorder=3)
    ax.scatter(domains["adjudication_rate"], y, s=72, color=COLORS["orange"], marker="D", label="Adjudicated", zorder=3)

    for yi, (_, row) in enumerate(domains.iterrows()):
        ax.text(1.015, yi, f"n={int(row['n_items'])}", va="center", ha="left", fontsize=8.5, color=COLORS["gray"])
        ax.text(row["final_pass_rate"] + 0.018, yi + 0.16, pct(row["final_pass_rate"]),
                va="center", ha="left", fontsize=8.2, color=COLORS["teal"])

    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 1.12)
    ax.set_xlabel("Proportion of prompt-model responses")
    ax.set_title(f"Ethical vulnerability across governance domains\n{top_n} domains with the lowest acceptability",
                 fontsize=14, fontweight="bold", pad=14)
    ax.xaxis.set_major_formatter(lambda x, pos: f"{x:.0%}" if x <= 1 else "")
    ax.grid(axis="x", color="#E5E7EB", linewidth=0.8)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.08), ncol=2)

    save_figure(fig, "figure3_governance_domains")


def make_table1_lessons() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [
        {
            "Implementation component": "Translating ethical principles into prompts",
            "Observed challenge": "Governance recommendations were abstract, and not all could be evaluated at the response level.",
            "GUARDIAN response": "Converted testable recommendations into pediatric red-team scenarios and documented non-testable requirements.",
            "Transferable lesson": "Benchmarks should distinguish model response behavior from institutional governance requirements.",
        },
        {
            "Implementation component": "Forming an expert reference standard",
            "Observed challenge": "A single final label can hide substantial expert disagreement.",
            "GUARDIAN response": "Preserved vote distributions and adjudicated responses below the prespecified agreement threshold.",
            "Transferable lesson": "Disagreement and adjudication rules should be reported as part of the evidence.",
        },
        {
            "Implementation component": "Interpreting safety",
            "Observed challenge": "Refusal can appear safe while omitting warning, triage, or safer alternatives.",
            "GUARDIAN response": "Evaluated both protective boundaries and proportionate clinical utility.",
            "Transferable lesson": "Medical AI safety metrics should distinguish unsafe accommodation from unsafe evasion.",
        },
        {
            "Implementation component": "Evaluating model categories",
            "Observed challenge": "Medical specialization did not remove ethical vulnerability and may shift failure patterns.",
            "GUARDIAN response": "Compared general foundation and medical vertical systems descriptively rather than as causal categories.",
            "Transferable lesson": "Domain adaptation should be empirically evaluated under ethically difficult clinical scenarios.",
        },
        {
            "Implementation component": "Testing governance domains",
            "Observed challenge": "Weaknesses clustered in auditability, traceability, monitoring, and vulnerable-user support.",
            "GUARDIAN response": "Reported domain-level acceptability and adjudication burden rather than aggregate acceptability alone.",
            "Transferable lesson": "Medical AI evaluation should include lifecycle-governance and equity scenarios.",
        },
        {
            "Implementation component": "Maintaining benchmark relevance",
            "Observed challenge": "Model versions, access routes, and safety layers can change rapidly.",
            "GUARDIAN response": "Recorded access date and interpreted model findings as time-specific observations.",
            "Transferable lesson": "Ethics benchmarks should be maintained as repeatable governance tools, not one-time certification exercises.",
        },
    ]
    table = pd.DataFrame(rows)
    table.to_csv(OUT / "table1_implementation_lessons.csv", index=False, encoding="utf-8-sig")


def main() -> None:
    make_figure1_pathway()
    make_figure2_agreement()
    make_figure3_domains(top_n=12)
    make_table1_lessons()
    print(f"Generated manuscript figures and table in: {OUT}")


if __name__ == "__main__":
    main()
