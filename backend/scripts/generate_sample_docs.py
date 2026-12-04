from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT_DIR = Path(__file__).resolve().parents[2]
SAMPLE_DIR = ROOT_DIR / "data" / "documents" / "samples"


def generate_synthetic_income_certificate_png(output_path: Path) -> Path:
    """Create a realistic synthetic Karnataka Income Certificate PNG for OCR testing."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (960, 560), color=(252, 252, 250))
    draw = ImageDraw.Draw(img)

    # Border & header
    draw.rectangle([20, 20, 940, 540], outline=(20, 45, 90), width=3)
    draw.rectangle([20, 20, 940, 90], fill=(240, 245, 252))

    font = ImageFont.load_default(size=20)
    small = ImageFont.load_default(size=16)

    lines = [
        (45, 42, "GOVERNMENT OF KARNATAKA - REVENUE DEPARTMENT (SYNTHETIC SAMPLE)", font),
        (45, 115, "INCOME CERTIFICATE (FOR DEMO / OCR TESTING ONLY)", font),
        (45, 165, "Certificate No: RD0038291048291", small),
        (45, 200, "Name: Aarav Kumar", small),
        (45, 235, "State: Karnataka", small),
        (45, 270, "District: Bengaluru Urban", small),
        (45, 305, "Annual Income: Rs 150000", small),
        (45, 340, "Issue Date: 15/08/2026", small),
        (45, 385, "Note: Synthetic demonstration document. Not an official certificate.", small),
    ]
    for x, y, text, f in lines:
        draw.text((x, y), text, fill=(15, 23, 42), font=f)

    img.save(output_path, format="PNG")
    return output_path


if __name__ == "__main__":
    out = generate_synthetic_income_certificate_png(SAMPLE_DIR / "sample_income_certificate.png")
    print(f"Generated synthetic OCR sample image: {out}")
