# Orca 次运行时契约

来源：<https://github.com/stablyai/orca>，核对提交 `2b66310207b42e9355a000a5158bec2b75614023`。

Orca 是正式支持的**次运行时**。它提供 CLI、worktree、agent terminal、orchestration mailbox 与共享技能发现；Herdr 仍是主运行时。

## CLI 解析

按以下顺序选择一个可执行文件并在整个会话复用：

1. `ORCA_CLI_COMMAND`
2. 开发 checkout 中的 `orca-dev`
3. Linux 上的 `orca-ide`
4. 其余平台的 `orca`

选定后验证：

```bash
orca-ide status --json
```

Linux 不得直接调用 `/usr/bin/orca`；它通常是 GNOME 屏幕阅读器，而不是 stablyai/orca CLI。

## 身份与通信

- 经理是 Orca 管理的 terminal agent；以 runtime 返回的 terminal handle 寻址，并保持 `<项目名>-<manager>` 的 pane/title。
- terminal handle 是 runtime-scoped；重启或 stale handle 后重新执行 `orca terminal list --json`。
- 经理间消息使用 `orca orchestration send`，不能把文字敲入 agent terminal。

```bash
orca-ide terminal list --worktree active --json
orca-ide orchestration send --to "<terminal-handle>" \
  --subject "【pvb {sender}→{receiver}】已写入 {path}" \
  --body "请读取 inbox 原件后继续。" --type handoff --json
```

读取 agent 状态和内容：

```bash
orca-ide agent list --json
orca-ide agent read "<terminal-handle-or-orca_session_id>"
```

## 工作区与技能

```bash
orca-ide worktree ps --json
orca-ide worktree create --repo id:<repoId> --name <name> --json
orca-ide skills installed --json
orca-ide skills install --skill orca-cli --skill orchestration
```

PVB 技能仍安装在共享的 `~/.agents/skills`；子代理定义继续使用 Codex / Pi / OpenCode 的原生机制。Orca 自己运行这些 CLI agent，不另生一套 PVB 定义。

## 边界

- Orca 与 Herdr 的 target、handle 和状态模型不同，禁止跨 runtime 复用 ID。
- `terminal send` 只用于 shell / REPL；向 agent 投递必须使用 `orchestration send`。
- Orca 可用不代表任意机器上的 bare `orca` 都可用；必须先解析并验证 CLI。
- 发布、回滚、共享分支删除仍只交用户裁定。
