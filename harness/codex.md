# codex（OpenAI Codex CLI）

实测版本：`codex-cli 0.177.4`。

## 技能

- 发现根：`~/.agents/skills`（用户级）、`~/.codex/skills`（用户级，含 `.system` 内置）、`.agents/skills`（项目级）。本套件只铺 **`~/.agents/skills`**；同一实体可以通过软链出现在其他发现根，但不要放两份不同内容。
- 调用：人工可用 `/skills` 浏览，或在 prompt 里用 `$pvb-<role>` 点名；模型按 `description` 自动选择技能并读取完整 `SKILL.md`。
- 核对通道：`codex debug prompt-input` 直接打印注入后的技能清单，适合确认技能是否进入当前会话。

## 子代理

- Codex 原生支持 subagent 协作，当前 CLI 的 `multi_agent_v2` 为 stable 且 effective true。定义目录是 `~/.codex/agents/`（用户级）和 `.codex/agents/`（项目级）。
- 本套件生成五个 standalone TOML custom agents：`pvb-plane` / `pvb-builde` / `pvb-verifye` / `pvb-deploye` / `pvb-analysise`。每个文件必须有 `name`、`description`、`developer_instructions`。
- custom agent 继承父会话的权限、provider 与 MCP；它可以收窄部分能力，但不能自行建立独立的只读 sandbox。需要硬隔离时必须由父会话配置 sandbox、hooks 或独立用户。
- 派生时把工单、角色名、worktree、分支和基点 SHA 一并传入；角色正文仍以 `~/.agents/skills/pvb-<role>/SKILL.md` 为单一来源。
- 原生派生失败时按两档兜底；都不成立则标 `[AGENT_UNAVAILABLE]` 并停止，输出不得冒充子代理回报：
  1. `codex exec` 独立进程；
  2. 换 claudecode / pi / opencode 承载该角色。

## 已知坑

- Codex 会自动发现技能变更；若当前会话仍显示旧清单，重开会话或运行 `codex debug prompt-input` 核对。
- custom agent 的 instructions 是行为约束，不是沙箱；带 `Bash` 的角色仍可能在工作中写文件。
- feature 名称和 maturity 会变化，使用 `codex features list` 核对当前二进制，不要只按名称推断能力。
