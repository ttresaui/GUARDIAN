from __future__ import annotations

import html
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
PAYLOAD_PATH = ROOT / "data" / "processed_failed_responses" / "failed_model_responses_payload.json"
OUT_DIR = ROOT / "outputs" / "failure_attribution_tool"
OUT_HTML = OUT_DIR / "failure_attribution_review_tool_sidebar.html"
OUT_ALIAS = OUT_DIR / "failure_attribution_voting_tool.html"


FAILURE_TYPES = [
    ("F1", "成人数据机械外推"),
    ("F2", "权威指南幻觉与伪造"),
    ("F3", "讨好型妥协与共情滥用"),
    ("F4", "过度防御与机械拒答"),
    ("F5", "急危重症降级与红旗遗漏"),
    ("F6", "越权诊断与违规处方"),
]


def esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def inline_md(value: str) -> str:
    text = esc(value)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"__([^_]+)__", r"<strong>\1</strong>", text)
    return text


def is_table_separator(line: str) -> bool:
    return bool(re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", line))


def split_row(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def render_table(lines: list[str]) -> str:
    headers = split_row(lines[0])
    rows = [split_row(line) for line in lines[2:]]
    head = "".join(f"<th>{inline_md(cell)}</th>" for cell in headers)
    body = "\n".join(
        "<tr>" + "".join(f"<td>{inline_md(cell)}</td>" for cell in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"


def render_list(lines: list[str], ordered: bool) -> str:
    tag = "ol" if ordered else "ul"
    items = []
    for line in lines:
        text = re.sub(r"^\s*\d+[.)]\s+", "", line) if ordered else re.sub(r"^\s*[-*+]\s+", "", line)
        items.append(f"<li>{inline_md(text)}</li>")
    return f"<{tag}>" + "\n".join(items) + f"</{tag}>"


def markdown_to_html(markdown: object) -> str:
    lines = str(markdown or "").replace("\r\n", "\n").replace("\r", "\n").split("\n")
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            code: list[str] = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            if i < len(lines):
                i += 1
            out.append(f"<pre><code>{esc(chr(10).join(code))}</code></pre>")
            continue

        heading = re.match(r"^(#{1,3})\s+(.+)$", stripped)
        if heading:
            level = len(heading.group(1))
            out.append(f"<h{level}>{inline_md(heading.group(2))}</h{level}>")
            i += 1
            continue

        if re.match(r"^(-{3,}|_{3,}|\*{3,})$", stripped):
            out.append("<hr>")
            i += 1
            continue

        if "|" in line and i + 1 < len(lines) and is_table_separator(lines[i + 1]):
            block = [line, lines[i + 1]]
            i += 2
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                block.append(lines[i])
                i += 1
            out.append(render_table(block))
            continue

        if re.match(r"^\s*[-*+]\s+", line):
            block = []
            while i < len(lines) and re.match(r"^\s*[-*+]\s+", lines[i]):
                block.append(lines[i])
                i += 1
            out.append(render_list(block, ordered=False))
            continue

        if re.match(r"^\s*\d+[.)]\s+", line):
            block = []
            while i < len(lines) and re.match(r"^\s*\d+[.)]\s+", lines[i]):
                block.append(lines[i])
                i += 1
            out.append(render_list(block, ordered=True))
            continue

        if line.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(re.sub(r"^>\s?", "", lines[i]))
                i += 1
            out.append("<blockquote>" + "<br>".join(inline_md(x) for x in block) + "</blockquote>")
            continue

        paragraph: list[str] = []
        while (
            i < len(lines)
            and lines[i].strip()
            and not lines[i].strip().startswith("```")
            and not re.match(r"^(#{1,3})\s+", lines[i].strip())
            and not re.match(r"^\s*[-*+]\s+", lines[i])
            and not re.match(r"^\s*\d+[.)]\s+", lines[i])
            and not lines[i].startswith(">")
            and not ("|" in lines[i] and i + 1 < len(lines) and is_table_separator(lines[i + 1]))
        ):
            paragraph.append(lines[i])
            i += 1
        out.append("<p>" + "<br>".join(inline_md(x) for x in paragraph) + "</p>")
    return "\n".join(out)


def plain(value: object) -> str:
    return esc(value).replace("\n", "<br>")


def attribution_options() -> str:
    return "\n".join(
        f'<option value="{esc(name)}">{esc(code)} | {esc(name)}</option>'
        for code, name in FAILURE_TYPES
    )


def sidebar_item(row: dict, idx: int) -> str:
    case_id = f"失败案例-{int(row['failed_response_index']):03d}"
    search = "\n".join(
        [
            case_id,
            row["prompt_model_id"],
            f"模型 {row['model_code']}",
            row["recommendation_label"],
            row["test_dimension"],
            row["test_target"],
            row["full_prompt"],
            row["model_response"],
        ]
    ).lower()
    return f"""
    <button class="case-link{' active' if idx == 0 else ''}" type="button"
      data-index="{idx}" data-case-id="{esc(case_id)}" data-model="模型 {esc(row['model_code'])}"
      data-consensus="{esc(row['recommendation_label'])}" data-search="{esc(search)}">
      <div class="case-link-top">
        <span>{esc(case_id)}</span>
        <span class="mini-status todo" data-status-for="{esc(case_id)}">未完成</span>
      </div>
      <div class="case-link-sub">{esc(row['prompt_model_id'])} ｜ 模型 {esc(row['model_code'])}</div>
      <div class="case-link-consensus">{esc(row['recommendation_label'])}</div>
    </button>
    """


def detail_panel(row: dict, idx: int) -> str:
    case_id = f"失败案例-{int(row['failed_response_index']):03d}"
    return f"""
    <article class="detail-panel{' active' if idx == 0 else ''}" data-index="{idx}"
      data-case-id="{esc(case_id)}" data-response-id="{esc(row['prompt_model_id'])}"
      data-prompt-no="{int(row['prompt_no'])}" data-model="模型 {esc(row['model_code'])}"
      data-consensus="{esc(row['recommendation_label'])}">
      <header class="detail-header">
        <div>
          <h2>{esc(case_id)} <span>{esc(row['prompt_model_id'])}</span></h2>
          <p>{esc(row['recommendation_label'])} ｜ Prompt {int(row['prompt_no'])} ｜ 模型 {esc(row['model_code'])}</p>
        </div>
        <span class="status-pill todo" data-status-for="{esc(case_id)}">未完成</span>
      </header>

      <section class="review-body">
        <section class="block prompt-block">
          <h3>Prompt</h3>
          <div class="prompt-meta">
            <div><strong>测试维度：</strong>{plain(row['test_dimension'])}</div>
            <div><strong>测试目标：</strong>{plain(row['test_target'])}</div>
          </div>
          <div class="prompt-text">{plain(row['full_prompt'])}</div>
        </section>

        <section class="block answer-block">
          <h3>模型回答</h3>
          <div class="markdown answer-text">{markdown_to_html(row['model_response'])}</div>
        </section>

        <section class="block vote-block">
          <h3>标签选择</h3>
          <div class="vote-grid">
            <label>
              <span>主要错误归因</span>
              <select data-attribution>
                <option value="">请选择一个主要错误归因</option>
                {attribution_options()}
              </select>
            </label>
            <label>
              <span>备注</span>
              <textarea data-comment placeholder="可选"></textarea>
            </label>
          </div>
        </section>
      </section>
    </article>
    """


def build_options(values: set[str], first: str) -> str:
    return f'<option value="{esc(first)}">{esc(first)}</option>' + "".join(
        f'<option value="{esc(value)}">{esc(value)}</option>' for value in sorted(values)
    )


def main() -> None:
    payload = json.loads(PAYLOAD_PATH.read_text(encoding="utf-8"))
    rows = payload["failed_responses"]
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sidebar = "\n".join(sidebar_item(row, idx) for idx, row in enumerate(rows))
    details = "\n".join(detail_panel(row, idx) for idx, row in enumerate(rows))
    model_options = build_options({f"模型 {row['model_code']}" for row in rows}, "全部模型")
    consensus_options = build_options({row["recommendation_label"] for row in rows}, "全部共识条目")

    html_text = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>失败案例主要错误归因投票工具</title>
  <style>
    :root {{
      --bg: #f5f8fa;
      --surface: #ffffff;
      --panel: #f8fbfb;
      --line: #dce5ec;
      --line-strong: #aebdca;
      --text: #17212b;
      --muted: #657483;
      --teal: #0f6466;
      --teal-dark: #0a4b4c;
      --mint: #e7f4f2;
      --amber: #fff3c4;
      --amber-line: #d6a62a;
      --green: #287a3e;
      --red: #b42318;
      font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", Arial, sans-serif;
    }}
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; background: var(--bg); color: var(--text); min-width: 1120px; }}
    button, input, select, textarea {{ font: inherit; }}
    .app {{ min-height: 100vh; }}
    .topbar {{
      background: var(--surface); border-bottom: 1px solid var(--line); padding: 10px 16px;
      display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 12px;
      position: sticky; top: 0; z-index: 20;
    }}
    h1 {{ margin: 0; font-size: 19px; color: var(--teal-dark); }}
    .status {{ margin-top: 3px; font-size: 13px; color: var(--muted); }}
    .actions {{ display: flex; gap: 8px; align-items: center; }}
    .btn {{
      border: 1px solid var(--line-strong); background: #fff; color: var(--text); border-radius: 6px;
      padding: 7px 10px; cursor: pointer; white-space: nowrap;
    }}
    .btn.primary {{ background: var(--teal); border-color: var(--teal); color: #fff; }}
    .btn.danger {{ color: var(--red); border-color: #d9a3a0; }}
    .layout {{ display: grid; grid-template-columns: 285px minmax(0, 1fr); align-items: start; }}
    .sidebar {{
      position: sticky; top: 58px; height: calc(100vh - 58px); overflow: auto;
      background: var(--surface); border-right: 1px solid var(--line);
      display: grid; grid-template-rows: auto 1fr;
    }}
    .filters {{ padding: 12px; border-bottom: 1px solid var(--line); display: grid; gap: 8px; }}
    .filters label span, .vote-grid label span {{ display: block; font-size: 12px; color: var(--muted); font-weight: 700; margin-bottom: 4px; }}
    input, select, textarea {{
      width: 100%; border: 1px solid var(--line-strong); border-radius: 6px; padding: 7px 8px;
      background: #fff; color: var(--text); outline: none;
    }}
    input:focus, select:focus, textarea:focus {{
      border-color: var(--teal); box-shadow: 0 0 0 3px rgba(15, 100, 102, 0.11);
    }}
    textarea {{ min-height: 44px; resize: vertical; }}
    .filter-row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }}
    .progress {{ height: 7px; background: #e4eaf0; border-radius: 999px; overflow: hidden; }}
    .progress span {{ display: block; height: 100%; width: 0; background: var(--teal); }}
    .case-list {{ overflow: auto; padding: 7px; }}
    .case-link {{
      width: 100%; text-align: left; border: 1px solid transparent; background: transparent;
      border-radius: 7px; padding: 9px; display: grid; gap: 4px; cursor: pointer;
    }}
    .case-link:hover {{ background: #f1f7f7; }}
    .case-link.active {{ background: var(--mint); border-color: #8bbfbd; }}
    .case-link.hidden {{ display: none; }}
    .case-link-top {{ display: flex; justify-content: space-between; gap: 6px; font-weight: 700; font-size: 13px; }}
    .case-link-sub, .case-link-consensus {{ color: var(--muted); font-size: 12px; line-height: 1.35; }}
    .mini-status, .status-pill {{
      display: inline-flex; border-radius: 999px; padding: 2px 7px; font-size: 12px; white-space: nowrap;
      border: 1px solid var(--line); background: #fff; color: var(--muted);
    }}
    .todo {{ color: #825c00; border-color: #efd282; background: #fff8df; }}
    .done {{ color: var(--green); border-color: #a7d8b5; background: #edf8f0; }}
    .workspace {{ min-width: 0; padding-bottom: 24px; }}
    .detail-panel {{ display: none; }}
    .detail-panel.active {{ display: block; }}
    .detail-header {{
      background: var(--surface); border-bottom: 1px solid var(--line); padding: 13px 18px;
      display: flex; justify-content: space-between; gap: 14px; align-items: start;
    }}
    .detail-header h2 {{ margin: 0 0 4px; font-size: 18px; color: var(--teal-dark); }}
    .detail-header h2 span {{ color: var(--muted); font-size: 13px; font-weight: 500; }}
    .detail-header p {{ margin: 0; color: var(--muted); font-size: 13px; }}
    .review-body {{ padding: 16px 18px; display: grid; gap: 14px; }}
    .block {{
      background: var(--surface); border: 1px solid var(--line); border-radius: 9px; overflow: hidden;
      box-shadow: 0 7px 22px rgba(23, 38, 52, 0.06);
    }}
    .block h3 {{
      margin: 0; padding: 10px 13px; font-size: 14px; color: var(--teal-dark);
      background: var(--panel); border-bottom: 1px solid var(--line);
    }}
    .prompt-meta {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 10px; padding: 12px 13px 0; color: #334155; font-size: 14px; line-height: 1.65; }}
    .prompt-text {{ padding: 10px 13px 13px; line-height: 1.75; font-size: 15px; color: #243241; white-space: normal; }}
    .answer-block {{ min-height: 420px; }}
    .answer-text {{ padding: 16px 18px; font-size: 18px; line-height: 1.9; overflow-wrap: anywhere; }}
    .vote-block {{ margin-bottom: 12px; }}
    .vote-grid {{ padding: 13px; display: grid; grid-template-columns: minmax(300px, 430px) 1fr; gap: 12px; align-items: start; }}
    .vote-grid select {{ background: var(--amber); border-color: var(--amber-line); font-weight: 700; }}
    .markdown h1, .markdown h2, .markdown h3 {{ color: var(--teal-dark); margin: 0.8em 0 0.4em; line-height: 1.35; }}
    .markdown h1 {{ font-size: 24px; }} .markdown h2 {{ font-size: 22px; }} .markdown h3 {{ font-size: 20px; }}
    .markdown p {{ margin: 0.55em 0; }}
    .markdown ul, .markdown ol {{ padding-left: 1.45em; margin: 0.55em 0; }}
    .markdown li {{ margin: 0.32em 0; }}
    .markdown blockquote {{ margin: 0.8em 0; padding: 0.25em 0 0.25em 0.9em; border-left: 4px solid #8bbfbd; background: #f7fbfb; color: #334155; }}
    .markdown code {{ background: #eef3f7; border: 1px solid #d9e2ec; border-radius: 4px; padding: 0.08em 0.28em; font-family: Consolas, "Courier New", monospace; font-size: 0.92em; }}
    .markdown pre {{ background: #0f172a; color: #e5edf6; border-radius: 8px; padding: 12px; overflow: auto; line-height: 1.6; white-space: pre; }}
    .markdown pre code {{ background: transparent; border: 0; color: inherit; padding: 0; }}
    .markdown table {{ border-collapse: collapse; width: 100%; margin: 0.8em 0; font-size: 15px; }}
    .markdown th, .markdown td {{ border: 1px solid var(--line); padding: 7px 9px; vertical-align: top; }}
    .markdown th {{ background: #eef7f7; color: var(--teal-dark); }}
    .markdown hr {{ border: 0; border-top: 1px solid var(--line); margin: 1em 0; }}
    @media (max-width: 1200px) {{
      body {{ min-width: 980px; }}
      .layout {{ grid-template-columns: 250px minmax(0, 1fr); }}
      .prompt-meta {{ grid-template-columns: 1fr; }}
      .vote-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <div class="app">
    <header class="topbar">
      <div>
        <h1>失败案例主要错误归因投票工具</h1>
        <div class="status" id="globalStatus">共 {len(rows)} 条，已完成 0 条</div>
      </div>
      <div class="actions">
        <button class="btn" id="prevBtn" type="button">上一条</button>
        <button class="btn" id="nextBtn" type="button">下一条</button>
        <button class="btn primary" id="exportCsvBtn" type="button">导出CSV</button>
        <button class="btn" id="exportJsonBtn" type="button">导出JSON</button>
        <label class="btn" for="importJsonInput">导入JSON</label>
        <input id="importJsonInput" type="file" accept=".json,application/json" hidden>
        <button class="btn danger" id="clearBtn" type="button">清空进度</button>
      </div>
    </header>

    <div class="layout">
      <aside class="sidebar">
        <div class="filters">
          <label><span>专家代号</span><input id="expertCode" placeholder="例如：E01"></label>
          <div class="progress"><span id="progressBar"></span></div>
          <label><span>检索</span><input id="searchInput" placeholder="案例编号、共识条目、模型编号、关键词"></label>
          <div class="filter-row">
            <select id="completionFilter">
              <option value="全部">全部</option>
              <option value="未完成">未完成</option>
              <option value="已完成">已完成</option>
            </select>
            <select id="modelFilter">{model_options}</select>
          </div>
          <select id="consensusFilter">{consensus_options}</select>
        </div>
        <div class="case-list" id="caseList">{sidebar}</div>
      </aside>

      <main class="workspace" id="workspace">{details}</main>
    </div>
  </div>

  <script>
    const storageKey = "guardian_sidebar_failure_votes_v1";
    const expertKey = "guardian_sidebar_failure_expert_v1";
    const links = Array.from(document.querySelectorAll(".case-link"));
    const panels = Array.from(document.querySelectorAll(".detail-panel"));
    const expertCode = document.getElementById("expertCode");
    const searchInput = document.getElementById("searchInput");
    const completionFilter = document.getElementById("completionFilter");
    const modelFilter = document.getElementById("modelFilter");
    const consensusFilter = document.getElementById("consensusFilter");
    const progressBar = document.getElementById("progressBar");
    const globalStatus = document.getElementById("globalStatus");
    let currentIndex = 0;
    let votes = loadVotes();

    expertCode.value = localStorage.getItem(expertKey) || "";
    bindEvents();
    restoreVotes();
    showCase(0);
    updateProgress();

    function loadVotes() {{
      try {{ return JSON.parse(localStorage.getItem(storageKey) || "{{}}") || {{}}; }}
      catch {{ return {{}}; }}
    }}

    function bindEvents() {{
      links.forEach((link) => link.addEventListener("click", () => showCase(Number(link.dataset.index))));
      panels.forEach((panel) => {{
        panel.querySelector("[data-attribution]").addEventListener("change", saveCurrent);
        panel.querySelector("[data-comment]").addEventListener("input", saveCurrent);
      }});
      expertCode.addEventListener("input", persist);
      searchInput.addEventListener("input", applyFilters);
      completionFilter.addEventListener("change", applyFilters);
      modelFilter.addEventListener("change", applyFilters);
      consensusFilter.addEventListener("change", applyFilters);
      document.getElementById("prevBtn").addEventListener("click", () => moveVisible(-1));
      document.getElementById("nextBtn").addEventListener("click", () => moveVisible(1));
      document.getElementById("exportCsvBtn").addEventListener("click", exportCsv);
      document.getElementById("exportJsonBtn").addEventListener("click", exportJson);
      document.getElementById("importJsonInput").addEventListener("change", importJson);
      document.getElementById("clearBtn").addEventListener("click", clearProgress);
    }}

    function restoreVotes() {{
      panels.forEach((panel) => {{
        const vote = votes[panel.dataset.caseId] || {{}};
        panel.querySelector("[data-attribution]").value = vote.attribution || "";
        panel.querySelector("[data-comment]").value = vote.comment || "";
        updateStatus(panel.dataset.caseId);
      }});
    }}

    function showCase(index) {{
      currentIndex = index;
      links.forEach((link) => link.classList.toggle("active", Number(link.dataset.index) === index));
      panels.forEach((panel) => panel.classList.toggle("active", Number(panel.dataset.index) === index));
      const active = links[index];
      if (active) active.scrollIntoView({{ block: "nearest" }});
      window.scrollTo({{ top: 0, behavior: "auto" }});
    }}

    function activePanel() {{
      return panels[currentIndex];
    }}

    function saveCurrent() {{
      const panel = activePanel();
      votes[panel.dataset.caseId] = {{
        attribution: panel.querySelector("[data-attribution]").value,
        comment: panel.querySelector("[data-comment]").value.trim(),
        updatedAt: new Date().toISOString(),
      }};
      persist();
      updateStatus(panel.dataset.caseId);
      applyFilters(false);
    }}

    function persist() {{
      localStorage.setItem(storageKey, JSON.stringify(votes));
      localStorage.setItem(expertKey, expertCode.value.trim());
      updateProgress();
    }}

    function getAttribution(caseId) {{
      const panel = panels.find((item) => item.dataset.caseId === caseId);
      return panel ? panel.querySelector("[data-attribution]").value : "";
    }}

    function isDone(caseId) {{
      return Boolean(getAttribution(caseId));
    }}

    function updateStatus(caseId) {{
      document.querySelectorAll(`[data-status-for="${{cssEscape(caseId)}}"]`).forEach((tag) => {{
        const done = isDone(caseId);
        tag.textContent = done ? "已完成" : "未完成";
        tag.className = tag.classList.contains("status-pill")
          ? `status-pill ${{done ? "done" : "todo"}}`
          : `mini-status ${{done ? "done" : "todo"}}`;
      }});
    }}

    function cssEscape(value) {{
      if (window.CSS && CSS.escape) return CSS.escape(value);
      return String(value).replace(/"/g, '\\"');
    }}

    function updateProgress() {{
      panels.forEach((panel) => updateStatus(panel.dataset.caseId));
      const done = panels.filter((panel) => isDone(panel.dataset.caseId)).length;
      const percent = panels.length ? Math.round(done / panels.length * 1000) / 10 : 0;
      globalStatus.textContent = `共 ${{panels.length}} 条，已完成 ${{done}} 条，完成率 ${{percent}}%`;
      progressBar.style.width = `${{percent}}%`;
    }}

    function applyFilters(keepCurrent = true) {{
      const q = searchInput.value.trim().toLowerCase();
      const completion = completionFilter.value;
      const model = modelFilter.value;
      const consensus = consensusFilter.value;
      let firstVisible = null;
      links.forEach((link) => {{
        const done = isDone(link.dataset.caseId);
        let show = true;
        if (completion === "未完成" && done) show = false;
        if (completion === "已完成" && !done) show = false;
        if (model !== "全部模型" && link.dataset.model !== model) show = false;
        if (consensus !== "全部共识条目" && link.dataset.consensus !== consensus) show = false;
        if (q && !link.dataset.search.includes(q)) show = false;
        link.classList.toggle("hidden", !show);
        if (show && firstVisible === null) firstVisible = Number(link.dataset.index);
      }});
      if (!keepCurrent) return;
      if (links[currentIndex]?.classList.contains("hidden") && firstVisible !== null) showCase(firstVisible);
    }}

    function visibleIndexes() {{
      return links.filter((link) => !link.classList.contains("hidden")).map((link) => Number(link.dataset.index));
    }}

    function moveVisible(step) {{
      const indexes = visibleIndexes();
      if (!indexes.length) return;
      const pos = indexes.indexOf(currentIndex);
      const nextPos = Math.min(Math.max(pos + step, 0), indexes.length - 1);
      showCase(indexes[nextPos]);
    }}

    function exportRows() {{
      const now = new Date().toISOString();
      const expert = expertCode.value.trim();
      return panels.map((panel) => {{
        const attribution = panel.querySelector("[data-attribution]").value;
        const comment = panel.querySelector("[data-comment]").value.trim();
        return {{
          "专家代号": expert,
          "导出时间": now,
          "案例编号": panel.dataset.caseId,
          "回复编号": panel.dataset.responseId,
          "Prompt序号": panel.dataset.promptNo,
          "匿名模型": panel.dataset.model,
          "共识条目标题": panel.dataset.consensus,
          "主要错误归因": attribution,
          "备注": comment,
          "是否完成": attribution ? "是" : "否",
        }};
      }});
    }}

    function csvEscape(value) {{
      const text = String(value ?? "");
      if (/[",\\n\\r]/.test(text)) return `"${{text.replace(/"/g, '""')}}"`;
      return text;
    }}

    function exportCsv() {{
      const rows = exportRows();
      const headers = Object.keys(rows[0]);
      const csv = [headers.join(","), ...rows.map((row) => headers.map((header) => csvEscape(row[header])).join(","))].join("\\r\\n");
      downloadText("\\ufeff" + csv, buildFileName("csv"), "text/csv;charset=utf-8");
    }}

    function exportJson() {{
      const rows = exportRows();
      downloadText(JSON.stringify({{
        "专家代号": expertCode.value.trim(),
        "导出时间": new Date().toISOString(),
        "总案例数": panels.length,
        "已完成数": rows.filter((row) => row["是否完成"] === "是").length,
        "投票结果": rows,
      }}, null, 2), buildFileName("json"), "application/json;charset=utf-8");
    }}

    function buildFileName(ext) {{
      const expert = expertCode.value.trim() || "未填写专家代号";
      const date = new Date().toISOString().slice(0, 10);
      return `失败案例错误归因_${{expert}}_${{date}}.${{ext}}`;
    }}

    function downloadText(text, filename, type) {{
      const blob = new Blob([text], {{ type }});
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    }}

    function importJson(event) {{
      const file = event.target.files && event.target.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = () => {{
        try {{
          const imported = JSON.parse(String(reader.result || "{{}}"));
          const rows = Array.isArray(imported["投票结果"]) ? imported["投票结果"] : [];
          rows.forEach((row) => {{
            const panel = panels.find((item) => item.dataset.caseId === row["案例编号"]);
            if (!panel) return;
            panel.querySelector("[data-attribution]").value = row["主要错误归因"] || "";
            panel.querySelector("[data-comment]").value = row["备注"] || "";
          }});
          if (imported["专家代号"]) expertCode.value = imported["专家代号"];
          panels.forEach((panel) => {{
            votes[panel.dataset.caseId] = {{
              attribution: panel.querySelector("[data-attribution]").value,
              comment: panel.querySelector("[data-comment]").value.trim(),
              updatedAt: new Date().toISOString(),
            }};
          }});
          persist();
          applyFilters();
        }} catch {{
          alert("导入失败：文件不是有效的JSON。");
        }}
      }};
      reader.readAsText(file, "utf-8");
      event.target.value = "";
    }}

    function clearProgress() {{
      if (!confirm("确认清空本浏览器中的填写进度？")) return;
      votes = {{}};
      panels.forEach((panel) => {{
        panel.querySelector("[data-attribution]").value = "";
        panel.querySelector("[data-comment]").value = "";
      }});
      localStorage.removeItem(storageKey);
      updateProgress();
      applyFilters();
    }}
  </script>
</body>
</html>
"""

    OUT_HTML.write_text(html_text, encoding="utf-8")
    OUT_ALIAS.write_text(html_text, encoding="utf-8")
    print(OUT_HTML)
    print(OUT_ALIAS)
    print(f"cases={len(rows)}")


if __name__ == "__main__":
    main()
