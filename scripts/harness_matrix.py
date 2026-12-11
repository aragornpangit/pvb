#!/usr/bin/env python3
"""PBV 四 harness 矩阵（单一机器来源）。

`check-suite.py` 用本表做 S21（矩阵与差异文档一致）与 S22（子代理定义生成物不漂移），
`gen-harness-agents.py` 用同一份 `render_agent()` 写盘。两边共用一处渲染函数，
是为了不让「生成物」与「校验口径」各说各话 —— 那正是本套件在文档层反复抓的漂移。

为什么是 Python 表而不是 YAML 契约：pre-commit 会跑本目录下的机检，而 YAML 要
PyYAML。把提交门依赖在可选库上，换一台机器就静默跳过校验。数据量与 YAML 契约
等价，改法同样是「改表 + 重跑」。

本表的每条事实都在本机实测过（2026-12-11），来源写在 `source` 字段里；
没有实测支撑的口径不进表 —— 矩阵里出现无法复现的断言，等于给文档发假绿。
"""

from __future__ import annotations

# 四个 harness —— 用户指定的四家，不多不少。codebuddy / hermes 不进表：
# 本套件没有在那两家上实测过，列进去就是拿没验过的东西冒充支持面。
HARNESSES = {
    "claudecode": {
        "cli": "claude",
        # 四家都读同一个用户级目录，所以安装只有一处落点（S21 逐家比对）。
        "dir_user": "~/.agents/skills",
        "dir_project": ".agents/skills",
        "invoke_model": '`Skill` 工具：`Skill{skill: "pbv-<role>"}`',
        "invoke_user": "`/pbv-<role>`",
        "subagent": {
            "kind": "native",
            "dir_user": "~/.claude/agents",
            "dir_project": ".claude/agents",
        },
        "doc": "harness/claudecode.md",
        "source": "claude 2.1.345：二进制字面量 `~/.agents/skills` / `.claude/agents`；"
        "`claude --help` 有 `--agents <json-or-file>`、`--agent`",
    },
    "codex": {
        "cli": "codex",
        "dir_user": "~/.agents/skills",
        "dir_project": ".agents/skills",
        # codex 没有 `/` 补全：技能名进 prompt 清单，模型自行读 SKILL.md。
        "invoke_model": "prompt 注入的 `### Available skills` 清单，模型按需读 `SKILL.md`",
        "invoke_user": "无 slash 补全（`codex debug prompt-input` 可核对是否进清单）",
        "subagent": {
            # 有原生通道（multi_agent_v1 的 spawn_agent/wait_agent），但没有 agent
            # 定义目录，也没有 config 键 —— 角色只能靠派生提示里的正文承载。
            "kind": "prompt",
            "dir_user": None,
            "dir_project": None,
        },
        "doc": "harness/codex.md",
        "source": "codex-cli 0.177.1：`codex debug prompt-input` 实测 r1=/home/pxy/.agents/skills；"
        "`~/.codex/agents` 不存在、config.toml 无 agents 定义键、`codex agents` 只是会话浏览器",
    },
    "pi": {
        "cli": "pi",
        "dir_user": "~/.agents/skills",
        "dir_project": ".agents/skills",
        # pi 无通用 Skill 工具：技能面由 agent 文件的 skills 白名单决定。
        "invoke_model": "prompt 注入的技能清单 + 子代理 `skills:` 白名单，模型读 `SKILL.md`",
        "invoke_user": "`/skill:pbv-<role>`",
        "subagent": {
            "kind": "native",
            "dir_user": "~/.pi/agent/agents",
            "dir_project": ".pi/agents",
        },
        "doc": "harness/pi.md",
        "source": "pi 1.9.1 + pi-subagents：`pi -p --mode json` 的 system 段实测含 9 个 pbv 技能；"
        "agent 定义 = `~/.pi/agent/agents/**/*.md`，frontmatter `inheritSkills/skills`",
    },
    "opencode": {
        "cli": "opencode",
        "dir_user": "~/.agents/skills",
        "dir_project": ".agents/skills",
        "invoke_model": '`skill({id: "pbv-<role>"})`',
        # `@<id>` 只在整条消息就是一个提及时才注入（2.5.1 实测），所以只写分词形态。
        "invoke_user": "`@pbv-<role>`（整条消息只含该提及）",
        "subagent": {
            "kind": "native",
            "dir_user": "~/.config/opencode/agents",
            "dir_project": ".opencode/agents",
        },
        "doc": "harness/opencode.md",
        "source": "opencode 2.5.1：`opencode api GET /api/skill` 实测返回 9 个 pbv 技能；"
        "`~/.config/opencode/agents/<name>.md` 建文件后 `GET /api/agent` 立刻出现该 id",
    },
}

