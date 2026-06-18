from __future__ import annotations

from datetime import datetime, timezone

from ..models import AnalysisResult


def render_markdown(result: AnalysisResult) -> str:
    case = result.case
    lines: list[str] = [
        f"# 安全事件研判报告：{case.title}",
        "",
        "## 1. 事件摘要",
        "",
        f"- 案例编号：`{case.case_id}`",
        f"- 输入类型：`{case.source_type}`",
        f"- 风险等级：**{result.risk_level}**",
        f"- 风险分数：`{result.risk_score}/100`",
        f"- 生成时间：`{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}`",
    ]

    if case.sender:
        lines.append(f"- 发件人/来源：`{case.sender}`")
    if case.recipient:
        lines.append(f"- 接收方：`{case.recipient}`")
    if case.notes:
        lines.append(f"- 备注：{case.notes}")

    lines.extend(["", "## 2. 关键发现", ""])
    if result.findings:
        for index, finding in enumerate(result.findings, 1):
            refs = ", ".join(f"`{item}`" for item in finding.evidence_ids) or "无"
            lines.extend(
                [
                    f"### 2.{index} {finding.title}",
                    "",
                    f"- 严重性：`{finding.severity}`",
                    f"- 分值：`{finding.score}`",
                    f"- 证据引用：{refs}",
                    f"- 说明：{finding.description}",
                    f"- 建议：{finding.recommendation}",
                    "",
                ]
            )
    else:
        lines.extend(["未发现明显高风险特征。仍建议结合业务上下文进行人工复核。", ""])

    lines.extend(["## 3. 证据链", ""])
    if result.evidence:
        for item in result.evidence:
            lines.extend(
                [
                    f"- `{item.evidence_id}` 来源：`{item.source}`",
                    f"  - 内容：{item.content}",
                ]
            )
    else:
        lines.append("暂无可引用证据。")

    lines.extend(["", "## 4. IOC 列表", ""])
    if result.iocs:
        lines.extend(["| 类型 | 值 | 来源 |", "|---|---|---|"])
        for ioc in result.iocs:
            lines.append(f"| `{ioc.kind}` | `{ioc.value}` | `{ioc.source}` |")
    else:
        lines.append("未提取到 IOC。")

    lines.extend(["", "## 5. 建议处置", ""])
    for item in _recommendations(result):
        lines.append(f"- {item}")

    lines.extend(["", "## 6. 人工复核问题", ""])
    for question in result.review_questions:
        lines.append(f"- {question}")

    lines.extend(
        [
            "",
            "## 7. 免责声明",
            "",
            "本报告由 SecLens-MSP 原型系统自动生成，仅用于安全初筛、教学演示和防御研究。最终处置需要由安全人员结合真实业务、日志、终端证据和威胁情报进行复核。",
            "",
        ]
    )
    return "\n".join(lines)


def _recommendations(result: AnalysisResult) -> list[str]:
    base = [
        "不要直接点击可疑链接、扫描二维码或输入账号密码。",
        "对 URL、域名、IP、邮箱、文件哈希等 IOC 进行封禁或监控前，先由安全人员复核。",
        "如涉及付款或收款账户变更，应通过历史合同联系人或官方电话进行二次确认。",
    ]
    if result.risk_level in {"高危", "中危"}:
        base.extend(
            [
                "排查是否已有员工访问链接、提交凭证、下载附件或执行可疑文件。",
                "保留原始邮件、截图、访问日志和终端记录，便于后续取证和复盘。",
            ]
        )
    return base

