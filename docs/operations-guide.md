# 本地落地使用指南

## 适用场景

SecLens-MSP 当前适合作为中小企业与外包安服之间的“可疑事件初筛工具”：

- 财务收到供应商收款账户变更邮件。
- 员工收到可疑二维码、短信或聊天截图。
- IT 运维收到可疑 URL、附件名或登录异常描述。
- 外包安服人员需要快速整理初步报告。

## 启动方式

```powershell
cd D:\HuaweiMoveData\Users\HUAWEI\Documents\ctf2\SecLens-MSP
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python -m seclens web --host 127.0.0.1 --port 8501
```

或者直接运行：

```powershell
.\scripts\run_web.ps1
```

浏览器访问：

```text
http://127.0.0.1:8501
```

如果没有安装为包：

```powershell
$env:PYTHONPATH="src"
python -m seclens web --host 127.0.0.1 --port 8501
```

## 使用流程

1. 在左侧录入事件标题、来源、接收方、URL、邮件正文、截图 OCR 文本、附件名和备注。
2. 点击“开始研判”。
3. 在右侧查看风险等级、风险分数、关键发现、IOC 和证据链。
4. 下载 Markdown 报告，交给 IT、财务或外包安服人员复核。

## 安服人员复核重点

- 是否已有员工点击链接、扫码或输入凭证。
- 是否涉及付款、收款账户变更或敏感数据外发。
- 是否需要封禁 URL、域名、邮箱、IP 或文件哈希。
- 是否需要进一步检查邮件头、代理日志、DNS 日志或终端记录。
- 是否需要升级为正式应急响应事件。

## 当前限制

- 当前版本主要做初筛，不等同于正式威胁情报平台。
- OCR 和二维码解析暂时通过人工粘贴结果或后续模块扩展完成。
- URL 跳转链和沙箱截图还未自动接入。
- 报告结论需要安全人员结合真实业务进行复核。

## 数据安全

- 不要把真实客户数据上传到公开 GitHub 仓库。
- 本地运行时也应避免录入真实账号密码、身份证、手机号等敏感信息。
- 对真实事件做演示时，应先脱敏邮箱、域名、URL、姓名、电话和公司名称。
