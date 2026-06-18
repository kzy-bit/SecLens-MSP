from __future__ import annotations

from ..models import AnalysisResult, CaseInput, Evidence, IOC
from ..tools.ioc import extract_from_urls, extract_iocs, normalize_indicator
from ..tools.text_risk import analyze_text
from ..tools.url_risk import analyze_urls


def analyze_case(case: CaseInput) -> AnalysisResult:
    evidence: list[Evidence] = []
    findings = []
    iocs: list[IOC] = []

    combined_text = "\n".join(
        part
        for part in [
            case.sender,
            case.recipient,
            case.text,
            case.screenshot_text,
            "\n".join(case.attachment_names),
            case.notes,
        ]
        if part
    )

    if case.text:
        findings.extend(analyze_text(case.text, evidence, source="case.text"))
    if case.screenshot_text:
        findings.extend(analyze_text(case.screenshot_text, evidence, source="screenshot_ocr"))

    iocs.extend(extract_iocs(combined_text, source="case.content"))
    iocs.extend(extract_from_urls(case.urls, source="case.urls"))

    urls = sorted({ioc.value for ioc in iocs if ioc.kind == "url"} | {normalize_indicator(url) for url in case.urls})
    findings.extend(analyze_urls(urls, evidence))

    if case.sender and _looks_like_typosquatting_sender(case.sender):
        evidence_id = _add_evidence(evidence, "sender", case.sender)
        findings.append(
            _finding_sender_typosquat(case.sender, evidence_id)
        )

    risk_score = min(100, sum(item.score for item in findings))
    risk_level = _risk_level(risk_score)
    review_questions = _build_review_questions(case, iocs, risk_level)

    return AnalysisResult(
        case=case,
        risk_score=risk_score,
        risk_level=risk_level,
        findings=findings,
        evidence=evidence,
        iocs=_dedupe_iocs(iocs),
        review_questions=review_questions,
    )


def _add_evidence(evidence: list[Evidence], source: str, content: str) -> str:
    evidence_id = f"E{len(evidence) + 1:03d}"
    evidence.append(Evidence(evidence_id=evidence_id, source=source, content=content))
    return evidence_id


def _looks_like_typosquatting_sender(sender: str) -> bool:
    lowered = sender.lower()
    suspicious_tokens = ["0ffice", "micr0soft", "paypa1", "examp1e", "rnicrosoft", "tencnet"]
    return any(token in lowered for token in suspicious_tokens)


def _finding_sender_typosquat(sender: str, evidence_id: str):
    from ..models import Finding

    return Finding(
        title="发件人疑似使用仿冒域名",
        severity="high",
        score=30,
        description=f"发件人 {sender} 包含常见同形/近似字符特征，可能用于冒充供应商或平台官方邮箱。",
        evidence_ids=[evidence_id],
        recommendation="建议通过历史邮件、通讯录、供应商官方电话或合同联系人进行带外确认。",
    )


def _risk_level(score: int) -> str:
    if score >= 75:
        return "高危"
    if score >= 45:
        return "中危"
    if score >= 20:
        return "低危"
    return "信息"


def _dedupe_iocs(iocs: list[IOC]) -> list[IOC]:
    seen: set[tuple[str, str]] = set()
    deduped: list[IOC] = []
    for ioc in iocs:
        key = (ioc.kind, ioc.value.lower())
        if key in seen:
            continue
        seen.add(key)
        deduped.append(ioc)
    return deduped


def _build_review_questions(case: CaseInput, iocs: list[IOC], risk_level: str) -> list[str]:
    questions = [
        "是否已通过电话、企业微信或历史联系人对发件人身份进行带外确认？",
        "是否有员工已经点击链接、扫码、输入账号密码或下载附件？",
        "是否需要在邮件网关、DNS、代理或终端安全产品中封禁相关 IOC？",
    ]
    if case.source_type == "email":
        questions.append("是否需要进一步检查 SPF/DKIM/DMARC、邮件头 Received 链和历史通信记录？")
    if any(ioc.kind == "url" for ioc in iocs):
        questions.append("是否需要在隔离沙箱中展开 URL 跳转链并截图留证？")
    if risk_level in {"高危", "中危"}:
        questions.append("是否需要通知财务、IT 运维或外包安服人员进行人工复核和处置？")
    return questions
