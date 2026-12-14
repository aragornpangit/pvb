# pi（pi coding agent）

实测版本：`pi 1.10.0`，子代理由已装扩展 `npm:pi-subagents` 提供。

## 技能

- 发现根：`~/.agents/skills`（用户级）、`~/.pi/agent/skills`（用户级）、`.agents/skills`（项目级，需项目信任）、`.pi/skills`。本套件只铺 **`~/.agents/skills`**：pi 会同时扫 `~/.agents/skills` 与 `~/.pi/agent/skills`，同名技能两处各放一份就是重复登记（取首个并告警）。
- 调用：模型自动读 `SKILL.md`；人工显式调用 **`/skill:<name>`**（可追加参数当作用户请求）。`--disable-slash-commands` 与 `--no-skills` / `-ns` 可整段关掉技能面。
- 核对通道：`pi -p "reply OK" --mode json`，system 段里形如 `<skill><name>pvb-planm</name><location>…/SKILL.md</location></skill>` 即已进注入清单。

## 子代理

- **pi 没有通用 `Skill` 工具**。子代理能看到哪些技能，由 agent 定义文件的 frontmatter 决定：`inheritSkills: false` + `skills: <白名单>`。白名单里没列的技能，对那个子代理**不存在**。
- 定义目录：`~/.pi/agent/agents/**/*.md`（用户级）、`.pi/agents/**/*.md`（项目级），递归扫描；`.chain.md` 不算 agent。本套件生成物在 `harness/agents/pi/`，装法（软链，不拷贝，与生成物保持同一份）：

```bash
cd "$(git rev-parse --show-toplevel)"   # 套件根，挪位置不用改脚本
mkdir -p ~/.pi/agent/agents
for s in plane builde verifye deploye analysise; do
  ln -sfn "$PWD/harness/agents/pi/pvb-$s.md" ~/.pi/agent/agents/pvb-$s.md
done
```

- 关键 frontmatter 口径（本套件按此生成）：`systemPromptMode: append`（默认是 `replace`，不改就丢掉 pi 的基础 prompt）、`inheritProjectContext: true`（保留 AGENTS.md / CLAUDE.md）、`inheritSkills: false` + `skills:`（白名单）、`tools:` 是**严格 allowlist**（出现即替换默认工具集，`+name`/`-name` 前缀写法在子代理里会被拒）、`mcp:<server>` 选 MCP。
- 派发：原生 `subagent` 工具；回退通道是另起 pi 进程 `--append-system-prompt <正文> --no-skills --skill <白名单>`。

## 已知坑

- **命令级 deny 表达不了**：`excludeTools` 只按工具名过滤，做不到「禁同一个 bash 里的 `git push`」。所以「builde 可 commit、不可 push」在 pi 侧只能靠技能正文 + 回报核对，工具层拦不住。
- 带 `disable-model-invocation: true` 的技能会在 `buildSkillInjection` 阶段被硬过滤，即使写进 `skills:` 白名单也不注入。
- 项目级 `.agents/skills` / `.pi/agents` 要先信任项目才会被扫；未信任时表现为「文件在、prompt 里没有」。
- agent 文件写成 symlink 时，`pi --agent-dir` 换根后仍按链接目标读取；换机器只搬仓不搬链接不会报错，只是角色不存在。
