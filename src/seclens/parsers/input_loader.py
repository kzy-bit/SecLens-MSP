from __future__ import annotations

import json
from pathlib import Path

from .email_parser import parse_eml
from .image_ocr import parse_image_with_optional_ocr
from ..models import CaseInput


def load_case(path: str | Path) -> CaseInput:
    input_path = Path(path)
    suffix = input_path.suffix.lower()
    if suffix == ".json":
        return _load_json_case(input_path)
    if suffix == ".eml":
        return parse_eml(input_path)
    if suffix in {".txt", ".md", ".log"}:
        text = input_path.read_text(encoding="utf-8", errors="replace")
        return CaseInput(
            case_id=input_path.stem,
            title=input_path.stem.replace("_", " "),
            source_type="text",
            text=text,
            notes=f"Loaded from {input_path.name}",
        )
    if suffix in {".png", ".jpg", ".jpeg", ".bmp", ".webp"}:
        return parse_image_with_optional_ocr(input_path)
    raise ValueError(f"Unsupported input file type: {input_path.suffix}")


def _load_json_case(path: Path) -> CaseInput:
    raw = json.loads(path.read_text(encoding="utf-8"))
    known = {
        "case_id",
        "title",
        "source_type",
        "text",
        "sender",
        "recipient",
        "urls",
        "screenshot_text",
        "attachment_names",
        "notes",
    }
    metadata = {k: v for k, v in raw.items() if k not in known}
    return CaseInput(
        case_id=str(raw.get("case_id") or path.stem),
        title=str(raw.get("title") or path.stem.replace("_", " ")),
        source_type=str(raw.get("source_type") or "json"),
        text=str(raw.get("text") or ""),
        sender=str(raw.get("sender") or ""),
        recipient=str(raw.get("recipient") or ""),
        urls=[str(url) for url in raw.get("urls", [])],
        screenshot_text=str(raw.get("screenshot_text") or ""),
        attachment_names=[str(name) for name in raw.get("attachment_names", [])],
        notes=str(raw.get("notes") or ""),
        metadata=metadata,
    )
