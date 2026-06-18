# 安全事件研判报告：正常供应商发票通知

## 1. 事件摘要

- 案例编号：`CASE-NORMAL-003`
- 输入类型：`email`
- 风险等级：**信息**
- 风险分数：`5/100`
- 生成时间：`2026-06-18 05:23:26 UTC`
- 发件人/来源：`billing@example-supplier.test`
- 接收方：`ap@example-smb.test`
- 备注：正常业务通知样例，用于对照测试。

## 2. 关键发现

### 2.1 URL 存在可疑特征：portal.example.com

- 严重性：`low`
- 分值：`5`
- 证据引用：`E001`
- 说明：URL 路径包含账号、验证、支付或登录相关词
- 建议：建议在隔离环境中展开跳转链，查询威胁情报，并避免直接访问或输入账号密码。

## 3. 证据链

- `E001` 来源：`url`
  - 内容：https://portal.example.com/invoices/2026-06

## 4. IOC 列表

| 类型 | 值 | 来源 |
|---|---|---|
| `url` | `https://portal.example.com/invoices/2026-06` | `case.content` |
| `domain` | `portal.example.com` | `case.content` |
| `email` | `billing@example-supplier.test` | `case.content` |
| `domain` | `example-supplier.test` | `case.content` |
| `email` | `ap@example-smb.test` | `case.content` |
| `domain` | `example-smb.test` | `case.content` |

## 5. 建议处置

- 不要直接点击可疑链接、扫描二维码或输入账号密码。
- 对 URL、域名、IP、邮箱、文件哈希等 IOC 进行封禁或监控前，先由安全人员复核。
- 如涉及付款或收款账户变更，应通过历史合同联系人或官方电话进行二次确认。

## 6. 人工复核问题

- 是否已通过电话、企业微信或历史联系人对发件人身份进行带外确认？
- 是否有员工已经点击链接、扫码、输入账号密码或下载附件？
- 是否需要在邮件网关、DNS、代理或终端安全产品中封禁相关 IOC？
- 是否需要进一步检查 SPF/DKIM/DMARC、邮件头 Received 链和历史通信记录？
- 是否需要在隔离沙箱中展开 URL 跳转链并截图留证？

## 7. 免责声明

本报告由 SecLens-MSP 原型系统自动生成，仅用于安全初筛、教学演示和防御研究。最终处置需要由安全人员结合真实业务、日志、终端证据和威胁情报进行复核。
