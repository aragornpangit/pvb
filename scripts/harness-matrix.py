#!/usr/bin/env python3
"""PVB 四 harness 矩阵（单一机器来源）。

`check-suite.py` 用本表做 S21（矩阵与差异文档一致）与 S22（子代理定义生成物不漂移），
`gen-harness-agents.py` 用同一份 `render_agent()` 写盘。两边共用一处渲染函数，
是为了不让「生成物」与「校验口径」各说各话 —— 那正是本套件在文档层反复抓的漂移。

为什么是 Python 表而不是 YAML 契约：pre-commit 会跑本目录下的机检，而 YAML 要
PyYAML。把提交门依赖在可选库上，换一台机器就静默跳过校验。数据量与 YAML 契约
等价，改法同样是「改表 + 重跑」。

本表的每条事实都在本机核对过（2026-12-14），来源写在 `source` 字段里；
没有实测支撑的口径不进表 —— 矩阵里出现无法复现的断言，等于给文档发假绿。
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 四个 harness —— 用户指定的四家，不多不少。codebuddy / hermes 不进表：
# 本套件没有在那两家上实测过，列进去就是拿没验过的东西冒充支持面。
HARNESSES = {
    "claudecode": {
        "cli": "claude",
        # 四家都读同一个用户级目录，所以安装只有一处落点（S21 逐家比对）。
        "dir_user": "~/.agents/skills",
        "subagent": {
            "kind": "native",
            "dir_user": "~/.claude/agents",
        },
        "doc": "harness/claudecode.md",
        "source": "claude 2.1.347：二进制字面量 `~/.agents/skills` / `.claude/agents`；"
        "`claude --help` 有 `--agents <json-or-file>`、`--agent`",
    },
    "codex": {
        "cli": "codex",
        "dir_user": "~/.agents/skills",
        "subagent": {
            # 0.177.4 起原生支持 standalone TOML custom agents。
            "kind": "native",
            "dir_user": "~/.codex/agents",
        },
        "doc": "harness/codex.md",
        "source": "codex-cli 0.177.4：`codex features list` 显示 multi_agent_v2 stable=true；"
        "官方手册记载 standalone TOML custom agents（~/.codex/agents）与 [agents] 配置",
    },
    "pi": {
        "cli": "pi",
        "dir_user": "~/.agents/skills",
        "subagent": {
            "kind": "native",
            "dir_user": "~/.pi/agent/agents",
        },
        "doc": "harness/pi.md",
        "source": "pi 1.10.0 + pi-subagents：`pi -p --mode json` 的 system 段实测含 9 个 pvb 技能；"
        "agent 定义 = `~/.pi/agent/agents/**/*.md`，frontmatter `inheritSkills/skills`",
    },
    "opencode": {
        "cli": "opencode",
        "dir_user": "~/.agents/skills",
        "subagent": {
            "kind": "native",
            "dir_user": "~/.config/opencode/agents",
        },
        "doc": "harness/opencode.md",
        "source": "opencode 2.5.1：`opencode api GET /api/skill` 实测返回 9 个 pvb 技能；"
        "`~/.config/opencode/agents/<name>.md` 建文件后 `GET /api/agent` 立刻出现该 id",
    },
}

HARNESS_ORDER = ("claudecode", "codex", "pi", "opencode")

# 只有子代理需要 agent 定义文件。四个经理是常驻 Herdr agent（runtime 身份，
# 与 harness 正交），给它们生成 agent 文件等于把「一 pane 一身份」拆成两处身份。
AGENT_ROLES = {
    "plane": {
        "desc": "规划设计部门的规划工程师，按 to-spec 起草 spec 草案，只回报不落盘",
        "manager": "planm",
        "writes_files": False,
    },
    "builde": {
        "desc": "构建实现部门的构建工程师，按工单实施、先红后绿、按两轴自审并由本人落 git commit",
        "manager": "buildm",
        "writes_files": True,
    },
    "verifye": {
        "desc": "验收发布部门的验证工程师，按 Standards / Spec 两轴检查并跑 coding standard / acc 取证",
        "manager": "verifym",
        "writes_files": False,
    },
    "deploye": {
        "desc": "验收发布部门的部署工程师，用 pr 技能提合并请求并跑 CI 与 staging/preprod CD，不 merge 不 push",
        "manager": "verifym",
        "writes_files": False,
    },
    "analysise": {
        "desc": "调研分析部门的调研工程师，按 research 查一手来源并只向 analysism 回报",
        "manager": "analysism",
        "writes_files": False,
    },
}

AGENT_ROLE_ORDER = ("plane", "builde", "verifye", "deploye", "analysise")

# 逐角色的外部技能白名单（单一来源）。S20 用它查「技能点名在不在工作流里」，
# pi 的 agent 文件用它生成 `skills:` —— 同一个表，避免两处各写一份。
# 空元组 = 该角色不承担需要外部技能的动作；当前只有 verifym。
EXT_SKILLS = {
    "planm": ("grill-with-docs", "grilling", "to-spec"),
    "plane": ("to-spec",),
    "buildm": ("to-tickets", "implement-spec"),
    "builde": ("implement", "tdd"),
    "verifym": (),
    "verifye": (),
    "deploye": ("pr",),
    "analysism": ("Brave Search",),
    "analysise": ("research",),
}

# 生成物目录：`harness/agents/<harness>/pvb-<role>.{md,toml}`。文件名带角色原名，与技能名
# 逐字一致（角色名一律小写：`pvb-plane` / `pvb-buildm`…）—— 认不出对应技能的定义文件
# 等于多一份身份来源。大小写不再需要例外：文件名走 S5 的通用小写规则，
# 「这个目录里该有哪几个角色/后缀」由 S22 判。
AGENT_DIR_PREFIX = "harness/agents"


def agent_dir(harness: str) -> str:
    return f"{AGENT_DIR_PREFIX}/{harness}"


def agent_path(harness: str, role: str) -> str:
    suffix = ".toml" if harness == "codex" else ".md"
    return f"{agent_dir(harness)}/pvb-{role}{suffix}"


CLAUDE_TOOLS_RO = "Read, Grep, Glob, Bash, Skill"
CLAUDE_TOOLS_RW = "Read, Grep, Glob, Bash, Edit, Write, Skill"
PI_TOOLS_RO = "read, grep, find, ls, bash, contact_supervisor"
PI_TOOLS_RW = "read, grep, find, ls, bash, edit, write, contact_supervisor"


def _pi_skill_list(role: str) -> str:
    names = (f"pvb-{role}",) + tuple(EXT_SKILLS.get(role, ()))
    return ", ".join(names)


def _common_body(role: str) -> list[str]:
    """四家共用的边界要点。加载技能那一句按 harness 分开写，因为机制不同。

    只留两条「不写就会出事」的：无 pane 资源边界（S10 呼应）、外部技能缺失时的
    兜底口径（不静默降级）。汇报线与权限以技能为准这两条本可留，但汇报线的 manager
    字段已在本文件编码、权限声明已由 S13 对 9 份 SKILL.md 逐角色比对，散文再写一遍
    是同一事实的第二个来源；S22 又逐字节钉死生成物，删掉不会丢防线。
    """
    mgr = AGENT_ROLES[role]["manager"]
    route = (
        "full 模式向 `pvb-buildm`、lean 模式向 `pvb-planm` 回报。"
        if role == "builde"
        else f"只向派发你的 `pvb-{mgr}` 回报。"
    )
    return [
        f"- {route}",
        "- 无 pane、无收件箱：不 join、不轮询、不自建工作区或 worktree。",
        "- 外部技能不可用时标 `[SKILL_UNAVAILABLE]`；已知路径则直读其 `SKILL.md`，"
        "否则停止并报告缺失，不静默跳过。",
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
            f"name: pvb-{role}",
            f"description: {desc}（claude 命名子代理；由 pvb-{meta['manager']} 派生）",
            f"tools: {tools}",
            "---",
            "",
        ]
        body = [
            f"你是 pvb-{role}。先用 Skill 工具加载 `pvb-{role}` 技能，"
            "按其中「工作流」与「边界」段行事；本文件不重述角色职责。",
        ]
    elif harness == "pi":
        tools = PI_TOOLS_RW if meta["writes_files"] else PI_TOOLS_RO
        head = [
            "---",
            f"name: pvb-{role}",
            f"description: {desc}（pi-coding-agent 命名子代理；由 pvb-{meta['manager']} 派生）",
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
            f"你是 pvb-{role}。pi 无通用 Skill 工具：以 `skills:` 注入的 "
            f"`pvb-{role}` 为角色正文；不可用时读取 "
            f"`~/.agents/skills/pvb-{role}/SKILL.md`。",
            f"- `skills:` 白名单只列了 {_pi_skill_list(role)}：名单外的技能对你不存在。",
        ]
    elif harness == "opencode":
        head = [
            "---",
            f"description: {desc}（opencode 子代理；由 pvb-{meta['manager']} 派生）",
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
            f"你是 pvb-{role}。用 `skill({{id: \"pvb-{role}\"}})` 加载技能，"
            "按其中「工作流」与「边界」段行事；本文件不重述角色职责。",
            "- 子代理深度默认 1 层：你不能再派子代理，派活需求回报给经理。",
        ]
    elif harness == "codex":
        instructions = "\n".join(
            [
                f"你是 pvb-{role}。优先使用 `$pvb-{role}` 技能加载角色正文；"
                f"不可用时读取 `~/.agents/skills/pvb-{role}/SKILL.md`。",
                *_common_body(role),
            ]
        )
        return "\n".join(
            [
                f'name = "pvb-{role}"',
                f'description = "{desc}（codex custom agent；由 pvb-{meta["manager"]} 派生）"',
                'developer_instructions = """',
                instructions,
                '"""',
                "",
            ]
        )
    else:
        raise KeyError(f"harness {harness!r} 没有 agent 定义渲染")

    return "\n".join(head + body + _common_body(role)) + "\n"


