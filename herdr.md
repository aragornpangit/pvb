# Herdr 运行时契约

实测版本：`herdr 0.9.5`，client/server protocol 22。

Herdr 是本套件的**主运行时**；Codex / Pi / OpenCode 是运行其中的 harness。Orca 是正式支持的次运行时，契约见 `orca.md`。

## 前置条件

```bash
test "${HERDR_ENV:-}" = 1
```

失败即说明当前会话不在 Herdr-managed pane 内，不得从外部猜测或控制另一个 Herdr session。

## 身份

- 四个经理是常驻 Herdr agent，名字为 `<项目名>-<manager>`，例如 `myproj-planm`。
- Herdr agent 名必须匹配 `[a-z][a-z0-9_-]{0,31}`，总长不得超过 32 字符。
- 五个执行角色是 harness-native subagent，没有独立 Herdr 身份，只向派发它们的经理回报。
- target 只接受唯一 live agent 名，或当前承载该 agent 的 pane ID；不接受 terminal ID 或裸 agent kind。

## 通信

经理之间仍采用 inbox + 门铃两步协议。门铃使用：

```bash
herdr agent prompt "<项目名>-<receiver>" \
  "请读取刚写入的 inbox 原件后继续。"
```

`agent prompt` 是提交一次 agent turn，不是单纯通知；收件人仍必须先读 inbox 原件。常规门铃不带 `--wait`，发送方继续工作；只有硬依赖或用户要求当前回合结果时才显式等待。读取结果使用：

```bash
herdr agent get "<项目名>-<receiver>"
herdr agent read "<项目名>-<receiver>" --source recent-unwrapped --lines 120
```

## 发现与等待

```bash
herdr agent list
herdr agent wait "<项目名>-<receiver>" --until idle --timeout 120000
```

`agent list` 的 JSON 结果位于 `.result.agents[]`。不要根据 pane 顺序推测目标。`idle` / `done` 只表示可输入状态，不保证一次具体工作已经完成；应结合工单产物和 `agent read` 判断。

## 边界

- 主路径只调用 `herdr`；通用 `/usr/bin/orca` 在本机是 GNOME 屏幕阅读器，不是编排器。
- Orca 使用独立 CLI 解析、terminal handle 与 `orchestration send`；未验证时 fail closed，不静默回退到其他运行时。
- 不关闭不是自己创建的 workspace / tab / pane / session；不停止共享 Herdr server。
- Herdr agent 的 instructions 与 harness custom agent 仍不是 OS 级沙箱；硬隔离需另外配置 sandbox、hooks 或独立用户。
