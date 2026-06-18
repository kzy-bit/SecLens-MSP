# SecLens-MSP

面向中小企业外包安全服务场景的多模态钓鱼与诈骗事件研判助手。

> English TL;DR: SecLens-MSP is a prototype investigation assistant for SMB security outsourcing scenarios. It analyzes suspicious emails, URLs, QR-code landing pages, screenshots, and text evidence, then generates evidence-linked phishing and fraud triage reports.

![SecLens-MSP Web Demo](docs/assets/seclens-web-demo.png)

## 项目定位

很多中小企业没有专职安全团队。遇到可疑邮件、二维码、网页链接、聊天截图或附件时，企业通常依赖 IT 运维、财务负责人或外包安服人员进行判断。SecLens-MSP 的目标不是替代安全人员，而是提供一个低成本的初筛与取证助手：

- 帮助中小企业把零散证据整理成结构化安全事件。
- 帮助外包安服人员减少重复性 IOC 提取、URL 检查和报告撰写工作。
- 帮助求职展示网络安全、数字取证、多模态理解和智能体工具调用能力。

## 当前落地能力

当前版本实现了一个不依赖大模型 API 的本地可运行版本，便于公开到 GitHub、面试演示，也可以作为中小企业/外包安服的可疑事件初筛工具。

- 提供浏览器 Web 界面，支持录入可疑邮件、URL、二维码解析结果、截图 OCR 文本、附件名和备注。
- 支持读取 JSON、TXT、EML 样例事件。
- 自动提取 URL、域名、IP、邮箱、文件哈希等 IOC。
- 对钓鱼/BEC/诈骗常见话术进行风险识别。
- 对 URL 特征进行启发式分析，例如短链、IP 直连、HTTP 明文、可疑路径、品牌仿冒词。
- 生成包含风险等级、关键发现、证据引用、IOC 列表和处置建议的 Markdown 报告。
- 支持在浏览器中查看关键发现、IOC、证据链，并下载报告。
- 预留 OCR、二维码解析、威胁情报查询和大模型 Agent 接口。

## 为什么对中小企业有价值

中小企业通常不会单独建设 SOC，但仍然会遇到钓鱼邮件、供应商收款账户变更诈骗、二维码诈骗、仿冒登录页和账号泄露风险。SecLens-MSP 更适合放在“外包安全服务链条”中使用：

- 企业员工或财务上传可疑邮件、截图、URL 或二维码。
- 系统自动完成初筛、证据整理和风险说明。
- 外包安服人员复核报告并给出处置建议。
- 事件材料可以沉淀为安全培训、等保整改或客户交付材料。

## 项目架构

```text
SecLens-MSP/
├─ src/seclens/
│  ├─ parsers/        # 邮件、文本、JSON、图片 OCR 输入解析
│  ├─ tools/          # IOC 抽取、URL 风险分析、话术风险分析
│  ├─ agents/         # 研判流程编排
│  └─ report/         # Markdown 报告生成
├─ samples/
│  ├─ cases/          # 安全样例事件
│  └─ reports/        # 生成的样例报告
├─ docs/              # proposal、架构、场景、报告模板
└─ tests/             # 单元测试
```

## 快速开始

环境要求：Python 3.10+

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
```

运行样例分析：

```bash
python -m seclens analyze samples/cases/bec_supplier_change.json --out samples/reports/bec_supplier_change.md
python -m seclens analyze samples/cases/qr_login_phishing.json --out samples/reports/qr_login_phishing.md
python -m seclens analyze samples/cases/benign_invoice.json --out samples/reports/benign_invoice.md
```

启动本地 Web 工具：

```bash
python -m seclens web --host 127.0.0.1 --port 8501
```

Windows 也可以直接运行：

```powershell
.\scripts\run_web.ps1
```

然后在浏览器访问：

```text
http://127.0.0.1:8501
```

如果没有安装为包，也可以直接指定 `PYTHONPATH`：

```powershell
$env:PYTHONPATH="src"
python -m seclens analyze samples/cases/bec_supplier_change.json --out samples/reports/bec_supplier_change.md
python -m seclens web --host 127.0.0.1 --port 8501
```

运行测试：

```bash
python -m unittest discover -s tests
```

## 样例输入格式

```json
{
  "case_id": "CASE-001",
  "title": "供应商收款账户变更邮件",
  "source_type": "email",
  "sender": "finance@examp1e-supplier.com",
  "recipient": "ap@example-smb.com",
  "text": "由于银行系统升级，请立即使用新的收款账户付款...",
  "urls": ["hxxp://pay-update.example-login.com/account"],
  "screenshot_text": "企业邮箱登录 验证账户 密码",
  "notes": "由财务人员上报"
}
```

## 报告输出内容

每次分析会生成一份 Markdown 报告，包含：

- 事件摘要
- 风险等级
- 关键发现
- 证据链
- IOC 列表
- 建议处置
- 需要人工复核的问题

## 后续计划

- 接入 OCR：识别截图中的仿冒品牌、登录框、支付二维码和诈骗话术。
- 接入二维码解析：自动提取二维码中的 URL 并展开跳转链。
- 接入威胁情报：查询 urlscan、VirusTotal、PhishTank 或企业内部黑名单。
- 接入大模型 Agent：根据事件类型自动选择工具并生成可引用证据链。
- 完善 Web Demo：支持图片 OCR、二维码解析、历史事件保存和报告 PDF 导出。
- 增加轻量级账号权限和本地数据库，支持安服人员维护客户事件历史。

## 安全声明

本项目仅用于安全研究、教学和防御场景。仓库中的样例均为自构造或脱敏数据，不包含真实企业邮件、真实个人隐私、真实凭证或可直接利用的恶意链接。请勿将真实客户数据、员工隐私、账号密码或未脱敏安全事件上传到公开仓库。
