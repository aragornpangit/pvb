# claudecode（Claude Code CLI）

实测版本：`claude 2.1.345`。

## 技能

- 发现根：`~/.agents/skills`（用户级）与 `~/.claude/skills`（用户级）、`.claude/skills`（项目级）。本套件只铺 **`~/.agents/skills`** 一处，四家 harness 共用。
- 调用：模型侧走 `Skill` 工具（`Skill{skill: "pvb-planM"}`），人工侧 `/pvb-planM`。
- `--bare` 下技能仍按 `/skill-name` 解析；`--disable-slash-commands` 会把技能与命令一起禁掉，派生 subagent 时不要带它。

## 子代理

- 定义目录：`~/.claude/agents`（用户级）、`.claude/agents`（项目级）。本套件生成物在 `harness/agents/claudecode/`，装法：

```bash
cd "$(git rev-parse --show-toplevel)"   # 套件根，挪位置不用改脚本
mkdir -p ~/.claude/agents
for s in planE buildE verifyE deployE analysisE; do
  ln -sfn "$PWD/harness/agents/claudecode/pvb-$s.md" ~/.claude/agents/pvb-$s.md
done
```

- 注册后可直接 `Agent{subagent_type: "pvb-buildE"}` 派生；不给定义文件时的等价物是 `claude --agents '<json>'`（`tools` 必须是数组，写成字符串报 `expected array, received string`）。
- `tools:` 是**引擎级白名单**：没列出的工具，子代理真的调不出来。只读角色不给 `Edit` / `Write`，而不是只写在散文里。
- 子代理继承父会话的权限档（父 `bypassPermissions` → 子也 bypass），所以派生前的权限档就是真实边界。

## 已知坑

- 被引用技能若带 `disable-model-invocation: true`，模型调 `Skill` 会硬失败：`Skill <name> cannot be used with Skill tool due to disable-model-invocation`（errorCode 4）。子代理永远加载不到这类技能，只能直读 `SKILL.md`。本仓 S19 禁该字段，引用外部技能时同样要删。
- `.claude/agents/*.md` 的 frontmatter 用 `name` / `description` / `tools` / `model` / `color`；多写的键不会报错，但也不会生效——不要在这层另立权限来源。
- `claude agents` 子命令是**后台会话管理**（`--bg` / `attach` / `logs`），不是子代理定义列表；定义注入是 `--agents`（复数，带 `--`）。
