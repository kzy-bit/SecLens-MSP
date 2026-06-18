# 系统架构

## 总体流程

```mermaid
flowchart LR
    A["用户上传证据"] --> B["输入解析"]
    B --> C["IOC 抽取"]
    B --> D["文本/图像风险识别"]
    C --> E["URL 与域名分析"]
    D --> F["研判 Agent"]
    E --> F
    F --> G["证据链"]
    G --> H["Markdown 报告"]
    H --> I["安服人员复核"]
```

## 模块说明

- `parsers`：负责把 JSON、TXT、EML 和图片输入转换为统一 `CaseInput`。
- `tools`：负责确定性分析，包括 IOC 抽取、URL 风险识别和诈骗话术识别。
- `agents`：负责编排一次研判流程，决定如何合并证据、计算风险和生成复核问题。
- `report`：负责把分析结果转换成 Markdown 报告。

## 证据链设计

每个关键发现都必须引用至少一个证据编号，例如 `E001`。报告中的证据链会展示证据来源和内容摘要，方便安全人员复核。

## 后续 Agent 扩展点

- `ThreatIntelTool`：查询 urlscan、VirusTotal、PhishTank 或内部黑名单。
- `BrowserCaptureTool`：通过 Playwright 获取落地页截图、标题、跳转链和证书信息。
- `OCRTool`：识别截图中的登录框、品牌文字、验证码和付款二维码。
- `LLMReasoner`：在工具结果基础上生成攻击链解释和处置建议。

