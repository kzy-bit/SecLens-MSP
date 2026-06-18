from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CaseInput:
    case_id: str
    title: str
    source_type: str
    text: str = ""
    sender: str = ""
    recipient: str = ""
    urls: list[str] = field(default_factory=list)
    screenshot_text: str = ""
    attachment_names: list[str] = field(default_factory=list)
    notes: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Evidence:
    evidence_id: str
    source: str
    content: str


@dataclass
class IOC:
    kind: str
    value: str
    source: str


@dataclass
class Finding:
    title: str
    severity: str
    score: int
    description: str
    evidence_ids: list[str] = field(default_factory=list)
    recommendation: str = ""


@dataclass
class AnalysisResult:
    case: CaseInput
    risk_score: int
    risk_level: str
    findings: list[Finding]
    evidence: list[Evidence]
    iocs: list[IOC]
    review_questions: list[str]

