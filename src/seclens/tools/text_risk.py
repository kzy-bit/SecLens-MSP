from __future__ import annotations

from ..models import Evidence, Finding

PHRASE_RULES = [
    ("紧急催促", 18, ["立即", "马上", "尽快", "今天内", "逾期", "否则", "urgent", "immediately"]),
    ("账号验证", 20, ["验证账户", "账户异常", "重新登录", "重置密码", "账号冻结", "verify your account", "password reset"]),
    ("付款/收款变更", 30, ["更换收款账户", "新的收款账户", "银行系统升级", "付款账户变更", "wire transfer", "bank account changed"]),
    ("绕过常规流程", 25, ["不要电话确认", "保密处理", "不要回复", "仅通过邮件确认", "confidential", "do not call"]),
    ("附件诱导", 12, ["查看附件", "发票附件", "报价单附件", "invoice attached", "open the attachment"]),
    ("验证码/二维码诱导", 18, ["扫码验证", "二维码付款", "扫描二维码", "验证码", "QR code", "scan to verify"]),
]


def analyze_text(text: str, evidence: list[Evidence], source: str = "text") -> list[Finding]:
    normalized = text.lower()
    findings: list[Finding] = []
    for title, score, keywords in PHRASE_RULES:
        hits = [word for word in keywords if word.lower() in normalized]
        if not hits:
            continue
        evidence_id = _add_evidence(evidence, source, _snippet(text, hits[0]))
        findings.append(
            Finding(
                title=f"文本命中风险话术：{title}",
                severity=_severity(score),
                score=score,
                description=f"命中关键词：{', '.join(hits)}。该类话术常见于钓鱼、BEC 或诈骗诱导流程。",
                evidence_ids=[evidence_id],
                recommendation="建议结合发件人、URL、附件和业务流程进行二次确认，不应仅凭邮件或截图完成转账/登录操作。",
            )
        )
    return findings


def _add_evidence(evidence: list[Evidence], source: str, content: str) -> str:
    evidence_id = f"E{len(evidence) + 1:03d}"
    evidence.append(Evidence(evidence_id=evidence_id, source=source, content=content))
    return evidence_id


def _snippet(text: str, keyword: str, radius: int = 45) -> str:
    index = text.lower().find(keyword.lower())
    if index < 0:
        return text[:120]
    start = max(0, index - radius)
    end = min(len(text), index + len(keyword) + radius)
    prefix = "..." if start > 0 else ""
    suffix = "..." if end < len(text) else ""
    return prefix + text[start:end].strip() + suffix


def _severity(score: int) -> str:
    if score >= 25:
        return "high"
    if score >= 15:
        return "medium"
    return "low"

