# 发布到 GitHub

## 1. 在 GitHub 网页创建仓库

1. 打开 GitHub 个人主页的 `Repositories` 页面。
2. 点击右侧绿色 `New` 按钮。
3. Repository name 填写：

```text
SecLens-MSP
```

4. Description 填写：

```text
面向中小企业外包安全服务场景的多模态钓鱼与诈骗事件研判助手
```

5. 选择 `Public`。
6. 不要勾选 `Add a README file`、`.gitignore` 或 `License`，因为本地项目已经包含这些文件。
7. 点击 `Create repository`。

## 2. 从本地推送

本地项目已经配置好远程地址：

```text
https://github.com/kzy-bit/SecLens-MSP.git
```

在项目目录运行：

```powershell
cd D:\HuaweiMoveData\Users\HUAWEI\Documents\ctf2\SecLens-MSP
git push -u origin main
```

如果 Git 弹出登录窗口，使用你的 GitHub 账号完成授权即可。

## 3. 安全注意事项

- 不要上传真实企业邮件。
- 不要上传真实客户数据、员工隐私、手机号、身份证、账号密码。
- 不要上传真实可访问的恶意链接。
- 需要展示 URL 时，优先使用 `hxxp://example[.]test` 这类脱敏写法。
- 样例报告应使用自构造或脱敏数据。

## 4. 建议置顶

推送成功后，可以在 GitHub 个人主页把 `SecLens-MSP` 设为 pinned repository，让面试官更容易看到。

