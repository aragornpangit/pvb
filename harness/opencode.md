# opencode

实测版本：`opencode 2.5.1`（二进制 `/home/pxy/.opencode/bin/opencode`）。

## 技能

- 发现根（优先级低→高）：builtin → `~/.claude/skills` 与 `.claude/skills` → `~/.agents/skills` 与 `.agents/skills` → `~/.config/opencode/skills` → 项目 `.opencode/skills` → `skills` 配置项。本套件只铺 **`~/.agents/skills`**。
- **`~/.opencode/skills` 也参与发现**（2.5.1 实测：`opencode api GET /api/skill` 报出的 pvb 技能路径落在该目录）。旧版「该目录不是发现根」的说法已过期。本套件仍只铺 `~/.agents/skills` 一处；两处指向同一实体不会冲突，但不要各放一份不同内容。
- 技能 ID 由**路径**派生（`<source>/pvb-planm/SKILL.md` → `pvb-planm`），frontmatter 的 `name` 只是展示名。
- 调用：模型侧 `skill({id: "pvb-<role>"})`；人工侧 `@pvb-<role>`，**仅当整条消息就是一个提及**时注入（带附加文本则 `skills=[]`）。
- 核对通道：`opencode api GET /api/skill`（不带 `--server`）返回全部已发现技能的 `{id, name, path, content}`；`opencode debug agents` 只列内置 agent，**不能**用来验证技能或自定义 agent 是否被发现。

## 子代理

- 定义目录：`~/.config/opencode/agents/<name>.md`（**复数 `agents`**）、`.opencode/agents/<name>.md`。`agent/`（单数）目录无效。本套件生成物在 `harness/agents/opencode/`，装法：

```bash
cd "$(git rev-parse --show-toplevel)"   # 套件根，挪位置不用改脚本
mkdir -p ~/.config/opencode/agents
for s in plane builde verifye deploye analysise; do
  ln -sfn "$PWD/harness/agents/opencode/pvb-$s.md" ~/.config/opencode/agents/pvb-$s.md
done
```

- **agent ID = 文件名去掉 `.md`，大小写原样保留**（`pvb-plane.md` → `pvb-plane`）。故 `pvb-` 前缀与角色名可直接沿用，与技能名逐字同名。
- frontmatter 字段（`additionalProperties: false`，写错键直接报错）：`model, request, system, description, mode(subagent|primary|all), hidden, color, steps, disabled, permissions`。**没有 `prompt`（是 `system`）、没有 `name`（ID 由文件名派生）**。
- 权限：`permissions:` 是规则数组，每条 `{action, resource, effect}`，**最后匹配者胜**，无规则匹配时默认 `ask`。`action` 可用 `read / edit / glob / grep / shell / subagent / skill / webfetch / websearch / external_directory / <server>_<tool>`；`*` 通配任意长度（含 `/`）。
- 核对通道：写入定义文件后 `opencode api GET /api/agent` 的 `data[].id` 里出现该 ID，才算真被发现。
- `subagent_depth` 默认 **1**：子代理不能再派子代理。pvb 的「经理派生下属」正好一层，是这个上限内的合法用法。

## 已知坑

- 只读角色靠 `{"action": "edit", "resource": "*", "effect": "deny"}` 掐写权；`shell` 的 resource 是命令串，可按 `{"action": "shell", "resource": "git push *", "effect": "deny"}` 表达命令级禁令（官方 permissions 文档口径），但本套件未在 opencode 上实测该条，故不写进生成物，只作可选加固。
- `@<id>` 的注入条件很窄：整条消息只含该提及时才生效。写文档时不要给「`@pvb-planm 帮我看看`」这种例子 —— 它不注入。
- 自定义 agent 的 `description` 是父会话挑选子代理的唯一依据，缺失即等于不可见。