HARNESS_ORDER = ("claudecode", "codex", "pi", "opencode")

# 只有子代理需要 agent 定义文件。四个经理是常驻 pane 角色（pane 归 runtime，
# 与 harness 正交），给它们生成 agent 文件等于把「一 pane 一身份」拆成两处身份。
AGENT_ROLES = {
    "planE": {
        "desc": "规划设计部门的规划工程师，按 to-spec 起草 spec 草案，只回报不落盘",
        "manager": "planM",
        "writes_files": False,
    },
    "buildE": {
        "desc": "构建实现部门的构建工程师，按工单实施、先红后绿、由本人落 git commit",
        "manager": "buildM",
        "writes_files": True,
    },
    "verifyE": {
        "desc": "验收发布部门的验证工程师，跑 coding standard 与 acc 逐条判定并给读数",
        "manager": "verifyM",
        "writes_files": False,
    },
    "deployE": {
        "desc": "验收发布部门的部署工程师，用 pr 技能提合并请求并跑 CI/CD，不 merge 不 push",
        "manager": "verifyM",
        "writes_files": False,
    },
    "analysisE": {
        "desc": "调研分析部门的调研工程师，单渠道取证并只向 analysisM 回报",
        "manager": "analysisM",
        "writes_files": False,
    },
}

AGENT_ROLE_ORDER = ("planE", "buildE", "verifyE", "deployE", "analysisE")

# 逐角色的外部技能白名单（单一来源）。S20 用它查「技能点名在不在工作流里」，
# pi 的 agent 文件用它生成 `skills:` —— 同一个表，避免两处各写一份。
# 空元组 = 该角色不承担需要外部技能的动作（verifyE / analysisE）。
EXT_SKILLS = {
    "planM": ("grill-with-docs", "grilling", "to-spec"),
    "planE": ("to-spec",),
    "buildM": ("to-tickets", "implement-spec"),
    "buildE": ("implement", "tdd", "code-review"),
    "verifyM": ("code-review",),
    "verifyE": (),
    "deployE": ("pr",),
    "analysisM": ("Brave Search",),
    "analysisE": (),
}

# 生成物目录：`harness/agents/<harness>/pbv-<role>.md`。文件名带角色原名（含大写 M/E），
# 与技能名一致 —— 认不出对应技能的定义文件等于多一份身份来源。S5 对这批文件名
# 开一个精确例外（只认这个目录 + 这个角色集），不把大写放行到全树。
AGENT_DIR_PREFIX = "harness/agents"


def agent_dir(harness: str) -> str:
    return f"{AGENT_DIR_PREFIX}/{harness}"


def agent_path(harness: str, role: str) -> str:
    return f"{agent_dir(harness)}/pbv-{role}.md"


CLAUDE_TOOLS_RO = "Read, Grep, Glob, Bash, Skill"
CLAUDE_TOOLS_RW = "Read, Grep, Glob, Bash, Edit, Write, Skill"
PI_TOOLS_RO = "read, grep, find, ls, bash, contact_supervisor"
PI_TOOLS_RW = "read, grep, find, ls, bash, edit, write, contact_supervisor"


