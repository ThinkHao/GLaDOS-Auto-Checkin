# GLaDOS 签到提醒

GitHub Actions 只读查询积分流水，不提交签到。北京时间当天有签到正积分记录时静默，否则通过 PushDeer 提醒打开[官网签到页](https://glados.cloud/console/checkin)。流水可能延迟或不完整，请以官网为准。查询失败会提示检查登录状态，并将工作流标为失败。

## 📂 项目结构

```
.
├── checkin.py                 # 提醒脚本（不用动）
└── .github/workflows/
    └── glados.yml              # GitHub Actions 配置（不用动）
```

------

## 🚀 使用教程

### 第一步：Fork 本项目

1. 点击右上角 **Fork**
2. Fork 到你自己的 GitHub 账号下

👉 后续所有操作都在你 **自己的仓库** 中完成

------

### 第二步：获取 GLaDOS Cookie

1. 打开浏览器，登录：https://glados.cloud
2. 按 **F12** 打开开发者工具
3. 找到：
   - Chrome：`Application` → `Cookies`
   - Firefox：`存储` → `Cookies`
4. 选择 `glados.cloud`
5. **复制完整 Cookie 内容**

示例（示意）：

```
koa:sess=xxxxxx; koa:sess.sig=yyyyyy
```

⚠️ **必须是完整的一整段，不要只复制一半**

------

### 第三步：添加 GitHub Secrets

进入你 Fork 后的仓库：

1. 点击 **Settings**
2. 左侧选择 **Secrets and variables → Actions**
3. 点击 **New repository secret**

#### 添加第一个 Secret（必填）

- **Name**：`COOKIES`
- **Value**：粘贴刚才复制的 Cookie

点击 **Save**

------

### 第四步：配置 PushDeer（必填）



1. 注册 PushDeer：https://www.pushdeer.com
2. 获取你的 `SENDKEY`
3. 在 GitHub Secrets 中再添加一个：

- **Name**：`SENDKEY`
- **Value**：你的 PushDeer key



------

## 👥 多账号如何添加？

### 规则很简单：

> **多个账号的 Cookie，用 `&` 连接**

示例：

```
cookie_账号1 & cookie_账号2 & cookie_账号3
```

⚠️ 注意事项：

- 不要换行
- 不要用逗号
- 每个 cookie 都是完整的一段

------

## 提醒时间与测试

每天北京时间 09:00 和 21:00 各检查一次，GitHub 调度可能延迟。多个账号合并为一条消息。

在 Actions → GLaDOS Checkin Reminder → Run workflow 中勾选测试选项，可在已签到时发送一条带链接的测试消息。默认不勾选，按正常提醒规则运行。
