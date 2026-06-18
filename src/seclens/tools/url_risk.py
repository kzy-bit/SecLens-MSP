from __future__ import annotations

import re
from urllib.parse import urlparse

from ..models import Evidence, Finding
from .ioc import normalize_indicator

SHORTENER_DOMAINS = {
    "bit.ly",
    "tinyurl.com",
    "t.co",
    "goo.gl",
    "ow.ly",
    "is.gd",
    "s.id",
    "reurl.cc",
    "cutt.ly",
}

BRAND_WORDS = {
    "wechat": "微信/企业微信",
    "weixin": "微信",
    "qq": "QQ",
    "alipay": "支付宝",
    "aliyun": "阿里云",
    "tencent": "腾讯",
    "microsoft": "Microsoft",
    "office": "Office",
    "bank": "银行",
    "mail": "邮箱",
    "login": "登录页",
}

SUSPICIOUS_PATH_WORDS = {
    "login",
    "verify",
    "password",
    "reset",
    "update",
    "secure",
    "account",
    "invoice",
    "pay",
    "wallet",
}


def analyze_urls(urls: list[str], evidence: list[Evidence]) -> list[Finding]:
    findings: list[Finding] = []
    for url in urls:
        normalized = normalize_indicator(url)
        parsed = urlparse(normalized)
        host = parsed.hostname or ""
        evidence_id = _add_evidence(evidence, "url", normalized)
        score = 0
        reasons: list[str] = []

        if parsed.scheme == "http":
            score += 10
            reasons.append("使用 HTTP 明文协议，登录或支付场景风险较高")

        if host in SHORTENER_DOMAINS:
            score += 20
            reasons.append("使用短链接服务，真实落地页不透明")

        if _is_ip_host(host):
            score += 25
            reasons.append("URL 使用 IP 直连，常见于临时钓鱼站点")

        if "xn--" in host:
            score += 15
            reasons.append("域名包含 punycode，需警惕同形字仿冒")

        path_words = {word for word in SUSPICIOUS_PATH_WORDS if word in normalized.lower()}
        if path_words:
            score += min(20, 5 * len(path_words))
            reasons.append("URL 路径包含账号、验证、支付或登录相关词")

        brand_words = {BRAND_WORDS[key] for key in BRAND_WORDS if key in normalized.lower()}
        if brand_words and not _known_safe_brand_domain(host):
            score += 15
            reasons.append("URL 中出现品牌/登录相关词，但域名不属于明显官方域")

        if len(normalized) > 120:
            score += 8
            reasons.append("URL 过长，可能包含混淆参数或跳转参数")

        if score > 0:
            findings.append(
                Finding(
                    title=f"URL 存在可疑特征：{host or normalized}",
                    severity=_severity(score),
                    score=score,
                    description="；".join(reasons),
                    evidence_ids=[evidence_id],
                    recommendation="建议在隔离环境中展开跳转链，查询威胁情报，并避免直接访问或输入账号密码。",
                )
            )
    return findings


def _add_evidence(evidence: list[Evidence], source: str, content: str) -> str:
    evidence_id = f"E{len(evidence) + 1:03d}"
    evidence.append(Evidence(evidence_id=evidence_id, source=source, content=content))
    return evidence_id


def _is_ip_host(host: str) -> bool:
    return bool(re.fullmatch(r"(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)", host))


def _known_safe_brand_domain(host: str) -> bool:
    safe_suffixes = (
        ".microsoft.com",
        ".office.com",
        ".qq.com",
        ".tencent.com",
        ".aliyun.com",
        ".alipay.com",
        ".weixin.qq.com",
    )
    return host.endswith(safe_suffixes)


def _severity(score: int) -> str:
    if score >= 40:
        return "high"
    if score >= 20:
        return "medium"
    return "low"