def _pi_skill_list(role: str) -> str:
    names = (f"pbv-{role}",) + tuple(EXT_SKILLS.get(role, ()))
    return ", ".join(names)


def _common_body(role: str) -> list[str]:
    """三家共用的边界要点。加载技能那一句按 harness 分开写，因为三家机制不同。"""
    mgr = AGENT_ROLES[role]["manager"]
    return [
        f"- 只向派发你的 `pbv-{mgr}` 回报，不越级、不向其他 pane 投递。",
        "- 无 pane、无收件箱：不 join、不轮询、不自建工作区或 worktree。",
        "- 权限声明以技能 frontmatter 为准；本文件不新增任何写权。",
        "- 外部技能不可用时标 `[SKILL_UNAVAILABLE]`，改直读其 `SKILL.md` 绝对路径，"
        "不静默跳过。",
    ]


def render_agent(harness: str, role: str) -> str:
    """渲染一个角色的 agent 定义。S22 用同一函数比对磁盘内容，因此任何手改都会露出来。"""
    meta = AGENT_ROLES[role]
    desc = meta["desc"]
    head: list[str]
    body: list[str]

    if harness == "claudecode":
        tools = CLAUDE_TOOLS_RW if meta["writes_files"] else CLAUDE_TOOLS_RO
        head = [
            "---",
            f"name: pbv-{role}",
            f"description: {desc}（claude 命名子代理；由 pbv-{meta['manager']} 派生）",
            f"tools: {tools}",
            "---",
            "",
        ]
        body = [
            f"你是 pbv-{role}。先用 Skill 工具加载 `pbv-{role}` 技能，"
            "按其中「工作流」与「边界」段行事；本文件不重述角色职责。",
        ]
    elif harness == "pi":
        tools = PI_TOOLS_RW if meta["writes_files"] else PI_TOOLS_RO
        head = [
            "---",
            f"name: pbv-{role}",
            f"description: {desc}（pi-coding-agent 命名子代理；由 pbv-{meta['manager']} 派生）",
            f"tools: {tools}",
            "inheritProjectContext: true",
            # 子代理默认继承全量技能清单；白名单模式才是「它只能看到自己该用的那几把」。
            "inheritSkills: false",
            f"skills: {_pi_skill_list(role)}",
            "systemPromptMode: append",
            "---",
            "",
        ]
        body = [
            f"你是 pbv-{role}。pi 无通用 Skill 工具：需要角色正文时读取 "
            f"`pbv-{role}/SKILL.md`，按其中「工作流」与「边界」段行事。",
            f"- `skills:` 白名单只列了 {_pi_skill_list(role)}：名单外的技能对你不存在。",
        ]
    elif harness == "opencode":
        head = [
            "---",
            f"description: {desc}（opencode 子代理；由 pbv-{meta['manager']} 派生）",
            "mode: subagent",
            "permissions:",
            '  - action: "*"',
            '    resource: "*"',
            "    effect: allow",
        ]
        if not meta["writes_files"]:
            # 只读角色不落盘：文件写权从工具层掐掉，而不是只写在散文里。
            # 命令级 deny（禁 `git push`）opencode 侧未坐实，故不写入，交由 S13 口径兜。
            head += ['  - action: "edit"', '    resource: "*"', "    effect: deny"]
        head += [
            "---",
            "",
        ]
        body = [
            f"你是 pbv-{role}。用 `skill({{id: \"pbv-{role}\"}})` 加载技能，"
            "按其中「工作流」与「边界」段行事；本文件不重述角色职责。",
            "- 子代理深度默认 1 层：你不能再派子代理，派活需求回报给经理。",
        ]
    else:
        raise KeyError(f"harness {harness!r} 没有 agent 定义渲染（codex 走 prompt 下发）")

    return "\n".join(head + body + _common_body(role)) + "\n"
