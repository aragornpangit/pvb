# codex（OpenAI Codex CLI）

实测版本：`codex-cli 0.177.1`。

## 技能

- 发现根：`~/.agents/skills`（用户级）、`~/.codex/skills`（用户级，含 `.system` 内置）、`.agents/skills`（项目级）。本套件只铺 **`~/.agents/skills`**；`~/.codex/skills` 与它同扫，同一技能放两处会重复登记，不要各放实体。
- 调用：**没有 `/` 补全**。技能以清单形式进 prompt（段标题 `### Available skills`，条目形如 `- pvb-planM: <description> (file: r0/pvb-planM/SKILL.md)`），模型按需自行读 `SKILL.md`。
- 核对通道：`codex debug prompt-input` 直接打印注入后的 prompt，可确认某个技能到底进没进清单 —— 这是 codex 侧唯一可靠的「装好了没」判据，比看目录存在与否强。

## 子代理

- codex **有**原生子代理通道（`multi_agent_v1` 命名空间：`spawn_agent` / `wait_agent` / `send_message` / `list_agents` / `followup_task`），**没有** agent 定义目录，也没有 `config.toml` 里的定义键（`~/.codex/agents` 不存在，`codex agents` 子命令只是后台会话浏览器）。故本套件**不为 codex 生成定义文件**（矩阵里 `subagent.kind = prompt`）。
- 派生口径：把 `pvb-<role>/SKILL.md` 的正文**内联进派生提示**，并在提示里写明「你是 pvb-<role>，只向 pvb-<mgr> 回报」。角色身份在 codex 侧完全由这段正文承载，不读任何定义文件。
- `spawn_agent` 有 `agent_type` 参数，但取值受内置类型限制（`agent type is currently not available` / `not_allowed`）；`spawn_agent fork requires a thread-spawn session source` 表明完整历史 fork 需要父会话上下文。载荷投递失败时按三档兜底，**必须显式声明是哪一档**，输出不得冒充子代理回报：
  1. `codex exec` 独立进程：在提示里写明「这是兜底，不是子代理」；
  2. 本 pane 自代：经理自己在当前会话里按该角色边界干活；
  3. 换 claudecode / pi / opencode 承载该角色。

## 已知坑

- 技能清单是**注入式**而非调用式：改了 `SKILL.md` 不会自动重载，需重开会话（或重跑 `codex debug prompt-input` 确认新内容）。
- 没有 slash 补全意味着人工无法「点一个技能」：要让某个角色按技能行事，只能在 prompt 里点名技能名。
- `codex features list` 里 `multi_agent` 标 deprecated 但仍 effective true，`multi_agent_v2` 是 stable 但 effective false —— 不要按名字猜能力，按实测开关值判断。
