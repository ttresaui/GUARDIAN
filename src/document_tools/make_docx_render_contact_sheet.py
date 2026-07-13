from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[2]
PAGE_DIR = ROOT / "manuscript" / "render_failure_attribution_pdf"
OUT = ROOT / "manuscript" / "render_failure_attribution_pdf_contact_sheet.png"


def main() -> None:
    pages = sorted(PAGE_DIR.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[-1]))
    if not pages:
        raise FileNotFoundError(f"No page PNGs found in {PAGE_DIR}")

    thumbs = []
    for idx, path in enumerate(pages, start=1):
        image = Image.open(path).convert("RGB")
        image.thumbnail((360, 480))
        canvas = Image.new("RGB", (380, 520), "white")
        x = (380 - image.width) // 2
        canvas.paste(image, (x, 28))
        draw = ImageDraw.Draw(canvas)
        draw.text((12, 8), f"Page {idx}", fill=(0, 0, 0))
        thumbs.append(canvas)

    cols = 2
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 380, rows * 520), (240, 240, 240))
    for i, thumb in enumerate(thumbs):
        x = (i % cols) * 380
        y = (i // cols) * 520
        sheet.paste(thumb, (x, y))
    sheet.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
