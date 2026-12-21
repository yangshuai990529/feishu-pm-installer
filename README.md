# 飞书项目看板 · 安装引导

此公开仓库提供安装器和加密的只读部署凭证。完整 Skill 保存在私有仓库。仅限获授权人员使用，无需个人 GitHub 账号。安装口令由维护人单独提供。

## 首次安装

需要 Python 3.11 或 3.12、Git、OpenSSH，以及能访问 GitHub 和 ssh.github.com 的 443 端口。请用自己的系统账户打开终端。先克隆公开安装仓库，在仓库目录内执行对应系统的命令。不要通过聊天窗口输入口令。

```sh
git clone https://github.com/yangshuai990529/feishu-pm-installer.git
cd feishu-pm-installer
```

- macOS 使用 `python3 -B install.py install`
- Windows PowerShell 使用 `py -3 -B install.py install`

出现 `Enter old passphrase` 后输入安装口令并回车。终端不会显示输入内容。口令不能放进参数、环境变量、日志或脚本。安装后会在用户目录下的 `.feishu-pm/distribution/deploy` 保存仅供当前用户使用的只读 SSH 密钥。保护好本地目录，不要上传、截图或转发。

## 安装后

安装器会拉取 stable 版本，运行离线测试，再将 Skill 安装到用户目录下的 `.agents/skills/feishu-project-manager`。如有本地修改或旧版非 Git 安装，会暂停更新。请先将旧文件夹备份到 skills 目录之外，保留 `.feishu-pm` 中的本地配置。

重新打开支持本机操作的 AI 客户端，或直接让它读取安装目录中的 SKILL.md。按指引配置本人的公司账号。仅安装本工具不会创建飞书数据或发送消息。

## 更新和停用

install 会为当前系统用户注册每日 12:30 的更新检查。更新后保留旧版备份。定时更新会下载并运行私有仓库的新版本代码，请仅在信任维护人时启用。

- 首次只下载且不注册更新任务，将 install 参数换成 download。
- 立即检查稳定版更新，使用 update 参数。
- 关闭每日检查，使用 off 参数。该操作不会删除已下载的文件或已有的凭证。
- 如要移除本机仓库访问凭证，先关闭更新，再删除上文的 deploy 文件。
