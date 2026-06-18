from __future__ import annotations

from pathlib import Path

from ..models import CaseInput


def parse_image_with_optional_ocr(path: str | Path) -> CaseInput:
    image_path = Path(path)
    notes = [
        f"Loaded image file: {image_path.name}",
        "OCR is optional in the MVP. Install pillow and pytesseract to enable local OCR.",
    ]
    text = ""
    try:
        from PIL import Image
        import pytesseract

        image = Image.open(image_path)
        text = pytesseract.image_to_string(image, lang="chi_sim+eng")
        notes = [f"OCR completed for image file: {image_path.name}"]
    except Exception as exc:  # pragma: no cover - depends on local OCR environment
        notes.append(f"OCR skipped: {exc.__class__.__name__}")

    return CaseInput(
        case_id=image_path.stem,
        title=f"Image evidence: {image_path.name}",
        source_type="image",
        screenshot_text=text,
        notes="; ".join(notes),
    )

