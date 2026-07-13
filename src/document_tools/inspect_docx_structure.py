from __future__ import annotations

from pathlib import Path

from docx import Document


ROOT = Path(__file__).resolve().parents[2]
DOCX = ROOT / "manuscript" / "manuscript0630-v1_failure_analysis_added.docx"


def main() -> None:
    doc = Document(DOCX)
    for idx, paragraph in enumerate(doc.paragraphs):
        text = paragraph.text.strip().replace("\n", " ")
        if not text:
            continue
        style = paragraph.style.name if paragraph.style is not None else ""
        if "Heading" in style or idx < 80 or any(
            keyword.lower() in text.lower()
            for keyword in [
                "method",
                "result",
                "discussion",
                "failure",
                "error",
                "伦理",
                "归因",
                "失效",
                "结果",
                "方法",
            ]
        ):
            print(f"{idx:04d}\t{style}\t{text[:240]}")

    print(f"\nparagraphs={len(doc.paragraphs)} tables={len(doc.tables)}")


if __name__ == "__main__":
    main()