def expected_agent_files() -> dict[str, str]:
    """{相对路径: 内容}。四家 harness 都生成本地可发现的子代理定义。"""
    out: dict[str, str] = {}
    for h in HARNESS_ORDER:
        for role in AGENT_ROLE_ORDER:
            out[agent_path(h, role)] = render_agent(h, role)
    return out


def agent_drift() -> list[str]:
    """生成物漂移清单（空 = 一致）。check-suite.py 的 S22 与 gen --check 共用本函数。

    单一实现而非两处各写一份：两边都判「缺文件 / 内容漂移 / 多余文件」三类，
    各写一份时判定口径会独立演化 —— 那正是本套件在文档层反复抓的漂移。
    """
    want = expected_agent_files()
    have: dict[str, Path] = {}
    for h in HARNESS_ORDER:
        d = ROOT / agent_dir(h)
        if not d.is_dir():
            continue
        for p in sorted(d.iterdir()):
            if p.is_file():
                have[p.relative_to(ROOT).as_posix()] = p

    problems: list[str] = []
    for rel in sorted(want):
        p = have.get(rel)
        if p is None:
            problems.append(f"缺文件 {rel}")
        elif p.read_text(encoding="utf-8") != want[rel]:
            problems.append(f"内容漂移 {rel}（与 render_agent() 不一致）")
    for rel in sorted(set(have) - set(want)):
        problems.append(f"多余文件 {rel}（矩阵里没有对应角色/harness）")
    return problems

