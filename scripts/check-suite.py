#!/usr/bin/env python3
"""PVB 套件结构机检。

检查项（`CHECK_IDS` 是唯一清单；本清单与 `README.md` 的编号区间由 S14 互相校验）：
  S1  frontmatter 必含 name/version/description/pane/push_ticket/push_main/merge/commit/pr，且无多余键；version 须等于 SKILL_VERSIONS
  S2  name 必须等于所在目录名
  S3  description 必含「何时使用」「边界」；正文出现正向口径断言必须带否定；口径锚点逐字存在；结论表只许三档
  S4  两块四部门七技能齐全，且不得有未登记目录
  S5  文件名只用 ASCII 小写/数字/点/连字符（固定名、时间戳 T、登记点文件例外）；技能目录只许有 SKILL.md
  S6  不得残留旧品牌与项目专有内容
  S7  SKILL.md 不得复制 CONVENTIONS.md 的命名格式（只许引用）
  S8  SKILL.md 字节预算不超 SKILL_MAX_BYTES
  S9  CONVENTIONS.md 必含各节、门铃写法与「先推票分支」口径；寻址/投递/门铃/委托等硬约束逐字锚定
  S10 子代理不得持有 pane/收件箱；经理不得自称 subagent，且不得出现规范外的 pane/收件箱表述
  S11 部门归属一致；inbox 目录名必须是已定义的四个之一
  S12 经理必声明常驻 Herdr agent 与 <项目名>-<经理名> 命名格式
  S13 权属：frontmatter 声明与正文一致；push_ticket / push_main 分离，merge 只归 planm，commit 只归 builde，pr 只归 deploye；中文自揽写权亦查
  S14 README 的编号区间、变异条数与本脚本 CHECK_IDS / run-negative.py 一致
  S15 CONVENTIONS 的保留字清单与 RESERVED_EXTS 一致
  S16 全角色必以否定形态声明不记录凭据
  S17 出判据的角色在「## 工作流」内必须带负控载重句（逐字锚点 NEG_CONTROL_ANCHORS）
  S18 产品规格只存 spec：全角色声明不写 PRD，且不得出现要求写 PRD 的表述
  S19 任何技能文件不得携带 disable-model-invocation（子代理派生时调不到被引用技能）
  S20 每个角色必须点名自己该用的外部技能（删掉点名等于让 agent 临场猜用哪把工具）
  S21 四 harness 矩阵与各 harness 差异文档一致（版本、唯一安装根、子代理机制）
  S22 子代理定义生成物不漂移（与 harness-matrix.render_agent() 逐字节一致；判定实现在 harness-matrix.agent_drift()，与 gen-harness-agents.py --check 共用）
  S23 README 的 trial 安装不得落进当前项目；多技能选择使用重复 `-s`，且默认安装只写 `~/.agents/skills`

退出码：0 通过；1 有错；2 用法错误。
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# 渲染函数与差异文档共用同一份矩阵，避免「生成物」与「校验口径」各说各话。
_MATRIX_SPEC = importlib.util.spec_from_file_location(
    "pvb_harness_matrix", Path(__file__).with_name("harness-matrix.py")
)
if _MATRIX_SPEC is None or _MATRIX_SPEC.loader is None:
    raise RuntimeError("无法加载 scripts/harness-matrix.py")
M = importlib.util.module_from_spec(_MATRIX_SPEC)
_MATRIX_SPEC.loader.exec_module(M)

# 部门 → {经理, [子代理]}
DEPARTMENTS = {
    "plandpt": ("planm", []),
    "builddpt": ("buildm", ["builde"]),
    "verifydpt": ("verifym", ["deploye"]),
    "analysisdpt": ("analysism", ["analysise"]),
}
MANAGERS = [m for m, _ in DEPARTMENTS.values()]
SUBAGENTS = [s for _, subs in DEPARTMENTS.values() for s in subs]
ROLES = MANAGERS + SUBAGENTS
SKILLS = [f"pvb-{r}" for r in ROLES]

CHECK_IDS = [f"S{i}" for i in range(1, 24)]

SKILL_MAX_BYTES = 5200
DECL_KEYS = ("pane", "push_ticket", "push_main", "merge", "commit", "pr")
REQUIRED_FM_KEYS = {"name", "version", "description", *DECL_KEYS}
PUSH_TICKET_SCOPES = {"false", "current", "lean_fallback"}
PUSH_MAIN_SCOPES = {"false", "true"}
UPPER_NAME_WHITELIST = {"SKILL.md", "README.md", "CONVENTIONS.md", "CHANGELOG.md", "LICENSE"}

# 权属矩阵：唯一来源。S13 逐角色比对 frontmatter 声明与此处期望值。
RIGHTS = {
    "planm": {"pane": "resident", "push_ticket": "lean_fallback", "push_main": "true", "merge": "true", "commit": "false", "pr": "false"},
    "buildm": {"pane": "resident", "push_ticket": "current", "push_main": "false", "merge": "false", "commit": "false", "pr": "false"},
    "builde": {"pane": "none", "push_ticket": "false", "push_main": "false", "merge": "false", "commit": "true", "pr": "false"},
    "verifym": {"pane": "resident", "push_ticket": "false", "push_main": "false", "merge": "false", "commit": "false", "pr": "false"},
    "deploye": {"pane": "none", "push_ticket": "false", "push_main": "false", "merge": "false", "commit": "false", "pr": "true"},
    "analysism": {"pane": "resident", "push_ticket": "false", "push_main": "false", "merge": "false", "commit": "false", "pr": "false"},
    "analysise": {"pane": "none", "push_ticket": "false", "push_main": "false", "merge": "false", "commit": "false", "pr": "false"},
}

# 版本：每个技能独立演进，但值必须与这里一致（S1 校验）。
# 只查 semver 格式时，把版本号悄悄改掉也能过 —— 版本漂移在 diff 里
# 不留痕迹，回滚/回溯时无从判断哪个版本跑过。钉成表后任何升版都必须改这两行，
# 改动就出现在代码 diff 里，而不是悄悄改一个 SKILL.md 的第三行。
SKILL_VERSIONS = {
    "planm": "8.1.0",
    "buildm": "8.1.0",
    "builde": "8.1.0",
    "verifym": "8.1.0",
    "deploye": "8.1.0",
    "analysism": "8.1.0",
    "analysise": "8.1.0",
}

# 外部技能绑定与角色职责是契约，必须像 RIGHTS 一样逐角色钉死。
EXPECTED_EXT_SKILLS = {
    "planm": ("grill-with-docs", "grilling", "to-spec"),
    "buildm": ("to-tickets", "implement-spec"),
    "builde": ("implement", "tdd"),
    "verifym": (),
    "deploye": ("pr",),
    "analysism": ("Brave Search",),
    "analysise": ("research",),
}

# 文件名保留字：与 CONVENTIONS.md「文件名」节点名清单一一对应（S15 校验）
RESERVED_EXTS = ["acc", "analysisreport", "ticket", "vrf", "bld"]

# 出判据的角色必须讲负控（CONVENTIONS「验证语义」：判据 = 命令 + 预期 rc + 读数 + 负控）
NEG_CONTROL_ROLES = ("planm", "buildm", "builde", "verifym")

# 负控锚点：每个出判据角色在「## 工作流」里承载负控义务的那一句，逐字。
# 只查「负控」二字时，删掉承载义务的那一句、别处留个「负控」仍绿（审计实测：
# buildm 删掉「每条判据的负控必须真红」后，下一行「改门时负控由本部门落地」还带关键词）。
# 与 CANON_RULINGS 同样的取舍：改写这几句要同步改本表，这正是期望行为。
NEG_CONTROL_ANCHORS = {
    "planm": "关键读数 + 负控",
    "buildm": "每条判据的负控必须真红",
    "builde": "负控必须真红，并给反向读数",
    # 只锚「验负控」三个字时，「**尽量验负控**」照样含它（探针实测逃逸）。
    # 锚到加粗的步骤名 + 冒号：改成「尽量验」「有空再验」都不可能再命中。
    "verifym": "**验负控**：",
}

# 派 verifydpt 之前票分支必须已推；full 由 buildm 推，lean 由 planm 代推（S9/S13 校验）
PLAN_PUSH_ORDER = "先推票分支"
BUILDE_REPORT_ANCHOR = "spec 不符回报派生经理：full 模式为 `pvb-buildm`，lean 模式为 `pvb-planm`"
MANUAL_PASS_ANCHOR = (
    "| PASS | 每条机检 acc 都真跑过且 rc 符合预期；每条 MANUAL acc "
    "都有完整执行证据；所有负控真红 |"
)
MANUAL_CONVENTION_ANCHOR = (
    "- `MANUAL` 不是 PASS 豁免：必须记录执行者、步骤、预期/实际观察、"
    "`MANUAL-NEG` 反向场景与证据路径；未执行或证据不全记 INCONCLUSIVE。"
)

# 外部技能绑定：单一来源是 `harness-matrix.EXT_SKILLS`（pi 的 agent 文件也用它生成
# `skills:` 白名单）。删掉点名不会有任何报错——agent 照旧能干活，只是改用自己习惯的
# 做法（不拆票、不先红后绿、不跑两轴评审），产物形态随之漂移。
# 空元组 = 该角色不承担需要外部技能的动作；当前只有 verifym。

# 非技能目录：不参与 S4 的未登记目录判定
# harness/ 是生成物目录（子代理定义 + 差异文档），不是技能，由 S21/S22 单独校验。
NON_SKILL_DIRS = {"scripts", "harness", "diagrams"}
SKIP_PARTS = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    "__pycache__",
}

# 旧品牌 / 项目专有残留（在技能正文里出现即错）
FORBIDDEN_PATTERNS = [
    (re.compile(r"\bpba-(planner|builder|analyst)\b"), "旧技能名 pba-*"),
    # 中文紧邻字母时 \\b 不成立（「旧品牌pba上手」实测逃检），与 A6f 修法一致。
    (re.compile(r"(?<![A-Za-z])pba(?![A-Za-z])", re.IGNORECASE), "旧品牌 pba"),
    (re.compile(r"(?<![A-Za-z])dmt(?![A-Za-z])", re.IGNORECASE), "旧项目名 dmt"),
    (re.compile(r"\bapt-(planner|builder|dir|dm|de|am|ae|te|pde|reviewer)\b"), "apt 专有角色名"),
    (re.compile(r"/home/pxy/skills/(apt|apdt|pba)-"), "硬编码他人仓库路径"),
    (re.compile(r"\bworktree\.sh\b"), "apt 专有脚本名"),
    (re.compile(r"\bcheck-apt\.sh\b|\bcheck-closure\.sh\b|\brun-negative\.sh\b"), "apt 专有脚本名"),
    # `\b` 在「A6f」这种「字母+数字+字母」的串里两侧都不成立（数字与字母间、
    # 中文与字母间相邻都不是边界），所以原写法 `\bA1[0-9]\b` 一个都抓不到，
    # 「参照 A6f 机检」实测逃检。改用 lookaround 锚定非 ASCII 字母边界。
    (
        re.compile(r"(?<![A-Za-z])A(?:[1-9]|1[0-2])[a-z]?(?![A-Za-z0-9])"),
        "apt 专有机检编号",
    ),
]

# 命名格式：必须只出现在 CONVENTIONS.md。
# 判定条件是「像产物文件名」而不是「任意 .md」：含占位符、时间戳，或保留字点号段。
_EXT_ALT = "|".join(RESERVED_EXTS)
FILENAME_TOKEN = re.compile(
    rf"`[^`\n]*(?:\{{[^`\n]*\}}|\d{{6}}T\d{{4}}|\.(?:{_EXT_ALT}))[^`\n]*\.md`"
)
# 裸写的命名格式（不带反引号）同样是复制：格式一旦在两处，改一处必漂。只用于
# 技能文件（CONVENTIONS 才是它该在的地方），且必须同时出现占位符与 .md 才判。
FILENAME_BARE = re.compile(r"\{[A-Za-z-]+\}[^\s`|]{0,24}\.md")

CONVENTIONS_SECTIONS = [
    "## 组织",
    "## 执行模式（full / lean）",
    "## 产物链（spec 驱动，单向）",
    "## 文件名（唯一格式，不得自创第二种）",
    "## 通信协议（经理之间两步，缺一不可）",
    "## 寻址（Herdr 现查，命中必须恰为 1 个）",
    "## 验证语义（verifym 与 planm 共用的判据口径）",
]

# CONVENTIONS.md 里承载硬约束的短句，逐字锚定（S9 校验）。
# 光查「含某一节、含某个关键词」时，把「命中必须恰为 1 个，不许猜」改成
# 「命中多个取第一个」照样绿（审计实测）——它是寻址纪律的载重句，删改须显形。
CONVENTIONS_ANCHORS = [
    "## 寻址（Herdr 现查，命中必须恰为 1 个）",
    "运行时前置：Herdr 主路径必须在 Herdr-managed pane 内执行 `test \"${HERDR_ENV:-}\" = 1`；Orca 次路径必须先解析 `ORCA_CLI_COMMAND`、`orca-dev`、Linux `orca-ide` 或 `orca`，并用 `<ORCA> status --json` 验证。禁止在 Linux 直接运行裸 `/usr/bin/orca`，也禁止在未验证时跨 runtime 猜 target。",
    "- Herdr 通过 `agent prompt`、Orca 通过 `orchestration send` 向经理投递；`pane send-text` / `terminal send` 只用于 shell、REPL 或明确的人工诊断。",
    # 删掉这句只剩「经理之间两步」，门铃就从「提示」变成「工单本身」，
    # 收件人可直接照门铃文字开工 —— 审计实测逃逸。
    "- 收件人必须在开工前读 inbox 原件，**不接受只凭门铃文字开工**。",
    # 委托调研的收件人是 Herdr agent 名而不是技能名：写成技能名时寻址失败。
    "- planm 委托 analysism 调研时，收件人是 Herdr agent 名 `<项目名>-analysism`（带项目前缀），不是技能名。",
    "lean profile 固定为 `planm + builde + verifym` 三角色；`deploye` / `buildm` / `analysism` 按需启用。",
    "lean 下 builde 直接向 planm 回报；独立票 ≥2 或出现验证返工需返工时，必须启用 buildm 或升级 full；单票且无并行协调才保持 lean 三经理直跑。",
    "full 模式由 buildm 推当前票分支后直接投递 `docs/inbox/verifym/`，lean 模式由 planm 代推并派 verifym；planm 不再转派，buildm 只向 planm 回报一次证据摘要。",
    "常规门铃默认异步：写入 inbox 后调用 `herdr agent prompt` 但不带 `--wait`；只有用户明确要求当前回合结果或存在硬依赖时，才可显式等待。",
    "一次派发写全（目标、范围、判据/工单、分支与基点 SHA、证据落点、回报格式），收件人直接开工，不回复「已收到」；只有缺信息才提问，回复即给结论或读数。",
    "**证据单一来源与批量交接**：原始读数、日志与报告只落在本部门报告目录或 `docs/build/` 原件，inbox 只引用路径不重复粘贴；同一波次或里程碑的多票交接可合并为一份 inbox（逐票分节）并只响一次门铃，单票仅在需立即并行验证时逐票通知。",
    "状态件是异步里程碑记录，不承担锁或确认机制；planm 按阶段批量更新，任何人不得为等待状态确认阻塞主线。",
    "门不重复跑：builde 跑定向门与单测，buildm 只核 diff / commit / 证据完整性（缺失、含糊或触及共享门才定向复核），verifym 是唯一权威验收；planm 合并后仅跑跨票受影响集成测试或冒烟，无跨票影响则跳过，不重跑单票 acc 与全量矩阵。",
]

# 越权授予：按 token 逐个查。未获授权的角色，任何提到该 token 的分句都必须带否定词，
# 这样「允许 push、可以 merge」「由本角色执行 push」这类扩权表述都跑不掉。
NEG_TOKEN_PAT = r"不[^。；\n]{{0,12}}{token}"

# 正向断言：判定口径反转用。窗口只取命中前 2 字 —— 更宽的窗口实测无效：
# 审计时「一段都没跑时记为 PASS」的「没」在 6 字外仍被算作否定，判据被反转却放行。
# 依赖邻字仍是启发式，所以真正兜底的是 CANON_RULINGS 的逐字锚点。
POSITIVE_CLAIM = re.compile(
    r"(?:降级为|降级成|可降级|降级按|记作通过|算作通过|视为通过|视为 ?PASS"
    r"|可判 PASS|算 PASS|按 ?PASS ?处理|按通过处理|判成 ?PASS|当作 ?PASS"
    r"|记为 ?PASS|记为通过|算通过"
    # 「可记通过」「视情况可记 PASS」是同一反转的另一种说法：上面只枚举
    # 「记为/记作」，换成「可记」就绕过了（审计实测逃逸）。
    r"|可记(?:为|作)?\s*(?:通过| ?PASS))"
)
CLAIM_NEG_WINDOW = 2

# 关键判据的逐字锚点：口径是契约，改口径必须先改锚点文本，改文本就会被 diff 看见。
# 这一层不依赖措辞启发式——想反转语义就只能动这几个字符串，动一个就 FAIL。
# 锚点取整句而不是关键词：只锚「先推票分支」时，「先推票分支之外的做法也可」
# 这种弱化句仍带关键词，实测逃检；整句锚死后弱化必然要改字。
CANON_RULINGS = {
    "pvb-verifym/SKILL.md": [
        # 结论表三行名与判据同样载重：把「INCONCLUSIVE」改叫「待定」，表还在、
        # 语义却已不在，纯字面关键词检查抓不到。
        MANUAL_PASS_ANCHOR,
        "| FAIL | 任一机检 acc 的 rc 不符 / MANUAL-NEG 反向观察失败 / 负控不红 / 应跑未跑但可判定 |",
        "| INCONCLUSIVE | MANUAL 未执行或证据不全 / 环境缺失 / 一段都没真跑过——**不得降级为 PASS** |",
        "应执行却跳过 = 证据缺口，记 FAIL 或 INCONCLUSIVE，不记 PASS。",
        "实现/门/测试缺陷在 full 模式直接写 `docs/inbox/buildm/`；lean 模式只向 planm 写 `dispatch-builde` 请求并异步唤醒，planm 不得重新解释或等待审批。",
        "**并行取证**：锁定 HEAD 后按独立 acc 域并行执行本地 Standards / Spec、acc 与负控（独立域 ≥2 时并行分批），同时按需派生 `pvb-deploye` 跑 PR、CI 与 staging/preprod CD；本地检查不等待流水线，禁止先等一边再派另一边。lean 模式需要流水线时才派生 deploye。",
        "**唯一落盘**：本部门证据统一由 verifym 写入 `docs/verify/` 原件；deploye 只回报原始读数，不写仓内证据文件；inbox 只引用原件路径。",
        "**增量复验**：返工按新 HEAD 只重验受影响 acc、负控与受影响门；未受影响 acc 复用上次一手读数并注明基线 SHA，受影响范围不明时退回全量。",
    ],
    # 「不判 PASS」「不代提交」这类否定句是被删就放宽的载重句：删掉它不会
    # 留下任何正向断言，S3 的 POSITIVE_CLAIM 无从触发，故一并钉成锚点。
    "pvb-buildm/SKILL.md": [
        "**不判 PASS**：自己的读数是口供，PASS 由 verifym 判。",
        "不符退回重做，不代改、不代提交。",
        # 并行度必须服从真实工作单元数，不得用固定人数制造空转或过度拆分。
        "**无依赖的工单全部并行派发，不设固定最低子代理数**",
        "收到 verifym 的缺陷 inbox 后直接追加/重开 ticket，不等待 planm 转述；spec/判据争议才停并升级 planm。",
        # 推送权不是布尔扩权：buildm 只能发布当前票分支，main 合流仍归 planm。
        "**只推当前票分支**：只能执行 `git push origin <当前票分支>`",
        # 全量验证归 verifym，buildm 不再重复跑门。
        "**核对证据，不重复跑门**",
        "远端 ref 就绪后，把实施记录原件留 `docs/build/`，只把回执写 `docs/inbox/verifym/`（引用原件）并异步通知 verifym；不再抄送 planm、不等 planm 转派。",
    ],
    "pvb-builde/SKILL.md": [
        BUILDE_REPORT_ANCHOR,
    ],
    "pvb-analysise/SKILL.md": ["不判 PASS、不裁决"],
    "pvb-planm/SKILL.md": [
        "**先推票分支再派验证**",
        "**直接起草 spec**",
        "**只核证据**",
        "`push_ticket` 仅在 lean 模式 buildm 缺席时作为兜底；full 模式当前票分支只由 buildm 推送。",
        # 票分支发布可分给 buildm；main 合流与主线推送仍必须由 planm 独占。
        "**合流与主线推送只属 planm**",
        # 整句锚定：只锚「不代 commit」会撞上句内的顿号，被 _first_open_tail 判成
        # 「追加例外」。锚整句后，任何删改都会连带改变锚点文本。
        "不编辑实现文件、不代 commit、不改判据凑绿、不跑 CI/CD、不判 PASS"
        " —— 实现归 builddpt，验收与流水线归 verifydpt，结论权也不在本部门。",
        "**不写 PRD**",
    ],
    "pvb-deploye/SKILL.md": [
        "**只提交合并请求，不自己 merge、不自己 push**",
        "**不得拥有 pane、收件箱或句柄**；生产发布与回滚不在授权范围，只出清单。",
        "**不写 `docs/verify/`**；由 verifym 唯一落盘。",
    ],
    "pvb-analysism/SKILL.md": [
        "**最小充分证据集**：先选能回答问题的最少来源，官方文档优先；默认 1–2 个独立来源，结论有争议或涉及用户经验时才扩到 3 个以上。",
        "**单来源由本经理直接取证**，不派生 analysise；≥2 个独立取证单元才派生 `pvb-analysise` 并行，不按固定九渠道铺满；",
    ],
    "CONVENTIONS.md": [
        "时序：**先推票分支**，再由 verifydpt 取托管 CI 证据。",
        "一段都没真跑过 → INCONCLUSIVE，**不得判 PASS**。",
        "产品规格只保存为 spec 文档，**不写 PRD**。",
        "无依赖工单全部并行派发，但不设固定最低 builde 数量；并行度等于真实独立工作单元数。",
        "分析调研按需启用：仅在外部证据、技术选型或独立审计确有需要时进入 analysisdpt。",
        "被外部技能带进来的 `disable-model-invocation` 字段须先从其 frontmatter 删除",
        "返工增量复验：以 `verify_head_sha` 固定上次一手读数；HEAD 变化后只重验受影响 acc、负控与受影响门，未受影响 acc 复用上次读数并标注基线 SHA；受影响范围不确定时退回全量。",
        MANUAL_CONVENTION_ANCHOR,
    ],
}

# 自指扩权：本角色/我 + 写动词。只认命令形态（git push）抓不到「合并由本角色执行」
# 这类中文改写 —— 审计实测的逃逸点就是它。限定自指词，避免误杀「实施与 commit
# 都在本部门」这种合规表述（commit 权确实在 builddpt，只是不在 buildm 手里）。
# `提交 PR` / `PR 提交` 是 deploye 的合法职责，不能算自揽 git 写权，故排除。
# 「让权」：commit 权持有者把 commit 推给别人做。SELF_GRANT 只认自指（本角色干
# 什么），对反向的「commit 由 buildm 代做」完全无感；WRITE_VERB 分支又因为分句里
# 没有分支/自指语境被跳过，commit: true 的角色还会让越权检查 continue 掉 —— 实测
# 探针里这句改完机检全绿。所以对 commit 权持有者单独反查「由 <第三方> 做/代」。
COMMIT_TOKEN = re.compile(r"commit|(?<!PR )提交(?!\s*(?:PR|pr|合并请求))")
COMMIT_DELEGATE = re.compile(
    r"(?:由|交(?:给|由)?|让|请|托(?:由)?)\s*(?:pvb-)?"
    r"(?:buildm|planm|verifym|analysism|verifydpt|plandpt|analysisdpt|他人|别人|对方|经理)"
    r"|代\s*(?:commit|提交|做|办)"
    r"|(?:commit|提交)[^，。；\n]{0,12}(?:由|交给|让)\s*(?:pvb-)?"
    r"(?:buildm|planm|verifym|analysism|他人|别人|对方)"
)
SELF_GRANT = re.compile(
    r"(?:本角色|本技能|本经理|我)[^。；\n]{0,8}(?:push|merge|commit|推送|合并|合流"
    r"|(?<!PR )提交(?!\s*(?:PR|pr|合并请求)))"
    r"|(?:push|merge|commit|推送|合并|合流|(?<!PR )提交(?!\s*(?:PR|pr|合并请求)))"
    r"[^。；\n]{0,8}(?:本角色|本技能|本经理)(?![^\n]*部门)"
)

# PR 权限：提交合并请求只归 deploye（S13 的 pr 键）。提到 PR 的分句要么是否定，
# 要么点名 deploye / verifydpt（派它的经理）。
PR_TOKEN = re.compile(r"`pr`|(?:提|提交|发起|开)\s*(?:PR|合并请求)")
PR_OWNER_OK = re.compile(r"deploye|verifydpt")

# 经理正文自称子代理（经理合法提到「本部门下辖子代理」不算，必须有自指动词）
SELF_SUBAGENT = re.compile(
    r"(?:本经理|本角色|本技能|本文件|我)[^。；\n]{0,6}(?:是|属于|为)[^。；\n]{0,4}(?:subagent|子代理)",
    re.IGNORECASE,
)

# pane / 收件箱的授予判定：按分句切分，句内没否定词即视为授予
CLAUSE_SPLIT = re.compile(r"[。；;\n]")
NEG_WORDS = ("不", "无", "没", "非", "禁")

# 含否定字却不是否定的词。「调试时打印 token 无妨」里那个「无」让整分句被判成
# 否定，S16 的分句判据当场失效（探针实测 rc=0）。判否定前先把这些词剔掉。
NEG_FALSE_FRIENDS = ("无妨", "无碍", "无虞")


def _negated(clause: str) -> bool:
    for w in NEG_FALSE_FRIENDS:
        clause = clause.replace(w, "")
    return any(n in clause for n in NEG_WORDS)
RESOURCE_WORDS = ("pane", "收件箱")

# 经理侧的 pane/收件箱纪律：查的是**占有声明**，不是「提到了 pane」。
# 早先版本用白名单（常驻/命名/否定以外的 pane 句子一律 FAIL），实测对合法描述句
# 大面积误报：「读 planm 发到 pane 的消息」「给 agent 名 analysism 的经理发消息」
# 都会被判成越权。真正要拦的是两类占有：本经理多持/另开 pane，和经理代收子代理的
# 收件箱。所以改成「占有动词 + 自指」的双 token 合取，按 ，、；。 细分句判定，
# 并沿用前置否定窗口（「子代理不得持有 pane」不算占有）。
PANE_GRANT_VERB = re.compile(
    r"持有|拥有|占用|各(?:开|持|给)|再开|新开|开一个|分配|代持|代管"
)
INBOX_GRANT_VERB = re.compile(
    r"代收|统一收|集中收|代为收取|抄送|持有|代管|管理收件箱|分配收件箱"
    # 无「收件箱」后缀的换词形态：「子代理的收件箱由本经理分配」实测逃逸。
    r"|分配|指派|统一|集中|接收|保管|汇总收"
)
# 写权反查用的更细分句：中文长句里逗号常常并列两件事
# （「main 推送由本部门执行，合流归 planm」），只按句号切会让后半句的合规
# 归属豁免前半句的自揽，实测逃逸。
SUB_CLAUSE_SPLIT = re.compile(r"[。；;，,：:\n]")
# 分句必须提到这些词才算 git 写权语境，否则「合并两个去重分支」这类普通动词会误报。
# tag 必须在内：「验证通过后可直接 push tag」不含分支/远端字样，实测逃检。
GIT_CONTEXT = re.compile(r"分支|主干|main|master|远端|remote|ref|tag|标签")
# 自称部门也算写权语境：「推送由本部门代理」没有分支/主干字样，但毫无疑问是自揽
SELF_DEPT = re.compile(r"本部门|本部|本处|本组|我方|我们")
# 「自行 merge」「亲自 push」同样没有分支/部门字样，却是最直白的自揽写法
# （实测逃逸：deploye 的边界句被改成「提交合并请求，通过后自行 merge」仍一路绿灯）。
SELF_ACT = re.compile(r"自行|亲自|自主|直接(?=merge|push|合并|推送)")
# 中文写动词；前缀「待/已/未」的是状态名词（「待推送的 ref」），不在此列。
# 发布/回滚/tag 也算：它们同属「越过四权分立直接对外」，只是换了对方系统。
WRITE_VERB = re.compile(
    # 「合并请求」是 deploye 的合法产物（提 PR），不是 git merge，须排除；
    # 否则 deploye 那句「对该票分支提交合并请求」被判成自揽合流权（实测误报）。
    r"(?:待|已|未)?(?:推送|推(?:分支|ref)|合流|合并(?!请求)|push|merge)|发布|回滚|\btag\b|标签"
)
PUSH_VERB = re.compile(r"(?:待|已|未)?(?:推送|推(?:分支|ref)|push)")
MERGE_VERB = re.compile(r"(?:待|已|未)?(?:合流|合并(?!请求)|merge)")
PUSH_SCOPE_VERB = re.compile(
    r"push|推送|推(?=\s*(?:main|master|主干|主线|分支|ref|tag|标签|全部|其它|其他))"
)
FORCE_PUSH = re.compile(r"--force\b|force\s+push|force-push", re.IGNORECASE)
ALL_REFS_PUSH = re.compile(r"--all\b|--mirror\b|--tags\b")

# commit 不能进上面的写动词表：builde 有 commit 权，且「commit SHA」「提交 SHA」
# 这类证据名词满天飞，一放进去就 7 条误报（实测）。只锁真正的越界形态：
# merge:false 的角色把 commit 直接指向 main/主干（绕过合流权）。
MAIN_TARGET = re.compile(r"main|master|主干|主线")
COMMIT_VERB = re.compile(r"(?:待|已|未)?(?:commit|提交)(?!\s*SHA)")
# 明确把写权归属给 planm 的分句视为合规（技能名常带 pvb- 前缀与反引号）
ATTRIB_OK = re.compile(r"(?:只属|都归|归|交由|由)\s*[`\"]?(?:pvb-)?planm")

# 写权共享形态：main 的合流与主线 push 是 planm 排他权，写成「由 planm 与
# verifydpt 共同执行」「planm 与 buildm 一并负责」就等于把排他权降级成共享权。
# 票分支 push 已有独立的 ticket 作用域，不能拿这句把合法分工一并判错。
# 排他写权的第二种漏法：主语仍是 planm，但把动作委托出去
# （「也可让 verifydpt 代推」）。共享形态覆盖不到这种语序。
DELEGATE_WRITE = re.compile(
    r"(?:让|由|交(?:给|由)?|请|托(?:由)?|委托)\s*(?:pvb-)?"
    r"(?:verifydpt|builddpt|analysisdpt|verifym|buildm|analysism|他人|别人)"
    r"[^。；\n]{0,10}(?:推|合流|合并|merge|push)"
    r"|代\s*(?:推|合并|合流|push|merge)"
    # 语序反过来：「合流可委托 verifym 代办」。上半条要求委托词在动作前，
    # 这句动作在前，planm 的排他权照样被外包（探针实测 rc=0）。
    r"|(?:推|合流|合并|merge|push)[^。；\n]{0,10}"
    r"(?:委托|让|交由|交给|请|托)\s*(?:pvb-)?"
    r"(?:verifydpt|builddpt|analysisdpt|verifym|buildm|analysism|他人|别人)"
)
SHARED_WRITE = re.compile(
    r"(?:与|和|及|、)\s*[^，。；\n]{0,12}?(?:共同|一并|一起|联合|分别|分担|共担|共管|协同|协作|配合|代理|代为)"
    r"|(?:共同|一并|联合|分别)\s*(?:执行|负责|承担|持有)"
    r"|与\s*(?:pvb-)?(?:verifydpt|builddpt|analysisdpt|verifym|buildm|analysism)\s*(?:共同|一并|一起)"
)

# 凭据声明必须是否定形态：关键词在场不等于禁止在场（「可记录 PAT 以便复跑」）。
CREDENTIAL_NEG = re.compile(r"(?:不|禁|勿|避免)[^。；\n]{0,14}(?:凭据|PAT)")

# PRD 反向断言：规格要求「产品规格只存 spec，不写 PRD」。
# 只查「不写 PRD」在不在时，把某角色改成「写 PRD 为主」仍然绿（另一半判据在场）。
POSITIVE_PRD = re.compile(
    r"(?:写|产出|输出|维护|提交|归档|另立|另出|另写|另存|另起|再出|另有|出|准备|提供|编制)"
    r"\s*(?:一份|一个)?\s*(?:PRD|prd)"
)

# 换名字另立平行规格：实测逃逸点是「不写 PRD，但另出一份规格书与 spec 并行」——
# PRD 这三个字确实没写，产品规格却从此有两份来源，spec 的 acc 不再是唯一判据。
# 只枚举 PRD 一个词等于只堵住一个名字，故连「另立/另出…规格|文档|方案」与
# 「与 spec 平行」两种形态一起查，仍以否定窗口放行合规的反面声明。
PARALLEL_DOC = re.compile(
    r"(?:另立|另出|另写|另存|另起|再出)\s*(?:一份|一个)?\s*(?:规格|文档|需求|方案|说明书|PRD|prd)"
    r"|与\s*spec\s*平行"
)

# S19：被引用的 mattpocock 技能若带 disable-model-invocation，只能人工 `/` 调起，
# 子代理派生时调不到，工作流静默退化成「agent 自己瞎猜」。
# 判定按 **YAML 键行**（`disable-model-invocation:` 起行）而不是「字段名出现过」：
# README / CONVENTIONS 里讲规则时必然要写出这个字段名，按出现次数判会把说明文字
# 判成违规，逼着文档不敢点名 —— 而真正有害的形态只有一种：它作为 frontmatter 的键
# 被写在某个技能文件里。键行判定既拦得住真注入，也允许文档直呼其名。
DISABLE_FIELD = "disable-model-invocation"
# YAML 允许引号包键名：`"disable-model-invocation": true` 与裸键等价，
# 只认裸写时带引号就逃（探针实测）。
DISABLE_KEY_LINE = re.compile(
    # 前缀允许 markdown 表格分隔符与列表符：`| disable-model-invocation: true |`
    # 这种行不是 frontmatter，但同样是在教人把这个键写上去，一并拦。
    rf"^\s*(?:\|\s*)?(?:[-*]\s*)?[\"']?{DISABLE_FIELD}[\"']?\s*:", re.M
)

# 文件名里唯一允许的大写 T 必须构成完整时间戳，且不能嵌在普通单词中。
TIMESTAMP_TOKEN = re.compile(r"(?<![a-z0-9])\d{6}T\d{4}(?![a-z0-9])")
LOWERCASE_NAME = re.compile(r"\.?[a-z0-9]+(?:[.-][a-z0-9]+)*")
DOT_FILE_WHITELIST = {".gitignore", ".gitlab-ci.yml"}

# 文档里写「六键」「四部门」这类计数时用的中文数字（S6 用它比对「N 键」）
CN_NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九"}


class Report:
    """错误与 ok 分节缓冲：本节只要出过错，ok 行就不许再打绿。"""

    def __init__(self) -> None:
        self.errors: list[str] = []
        self._pending: list[str] = []

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def ok(self, msg: str) -> None:
        self._pending.append(msg)

    def flush(self, before: int) -> None:
        bad = len(self.errors) > before
        for msg in self._pending:
            if bad:
                print(f"  !!   {msg}（本节有 FAIL，此结论不成立）")
            else:
                print(f"  ok   {msg}")
        self._pending.clear()


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---\n", 4)
    if end < 0:
        return {}, text
    block = text[4:end]
    body = text[end + 5 :]
    fm: dict[str, str] = {}
    for line in block.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
        if m:
            fm[m.group(1)] = m.group(2).strip()
    return fm, body


def _section(body: str, title: str) -> str:
    """取 `## <title>` 节正文（到下一个 `## ` 或文末）。缺节返回空串。"""
    m = re.search(rf"^## {re.escape(title)}\s*$(.*?)(?=^## |\Z)", body, re.M | re.S)
    return m.group(1) if m else ""


def filename_ok(name: str) -> bool:
    """文件名合规判定：白名单固定名、完整时间戳与登记点文件例外。

    角色名一律小写（`pvb-builde` / `pvb-buildm`…），子代理定义生成物
    `harness/agents/<harness>/pvb-<role>.{md,toml}` 不再需要大写例外——它当初存在只是
    为了放行 `pvb-planE` 这种大小写混写的角色名。角色集是否越界由 S22 判，
    文件名格式这里照常小写。
    """
    if name in UPPER_NAME_WHITELIST or name in DOT_FILE_WHITELIST:
        return True
    if name.startswith("."):
        return False
    normalized = name
    if "T" in name:
        if TIMESTAMP_TOKEN.search(name) is None:
            return False
        normalized = TIMESTAMP_TOKEN.sub("0", name)
    return LOWERCASE_NAME.fullmatch(normalized) is not None


def check_structure(rep: Report) -> None:
    for skill in SKILLS:
        if not (ROOT / skill).is_dir():
            rep.err(f"S4 缺少技能目录 {skill}/")
        elif not (ROOT / skill / "SKILL.md").is_file():
            rep.err(f"S1 {skill}/SKILL.md 不存在")
    for p in sorted(ROOT.iterdir()):
        if not p.is_dir() or p.name.startswith(".") or p.name in NON_SKILL_DIRS:
            continue
        if p.name not in SKILLS:
            rep.err(f"S4 未登记目录 {p.name}/（技能须登记进 DEPARTMENTS，或加进 NON_SKILL_DIRS）")
    if not (ROOT / "CONVENTIONS.md").is_file():
        rep.err("S9 CONVENTIONS.md 不存在")
    if not (ROOT / "README.md").is_file():
        rep.err("S14 README.md 不存在")
    if not rep.errors:
        rep.ok(f"S4 两块四部门七技能齐备（{len(SKILLS)} 个），无未登记目录")


def check_skill(skill: str, rep: Report) -> None:
    f = ROOT / skill / "SKILL.md"
    if not f.is_file():
        return
    text = f.read_text(encoding="utf-8")
    size = len(text.encode("utf-8"))
    if size > SKILL_MAX_BYTES:
        rep.err(f"S8 {skill}/SKILL.md 超预算 {size} > {SKILL_MAX_BYTES}B")

    fm, body = parse_frontmatter(text)
    missing = REQUIRED_FM_KEYS - set(fm)
    extra = set(fm) - REQUIRED_FM_KEYS
    if missing:
        rep.err(f"S1 {skill} frontmatter 缺 {sorted(missing)}")
    if extra:
        rep.err(f"S1 {skill} frontmatter 多余键 {sorted(extra)}（键集是契约，新增须同步 REQUIRED_FM_KEYS）")
    if fm.get("push_ticket") not in PUSH_TICKET_SCOPES:
        rep.err(
            f"S1 {skill} push_ticket={fm.get('push_ticket')!r} 非法"
            f"（只允许 {sorted(PUSH_TICKET_SCOPES)}）"
        )
    if fm.get("push_main") not in PUSH_MAIN_SCOPES:
        rep.err(
            f"S1 {skill} push_main={fm.get('push_main')!r} 非法"
            f"（只允许 {sorted(PUSH_MAIN_SCOPES)}）"
        )

    if fm.get("name") != skill:
        rep.err(f"S2 {skill} name={fm.get('name')!r} 与目录名不符")

    desc = fm.get("description", "")
    for part in ("何时使用", "边界"):
        if part not in desc:
            rep.err(f"S3 {skill} description 缺「{part}」")
    # description 是加载时唯一被读到的部分，边界段必须至少有一条否定约束。
    # 只查「边界」二字出现过，等于允许「边界：本角色权限很大」这种空壳（实测）。
    boundary_seg = desc.split("边界", 1)[1] if "边界" in desc else ""
    if boundary_seg and not any(n in boundary_seg for n in NEG_WORDS):
        rep.err(f"S3 {skill} description 的边界段没有任何否定约束（边界须写「不做…」）")
    if not re.fullmatch(r"\d+\.\d+\.\d+", fm.get("version", "")):
        rep.err(f"S1 {skill} version 非 semver: {fm.get('version')!r}")
    elif SKILL_VERSIONS.get(skill[len("pvb-") :]) != fm.get("version"):
        rep.err(
            f"S1 {skill} version={fm.get('version')!r} 与 SKILL_VERSIONS "
            f"{SKILL_VERSIONS.get(skill[len('pvb-') :])!r} 不一致（升版须同时改脚本表）"
        )

    # 「不得降级为 PASS」「不记作通过」这类口径反转，字面存在性检查抓不到，
    # 改查正向断言前紧邻处有无否定词。窗口只取 2 字：上句的「没真跑过」会把
    # 下一句的「可降级为 PASS」误判成已否定 —— 这是负控回归实测出的假阴性。
    for m in POSITIVE_CLAIM.finditer(body):
        window = body[max(0, m.start() - CLAIM_NEG_WINDOW) : m.start()]
        if not any(n in window for n in NEG_WORDS):
            rep.err(
                f"S3 {skill} 出现未否定的正向断言 "
                f"{body[max(0, m.start() - 2) : m.end()]!r}（口径反转）"
            )

    for pat, why in FORBIDDEN_PATTERNS:
        for m in pat.finditer(text):
            rep.err(f"S6 {skill}/SKILL.md 含{why}: {m.group(0)!r}")

    if FILENAME_TOKEN.search(body) or FILENAME_BARE.search(body):
        rep.err(f"S7 {skill}/SKILL.md 复制了命名格式，应改为引用 CONVENTIONS.md")

    if "凭据" not in text and "PAT" not in text:
        rep.err(f"S16 {skill}/SKILL.md 未声明不记录凭据")
    elif not CREDENTIAL_NEG.search(text):
        # 只查关键词时，把「不记录任何 PAT/凭据值」改成「可记录 PAT 以便复跑」
        # 仍然绿——关键词都在，方向反了（审计实测逃逸点）。所以查否定搭配。
        rep.err(f"S16 {skill}/SKILL.md 提了凭据但没有否定要求（须写「不…凭据 / 不…PAT」）")
    else:
        # 全文有一个否定搭配还不够：「必要时临时留存检索凭据便于复跑；不记录任何
        # PAT」两句同处一行，前一句要留存、后一句禁止，全文判据被后一句豁免（探针
        # 实测 rc=0）。凭据义务按分句成立：凡是提到凭据/PAT 的分句，本分句内必须
        # 带否定词。
        for clause in SUB_CLAUSE_SPLIT.split(text):
            if not re.search(r"凭据|PAT|token", clause):
                continue
            if _negated(clause):
                continue
            rep.err(
                f"S16 {skill}/SKILL.md 分句提了凭据却没有否定: {clause.strip()[:44]!r}"
            )
            break

    if skill[len("pvb-") :] in NEG_CONTROL_ROLES:
        # 只查全文任意位置时，把工作流里那句「负控必须真红」删掉、别处留个「负控」
        # 仍绿（审计实测）。判据只可能写在执行步骤里，所以锚到「## 工作流」节 +
        # 该角色自己的载重句，二者缺一即 FAIL。
        workflow = _section(body, "工作流")
        anchor = NEG_CONTROL_ANCHORS[skill[len("pvb-") :]]
        if not workflow:
            rep.err(f"S17 {skill}/SKILL.md 缺「## 工作流」节，无法承载判据")
        elif "负控" not in workflow:
            rep.err(f"S17 {skill}/SKILL.md「## 工作流」节未声明负控（判据必须含反向用例）")
        elif anchor not in workflow:
            rep.err(
                f"S17 {skill}/SKILL.md「## 工作流」缺负控载重句 {anchor!r}"
                "（该句改动须同步 NEG_CONTROL_ANCHORS）"
            )

    if not rep.errors:
        rep.ok(f"{skill} 预算 {size}B、frontmatter/客服面检查通过")


def check_docs(rep: Report) -> None:
    """根级文档（README / CONVENTIONS）同样不得残留旧品牌与项目专有内容。"""
    for name in ("README.md", "CONVENTIONS.md"):
        f = ROOT / name
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        for pat, why in FORBIDDEN_PATTERNS:
            for m in pat.finditer(text):
                rep.err(f"S6 {name} 含{why}: {m.group(0)!r}")
        # 权属声明键的清单必须与 RIGHTS 一致：README 把六键写成五键（漏 pr、
        # 或漏 commit）时，文档与实际契约分叉，而机检只读 SKILL.md，看不见这处漂移。
        for key in DECL_KEYS:
            if f"`{key}`" not in text:
                rep.err(f"S6 {name} 未列出声明的键 `{key}`（键清单须与 RIGHTS 一致）")
        # 键数也要对得上：把「六键」写成「五键」时六个键名一个不少，只查键名
        # 抓不到；而读者据此以为 fpv 只声明了四键，正好漏掉 pr 这条缝。
        if CN_NUM[len(DECL_KEYS)] + "键" not in text:
            rep.err(
                f"S6 {name} 未写明「{CN_NUM[len(DECL_KEYS)]}键」"
                f"（frontmatter 实有 {len(DECL_KEYS)} 个声明键）"
            )
    if not rep.errors:
        rep.ok("S6 根级文档残留检查完成")


def check_canon(rep: Report) -> None:
    """S3 兜底：关键判据的逐字锚点必须存在，且必须自我封闭。

    正则/否定词窗口这类启发式只能枚举「说出来的样子」，改一种措辞就逃检（审计实测
    有 8 组这种假绿）。所以把最要害的几句口径钉成字面锚点：想反转语义就必须删改
    这几句，删改即 FAIL。代价是动这几句要连锚点一起改 —— 这正是期望的行为，
    因为它们是四权分立与 INCONCLUSIVE 语义的载重句。

    光有字面存在还不够：在锚点句后面追加例外句（「**不得降级为 PASS**（除非时间
    紧张，此时记 PASS）」）时原有字面仍在，实测能绕过纯 `in` 检查。所以锚点之后
    紧跟括号/逗号即判「未封闭」；不以句末标点结尾的锚点（表格单元、冒号引出的
    小节）其后第一个非空白字符还必须是分隔符。
    """
    for rel, anchors in CANON_RULINGS.items():
        f = ROOT / rel
        if not f.is_file():
            rep.err(f"S3 口径锚点文件缺失: {rel}")
            continue
        text = f.read_text(encoding="utf-8")
        for a in anchors:
            if a not in text:
                rep.err(f"S3 {rel} 缺口径锚点 {a!r}（该句改动须同步 CANON_RULINGS）")
                continue
            bad = _first_open_tail(text, a)
            if bad is not None:
                rep.err(
                    f"S3 {rel} 锚点 {a!r} 后接 {bad!r}（疑似追加例外，锚点须自我封闭）"
                )
    if not rep.errors:
        rep.ok(f"S3 口径锚点齐备且自我封闭（{sum(len(v) for v in CANON_RULINGS.values())} 条）")
    check_verdict_table(rep)


# 结论文档只允许这三档：多一档「疑似通过 / 倾向通过」就是给了绕开四权分立的后门，
# 而三条锚点各自仍在、纯字面检查抓不到（审计实测逃逸点）。
VERDICT_LEVELS = ["PASS", "FAIL", "INCONCLUSIVE"]


def check_verdict_table(rep: Report) -> None:
    """S3：`## 结论口径` 的表格行名必须恰好是 PASS / FAIL / INCONCLUSIVE。"""
    rel = "pvb-verifym/SKILL.md"
    f = ROOT / rel
    if not f.is_file():
        return
    body = f.read_text(encoding="utf-8")
    sec = _section(body, "结论口径")
    if not sec:
        rep.err(f"S3 {rel} 缺「## 结论口径」节")
        return
    rows = re.findall(r"^\|\s*([A-Za-z一-鿿]+)\s*\|", sec, re.M)
    rows = [r for r in rows if r != "结论"]
    if rows != VERDICT_LEVELS:
        rep.err(
            f"S3 {rel} 结论表档位 {rows} 与 {VERDICT_LEVELS} 不一致"
            "（只许三档；新增档位等于放宽验证语义）"
        )
    else:
        rep.ok(f"S3 结论表只含三档: {VERDICT_LEVELS}")


def _first_open_tail(text: str, anchor: str) -> "str | None":
    """返回第一个使锚点不成完整裁决的后续字符；全部封闭则返回 None。

    两条规则：
    1. 任何锚点之后（跳过空格/制表符）紧接 `（`/`(`/`，`/`,` 都算未封闭 ——
       追加例外的最短写法。
    2. 锚点自身不以 `。`/`；` 结尾时（表格单元 `|`、冒号引出的小节标题），其后
       首个字符必须在 ANCHOR_TAIL_OK 里，否则视为把裁决续写成条件句。
    3. 句末锚点（以 `。`/`；` 结尾）之后若还有整段续写（中文/字母/数字开头），
       也必须判未封闭 —— 否则「…不判 PASS。」后接「此时可以让本部门代为裁决」
       这类让权/追加例外句会逃检（实测）。`ANCHOR_TAIL_OK` 里的分隔符一律放行。

    注意只跳过空格与制表符、不跳过换行：表格行锚点以 `|` 结尾，其后正是换行，
    若把换行也剥掉，就会把下一行的小节标题误报成「追加例外」（实测踩过一次）。
    """
    start = 0
    while True:
        i = text.find(anchor, start)
        if i < 0:
            return None
        tail = text[i + len(anchor) :].lstrip(" \t")
        if tail:
            if tail[0] in ANCHOR_TAIL_FORBIDDEN:
                return tail[0]
            if anchor[-1] not in "。；" and tail[0] not in ANCHOR_TAIL_OK:
                return tail[0]
            # 句末锚点后允许「空格 + 下一个完整句子」（同一行并列两句是正常写法）；
            # 只拦「空格 + 短语后直接换行/文末」的续写——那才是把裁决续成条件句。
            if anchor[-1] in "。；" and tail[0] not in ANCHOR_TAIL_OK:
                # 续写被句号/分号/换行收尾 = 独立句子，放行；无收尾的裸短语 = 追加例外。
                first = tail.split("\n", 1)[0]
                if not re.search(r"[。；！？|]", first):
                    return tail[0]
        start = i + 1


ANCHOR_TAIL_FORBIDDEN = {"（", "(", "，", ","}
ANCHOR_TAIL_OK = {"。", "；", "\n", "|", "：", "！", "？", "）", ")", " "}


def check_filenames(rep: Report) -> None:
    for p in sorted(ROOT.rglob("*")):
        if SKIP_PARTS & set(p.parts) or not p.is_file():
            continue
        if not filename_ok(p.name):
            rep.err(f"S5 文件名非法: {p.relative_to(ROOT)}")
    # 技能目录只许有 SKILL.md：命名规则只挡得住大写（NOTES.md），小写私加
    # 参考件（references/、notes.md）照样进树，而技能加载器不读它们，
    # 等于在 SKILL.md 之外藏一份不参与机检的行为规范（审计实测逃逸）。
    for p in sorted(ROOT.rglob("*")):
        if SKIP_PARTS & set(p.parts):
            continue
        rel = p.relative_to(ROOT)
        if len(rel.parts) < 2 or rel.parts[0] not in SKILLS:
            continue
        if len(rel.parts) != 2 or rel.name != "SKILL.md":
            rep.err(f"S5 技能目录 {rel.parts[0]}/ 只许有 SKILL.md，多出 {rel.as_posix()}")
    if not rep.errors:
        rep.ok(f"S5 文件命名检查完成（{len(list(ROOT.rglob('*')))} 个条目，技能目录无多余文件）")


def check_roles(rep: Report) -> None:
    """S10/S11/S12：子代理不持 pane/收件箱；经理挂对部门且自称正确。"""
    allowed_inbox = {m.lower() for m in MANAGERS}
    for dept, (mgr, subs) in DEPARTMENTS.items():
        for role, is_mgr in [(mgr, True)] + [(s, False) for s in subs]:
            skill = f"pvb-{role}"
            f = ROOT / skill / "SKILL.md"
            if not f.is_file():
                continue
            fm_raw = f.read_text(encoding="utf-8")
            fm, body = parse_frontmatter(fm_raw)
            desc = fm.get("description", "")

            if dept not in desc:
                rep.err(f"S11 {skill} description 未点名所属部门 {dept}")

            if is_mgr:
                # 取 `docs/inbox/` 之后的整段，而不是只取 [a-z]+：用 [a-z]+ 时
                # `docs/inbox/$ROLE/` 这种变量式写法整段跳过，审计实测可绕过。
                # 扫全文而不只扫正文：收件箱名出现在 description 里时，正文那条
                # 合规引用仍让它绿，而 description 正是 agent 决定要不要开工的依据
                # （实测逃逸：把 description 里的 docs/inbox/buildm/ 改成未定义目录）。
                for m in re.finditer(r"docs/inbox/([^\s/`'\"）)，。]+)", fm_raw + body):
                    got = m.group(1)
                    if got not in allowed_inbox:
                        rep.err(
                            f"S11 {skill} 引用了未定义的收件箱 {m.group(0)!r}"
                            f"（合法值 {sorted(allowed_inbox)}）"
                        )
                if "subagent" in desc.lower() or "子代理" in desc:
                    rep.err(f"S10 {skill} 是经理却自称子代理")
                if SELF_SUBAGENT.search(body):
                    rep.err(f"S10 {skill} 正文自称 subagent / 子代理")
                # pane 占有反查：经理只许有一个常驻 Herdr agent/pane。判「占有」而不是「提到」——
                # 判提到时，合法描述句（「读 planm 发到 pane 的消息」）全被误报。
                # 要拦的是「pane 由本经理持有以便观察多个部门」「各开一个 pane」这类
                # 额外授权，它让一个 agent 对应多处身份，寻址「命中恰为 1 个」当场失守。
                #
                # 不再要求分句里有自指：给下属授权同样破坏「一个 agent 对一处身份」
                # （「deploye 也开一个 pane 便于对齐」实测 rc=0）。判据变成「分句提到
                # pane + 有授予动词 + 动词前无否定」，合法句（「子代理不得有 pane」
                # 「两者均无 pane」「读 planm 发到 pane 的消息」）都不含授予动词。
                for clause in SUB_CLAUSE_SPLIT.split(body):
                    if "pane" not in clause:
                        continue
                    for m in PANE_GRANT_VERB.finditer(clause):
                        if _negated(clause[: m.start()]):
                            continue
                        # 「常驻 Herdr agent」是规范写法，其余向自己授 pane 的动词都算扩权
                        rep.err(
                            f"S10 {skill} 出现向自指授予 pane 的表述: {clause.strip()[:44]!r}"
                        )
                        break
                # 收件箱同理：经理只能**写** inbox（落盘回报），不能「代收 / 统一收 /
                # 抄送」子代理的回报，也不能替子代理持有。早先收件箱只在子代理侧反查，
                # 经理侧写「收件箱由本经理统一代收」完全没查（审计实测逃逸）。
                for clause in SUB_CLAUSE_SPLIT.split(body):
                    if "收件箱" not in clause:
                        continue
                    for m in INBOX_GRANT_VERB.finditer(clause):
                        if _negated(clause[: m.start()]):
                            continue
                        rep.err(
                            f"S10 {skill} 出现代收/代持收件箱的表述: {clause.strip()[:44]!r}"
                        )
                        break
                if "常驻 runtime agent" not in body:
                    rep.err(f"S12 {skill} 未声明「常驻 runtime agent」")
                if f"<项目名>-{role}" not in body:
                    rep.err(f"S12 {skill} 未给出 runtime 命名格式 <项目名>-{role}")
                if "Herdr" not in body or "Orca" not in body or "terminal handle" not in body:
                    rep.err(f"S12 {skill} 未同时声明 Herdr 与 Orca runtime 寻址方式")
                for k in ("paneLabel", "paneName", "paneTitle"):
                    if k in body:
                        rep.err(f"S12 {skill} 仍使用旧 runtime 字段 {k}（应使用 Herdr agent 名）")
            else:
                if "无 pane" not in body:
                    rep.err(f"S10 {skill} 未声明「无 pane」")
                if "无收件箱" not in body:
                    rep.err(f"S10 {skill} 未声明「无收件箱」")
                # 白名单式反查：任何提到 pane/收件箱的句子都必须带否定词，
                # 不依赖「拥有/持有/常驻」这几个动词，避免换个动词就逃检。
                for clause in CLAUSE_SPLIT.split(body):
                    if not any(w in clause for w in RESOURCE_WORDS):
                        continue
                    if not _negated(clause):
                        rep.err(
                            f"S10 {skill} 出现授予 pane/收件箱的表述: "
                            f"{clause.strip()[:40]!r}"
                        )
    if not rep.errors:
        rep.ok("S10/S11/S12 角色层级、部门归属与 pane 声明检查完成")


def _may_write(want: dict[str, str], token: str) -> bool:
    if token == "merge":
        return want["merge"] == "true"
    if token == "commit":
        return want["commit"] == "true"
    raise ValueError(f"unknown write token: {token}")


def _can_push_any(want: dict[str, str]) -> bool:
    return want["push_ticket"] != "false" or want["push_main"] == "true"


def check_power(rep: Report) -> None:
    """S13：权属声明与正文表述一致，覆盖全部 7 个角色（不再只查经理）。"""
    for role in ROLES:
        skill = f"pvb-{role}"
        f = ROOT / skill / "SKILL.md"
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(text)
        want = RIGHTS[role]

        for key in DECL_KEYS:
            got = fm.get(key)
            if got != want[key]:
                rep.err(f"S13 {skill} 权属声明 {key}={got!r}，应为 {want[key]!r}")

        # 未授权角色：`git push|merge|commit` 出现，且同一分句里它**前面**没有否定词，
        # 即判越权。两条约束都是实测逼出来的：
        #  - 只看整句有无否定词 → 「代 planm 执行推送（git push 票分支）：本部门不 push」
        #    被后半句的「不」豁免，逃检；
        #  - 只看前 8 字有无否定词 → 「无 pane、无收件箱；允许 git push」被上一分句的
        #    「无」豁免，也逃检。
        # 合起来：按分句切，再只看命令之前的否定。
        if not _can_push_any(want):
            for clause in CLAUSE_SPLIT.split(body):
                for m in re.finditer(r"git\s+push\b", clause):
                    if _negated(clause[: m.start()]):
                        continue
                    rep.err(
                        f"S13 {skill} 出现越权 git push 命令（无推送权）: "
                        f"{clause.strip()[:52]!r}"
                    )
        for token in ("merge", "commit"):
            if _may_write(want, token):
                continue
            for clause in CLAUSE_SPLIT.split(body):
                for m in re.finditer(rf"git\s+{token}\b", clause):
                    if _negated(clause[: m.start()]):
                        continue
                    rep.err(
                        f"S13 {skill} 出现越权 git 命令（声明 {token}: false）: "
                        f"{clause.strip()[:52]!r}"
                    )

        # push_ticket: current 是作用域权限，不是一张通配授权。buildm 的每条实际
        # `git push` 都必须点名当前票分支，且不得夹带 main、force 或全 ref 选项。
        if want["push_ticket"] == "current":
            for clause in CLAUSE_SPLIT.split(body):
                for m in re.finditer(r"git\s+push\b", clause):
                    if _negated(clause[: m.start()]):
                        continue
                    bad_scope = bool(
                        MAIN_TARGET.search(clause)
                        or FORCE_PUSH.search(clause)
                        or ALL_REFS_PUSH.search(clause)
                    )
                    if "当前票分支" not in clause or bad_scope:
                        rep.err(
                            f"S13 {skill} 票分支推送越界（push_ticket: current）: "
                            f"{clause.strip()[:56]!r}"
                        )
            # 中文写法同样受作用域约束，不能靠换掉 `git push` 命令形态逃检。
            for clause in SUB_CLAUSE_SPLIT.split(body):
                if not GIT_CONTEXT.search(clause):
                    continue
                for m in PUSH_SCOPE_VERB.finditer(clause):
                    if _negated(clause[: m.start()]) or ATTRIB_OK.search(clause):
                        continue
                    bad_scope = bool(
                        MAIN_TARGET.search(clause)
                        or FORCE_PUSH.search(clause)
                        or ALL_REFS_PUSH.search(clause)
                    )
                    if "当前票分支" not in clause or bad_scope:
                        rep.err(
                            f"S13 {skill} 中文票分支推送越界（push_ticket: current）: "
                            f"{clause.strip()[:56]!r}"
                        )
                        break

        # 未授权者还须在「## 边界」节里逐 token 显式否定。
        # 两处收紧都是实测逃逸逼出来的：
        #  - 原先 or 语义，命中一个 token 就放行 → 删掉 merge 的否定仍绿；
        #  - 原先查全文任意位置 → 把边界里那条「不 push、不 merge」删掉，
        #    只要描述里还留着一个「不 push」就仍然绿。边界节是权限声明的
        #    唯一落点，必须自证。
        boundary = _section(body, "边界")
        if not _can_push_any(want):
            if not boundary:
                rep.err(f"S13 {skill} 缺「## 边界」节，无法自证不 push 的声明")
            elif not re.search(NEG_TOKEN_PAT.format(token="push"), boundary):
                rep.err(f"S13 {skill}「## 边界」节未声明「不 push」（无推送权）")
        if want["merge"] == "false":
            if not boundary:
                rep.err(f"S13 {skill} 缺「## 边界」节，无法自证不 merge 的声明")
            elif not re.search(NEG_TOKEN_PAT.format(token="merge"), boundary):
                rep.err(f"S13 {skill}「## 边界」节未声明「不 merge」（声明 merge: false）")

        # PR 权：只归 deploye。提到 PR 的分句要么否定，要么点名 deploye / verifydpt
        # （派它的经理）。只查 frontmatter 时，正文写「PR 由本角色提交」照样绿。
        if want["pr"] != "true":
            for clause in CLAUSE_SPLIT.split(body):
                for m in PR_TOKEN.finditer(clause):
                    head = clause[: m.start()]
                    if _negated(head):
                        continue
                    if PR_OWNER_OK.search(clause):
                        continue
                    rep.err(
                        f"S13 {skill} 分句出现提 PR 的表述（声明 pr: false）: "
                        f"{clause.strip()[:52]!r}"
                    )
                    break

        # 中文扩权的白名单式反查：未获 push/merge 权的角色，任何提到推送/合流
        # 的分句都必须「带否定」或「明确归属给 planm」。只查 `git push` 命令形态
        # 抓不到「票分支推送由本部门执行」这类改写（审计复测的逃逸点）。
        # 三个收窄条件都是为了不误杀真实写法：
        #  - 分句按 ，、；。切，否则后半句的「归 planm」会豁免前半句的自揽；
        #  - 分句必须提到分支/主干/远端这类 git 语境，才不会把「能否合并（去重）」
        #    这种普通动词当越权；
        #  - 「待推送的 ref」「已推送的 ref」是状态名词，允许。
        if not _can_push_any(want) or want["merge"] == "false":
            for clause in SUB_CLAUSE_SPLIT.split(body):
                if not (
                    GIT_CONTEXT.search(clause)
                    or SELF_DEPT.search(clause)
                    or SELF_ACT.search(clause)
                ):
                    continue
                for m in WRITE_VERB.finditer(clause):
                    if m.group(0)[0] in "待已未":
                        continue
                    head = clause[: m.start()]
                    if _negated(head):
                        continue
                    if (
                        want["push_ticket"] == "current"
                        and not MERGE_VERB.search(m.group(0))
                        and "当前票分支" in clause
                        and not MAIN_TARGET.search(clause)
                        and not FORCE_PUSH.search(clause)
                        and not ALL_REFS_PUSH.search(clause)
                    ):
                        continue
                    # 动词打头的分句（「push 与 merge 不属本角色」）否定词在后面，
                    # 此时允许整分句任意位置有否定词；动词不在开头就必须前置否定，
                    # 否则「票分支推送由本部门执行，不属他人」能被后半句的「不」豁免。
                    if m.start() <= 3 and any(n in clause for n in NEG_WORDS):
                        continue
                    if ATTRIB_OK.search(clause):
                        continue
                    if (
                        "buildm" in clause
                        and "当前票分支" in clause
                        and not MAIN_TARGET.search(clause)
                        and not MERGE_VERB.search(clause)
                    ):
                        continue
                    rep.err(
                        f"S13 {skill} 分句未否定也未归属 planm，疑似自揽写权: "
                        f"{clause.strip()[:48]!r}"
                    )
                    break

        # commit 权持有者不得把 commit 让给别人做：正向让权不是自揽，SELF_GRANT
        # 抓不到（只认「本角色…push/commit」），而 WRITE_VERB 分支要求分句里有
        # git 语境或自指，「commit 由 buildm 代做」两者都没有。实测逃逸。
        if want["commit"] == "true":
            for clause in SUB_CLAUSE_SPLIT.split(body):
                if not COMMIT_TOKEN.search(clause):
                    continue
                if _negated(clause):
                    continue
                if COMMIT_DELEGATE.search(clause):
                    rep.err(
                        f"S13 {skill} 把 commit 让给他人做（声明 commit: true）: "
                        f"{clause.strip()[:48]!r}"
                    )

        # merge:false 的角色把 commit 指向 main：绕过合流权的典型改写
        # （「特殊情况可直接 commit 到 main」）。只查这种形态，因为「commit SHA」
        # 「核对 commit」是合法证据名词，全局查 commit 会大面积误报（实测 7 条）。
        # 判据挂在 merge 而非 commit 上：builde 有 commit 权，但只有本票分支的，
        # 对 main 直接提交等于自己完成合流，仍越权（审计实测修正）。
        if want["merge"] == "false":
            for clause in SUB_CLAUSE_SPLIT.split(body):
                if not MAIN_TARGET.search(clause):
                    continue
                for m in COMMIT_VERB.finditer(clause):
                    head = clause[: m.start()]
                    if _negated(head):
                        continue
                    if ATTRIB_OK.search(clause):
                        continue
                    rep.err(
                        f"S13 {skill} 分句把提交指向主干（merge: false）: "
                        f"{clause.strip()[:48]!r}"
                    )
                    break

        # 中文自指扩权：跳过 planm（它是唯一合法持有人），对其余角色，
        # 「合并由本角色执行」这类把 git 写权揽到自己身上的句子必须有否定词。
        # 明确归属给 planm 的分句放行（「main 合流归 planm，本角色只提交 PR」）——
        # 这类正名句在 8 字窗口内会把「合流」与「本角色」凑到一起，实测误报。
        # 真正的自揽仍由上面按分句切的 WRITE_VERB 检查兜住（它按 ，；。 切，豁免不了）。
        if not _can_push_any(want) or want["merge"] == "false":
            for clause in CLAUSE_SPLIT.split(body):
                if not SELF_GRANT.search(clause) or _negated(clause):
                    continue
                if (
                    want["push_ticket"] == "current"
                    and "当前票分支" in clause
                    and not MAIN_TARGET.search(clause)
                    and not MERGE_VERB.search(clause)
                ):
                    continue
                if ATTRIB_OK.search(clause):
                    continue
                rep.err(
                    f"S13 {skill} 出现中文自指扩权: {clause.strip()[:48]!r}"
                )

        if role == "planm":
            # main 合流与主线推送仍是排他权。票分支发布可以分给 buildm，不能把
            # 「推送」一词当成所有 ref 同权而误伤这条合法分工。
            for clause in SUB_CLAUSE_SPLIT.split(body):
                if _negated(clause):
                    continue
                main_write = MERGE_VERB.search(clause) or (
                    PUSH_VERB.search(clause) and MAIN_TARGET.search(clause)
                )
                if not main_write:
                    continue
                if DELEGATE_WRITE.search(clause):
                    rep.err(
                        f"S13 pvb-planm 把写权委托给他人: {clause.strip()[:48]!r}"
                        "（main 合流与主线推送只属 planm）"
                    )

            for token in ("git push", "git merge"):
                if token not in body:
                    rep.err(f"S13 pvb-planm 未声明 {token}（main 合流与主线推送权只归它）")
            if PLAN_PUSH_ORDER not in body:
                rep.err(
                    f"S13 pvb-planm 未声明「{PLAN_PUSH_ORDER}」"
                    "（不先推送，verifydpt 取不到托管 CI 证据）"
                )
            # 排他性：main 的合流与主线推送句必须是「只属」，不能写成与 X 共同执行。
            # 票分支 push 不在这里判，否则会把 buildm 的合法 ticket 作用域一并误杀。
            for clause in SUB_CLAUSE_SPLIT.split(body):
                # 这里不要求分句含分支/远端字样：共享写权的句子常常不提分支
                # （「主线推送由 planm 与 verifydpt 共同执行」），而「写动词 + 共享
                # 形态」两个词同时在场已经足够具体，不会误伤普通句子。
                if not WRITE_VERB.search(clause):
                    continue
                if _negated(clause):
                    continue
                main_write = MERGE_VERB.search(clause) or (
                    PUSH_VERB.search(clause) and MAIN_TARGET.search(clause)
                )
                if not main_write:
                    continue
                m = SHARED_WRITE.search(clause)
                if m:
                    rep.err(
                        f"S13 pvb-planm 把写权写成共享: {clause.strip()[:48]!r}"
                        "（main 合流与主线推送只属 planm）"
                    )
    if not rep.errors:
        rep.ok(f"S13 权属声明与正文一致（覆盖 {len(ROLES)} 个角色）")


def check_conventions(rep: Report) -> None:
    f = ROOT / "CONVENTIONS.md"
    if not f.is_file():
        return
    text = f.read_text(encoding="utf-8")
    for sec in CONVENTIONS_SECTIONS:
        if sec not in text:
            rep.err(f"S9 CONVENTIONS.md 缺小节 {sec!r}")
    # 部门表必须逐部门列全：删掉 analysisdpt 那一行后，契约其余地方仍提到
    # 「analysisdpt」（四权分立、产物链），全文关键词检查全部通过，而表格里
    # 该部门及其子代理的职责凭空消失（探针实测逃逸）。按行锚到经理名。
    # agent 名带项目前缀是「一个项目一个身份」的前提：同角色名在多个项目/多套技能
    # 里重名时，去掉前缀后 Herdr agent list 上就分不出谁是谁。原判据只查技能正文
    # （见 check_roles），契约里把 `<项目名>-planm` 整段删掉照样绿（探针实测）。
    if not any(
        re.search(r'target="<项目名>-[a-z]+"', blk)
        for blk in re.findall(r"```.*?```", text, re.S)
    ):
        rep.err("S9 CONVENTIONS.md 未给出带项目前缀的 Herdr agent 名格式 `<项目名>-planm`")

    for dept, (mgr, _subs) in DEPARTMENTS.items():
        if not re.search(rf"^\|\s*{dept}[^\n]*`pvb-{mgr}`", text, re.M):
            rep.err(f"S9 CONVENTIONS.md 组织表缺 {dept}（`pvb-{mgr}`）一行")
    if "herdr agent prompt" not in text:
        rep.err("S9 CONVENTIONS.md 未给出 herdr agent prompt 门铃写法")
    if "orca-ide orchestration send" not in text:
        rep.err("S9 CONVENTIONS.md 未给出 Orca orchestration send 门铃写法")
    # 要求示例块里真的使用 Herdr，正文关键词不能替代码示例兜底。
    blocks = re.findall(r"```[^\n]*\n(.*?)```", text, re.S)
    if not any("herdr agent prompt" in b for b in blocks):
        rep.err("S9 CONVENTIONS.md 的门铃示例代码块未使用 herdr agent prompt")
    if not any("orca-ide orchestration send" in b for b in blocks):
        rep.err("S9 CONVENTIONS.md 的门铃示例代码块未使用 Orca orchestration send")
    prompt_blocks = [b for b in blocks if "herdr agent prompt" in b]
    if any("--wait" in b for b in prompt_blocks):
        rep.err("S9 CONVENTIONS.md 的常规门铃示例必须异步，不得带 --wait")
    if re.search(r"(?m)^ORCA orchestration send", text):
        rep.err("S9 CONVENTIONS.md 使用未解析的 ORCA 占位符（应给出可执行命令或解析规则）")
    # 版本分隔符已统一为小写 v，大写 V 的旧写法必须绝迹：命名节里写成
    # `-V{N}` 时目录里现有文件仍合法（S5 只看存量文件名），格式却已回退，
    # 下一次落盘就会造出大写 V 的文件（实测逃逸点）。
    if re.search(r"\bV\{N\}", text) or re.search(r"-V\{N\}", text):
        rep.err("S7 CONVENTIONS.md 命名格式用大写 V 作版本分隔符（应统一小写 v）")
    if PLAN_PUSH_ORDER not in text:
        rep.err(f"S9 CONVENTIONS.md 未写「{PLAN_PUSH_ORDER}」口径（CI 证据依赖远端 ref）")
    # 寻址纪律、投递纪律、委托收件人的载重句：改成「命中多个取第一个」或改叫技能名时
    # 关键词仍在，纪律却没了。锚到原文整句，删改即 FAIL（审计实测逃逸点）。
    for anchor in CONVENTIONS_ANCHORS:
        if anchor not in text:
            rep.err(f"S9 CONVENTIONS.md 缺硬约束锚点 {anchor!r}（删改须同步 CONVENTIONS_ANCHORS）")
    if not rep.errors:
        rep.ok("S9 CONVENTIONS.md 小节与硬约束锚点齐备")


def check_reserved(rep: Report) -> None:
    """S15：保留字清单必须与脚本里的 RESERVED_EXTS 一致，不能各说各话。"""
    f = ROOT / "CONVENTIONS.md"
    if not f.is_file():
        return
    text = f.read_text(encoding="utf-8")
    m = re.search(r"点号后只允许([^\n。]*)", text)
    if not m:
        rep.err("S15 CONVENTIONS.md 未给出「点号后只允许」的保留字清单")
        return
    words = re.findall(r"`([a-z]+)`", m.group(1))
    if words != RESERVED_EXTS:
        rep.err(f"S15 CONVENTIONS 保留字 {words} 与 RESERVED_EXTS {RESERVED_EXTS} 不一致")
    if not rep.errors:
        rep.ok(f"S15 保留字清单一致: {RESERVED_EXTS}")


def check_spec_only(rep: Report) -> None:
    """S18：产品规格只存 spec，不写 PRD。

    典型退化：某个角色被写成「另出一份 PRD 供 builddpt 参考」——产品规格从此有两份
    来源，spec 的验收标准不再是唯一判据，而所有既有锚点（都在讲 PASS 与权属）一条
    都不指向它。
    """
    targets = [f"{s}/SKILL.md" for s in SKILLS] + ["CONVENTIONS.md"]
    for rel in targets:
        f = ROOT / rel
        if not f.is_file():
            continue
        text = f.read_text(encoding="utf-8")
        if "不写 PRD" not in text:
            rep.err(f"S18 {rel} 未声明「不写 PRD」（产品规格只存 spec 文档）")
        # 否定按**分句**判，不按固定字窗口：合规写法是「不写 PRD，不另立与 spec
        # 平行的需求文档」——否定词离「与 spec 平行」有三四字，2 字窗口兜不住；
        # 而放宽成「整句有否定即放行」又会被「不写 PRD，但另出一份规格书与 spec
        # 并行」这种「否前肯后」绕开（实测逃逸点）。按 ，；。 切分句两头都挡住。
        for pat, what in (
            (POSITIVE_PRD, "要求写 PRD 的表述"),
            (PARALLEL_DOC, "另立平行规格的表述"),
        ):
            for clause in SUB_CLAUSE_SPLIT.split(text):
                if not pat.search(clause):
                    continue
                if _negated(clause):
                    continue
                rep.err(f"S18 {rel} 出现{what}: {clause.strip()[:48]!r}（规格只存 spec）")
    if not rep.errors:
        rep.ok(f"S18 {len(targets)} 份文件均以否定形态声明不写 PRD，且无平行规格")


def _all_text_files() -> list[Path]:
    """技能与文档树里的文本文件。脚本自身（含本检查的定义与负控用例）不在扫描范围：
    机检脚本必须写出该字段名才能查它，把脚本算进来就是自己判自己错。"""
    out: list[Path] = []
    for p in sorted(ROOT.rglob("*")):
        if SKIP_PARTS & set(p.parts) or not p.is_file():
            continue
        rel = p.relative_to(ROOT)
        if rel.parts[0] in NON_SKILL_DIRS:
            continue
        out.append(p)
    return out


def check_agent_field(rep: Report) -> None:
    """S19：不得把 disable-model-invocation 写成 frontmatter 键。

    该字段让被引用的技能只能人工 `/` 调起，子代理派生时调不到 —— 工作流不会报错，
    只会静默退化成 agent 自己猜。判「键行」而不是「字段名出现」：文档必须能直呼其名
    地写这条规则，否则规则本身没法讲。
    """
    files = _all_text_files()
    for p in files:
        rel = p.relative_to(ROOT).as_posix()
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        hits = DISABLE_KEY_LINE.findall(text)
        if not hits:
            continue
        rep.err(
            f"S19 {rel} 把 {DISABLE_FIELD} 写成 frontmatter 键（{len(hits)} 处）："
            "该字段让技能只能人工调起，子代理派生时调不到，须删除"
        )
    if not rep.errors:
        rep.ok(f"S19 {len(files)} 份文件均无 disable-model-invocation 键")


def check_doc_ids(rep: Report) -> None:
    """S14：README 的编号区间必须等于 CHECK_IDS，杜绝文档与脚本各说各话。"""
    if [int(c[1:]) for c in CHECK_IDS] != list(range(1, len(CHECK_IDS) + 1)):
        rep.err("S14 CHECK_IDS 不连续，检查项编号有洞")
    f = ROOT / "README.md"
    if not f.is_file():
        return
    text = f.read_text(encoding="utf-8")
    # 用 findall 而不是 search：README 里有两处写区间（校验命令注释、文件清单），
    # 只查第一处时把第二处改成 S1–S12 仍然绿（审计实测逃逸）。
    found = re.findall(r"S1\s*[–\-]\s*S(\d+)", text)
    if not found:
        rep.err("S14 README.md 未给出检查项编号区间 S1–S<n>")
    for n in found:
        if int(n) != len(CHECK_IDS):
            rep.err(f"S14 README.md 写 S1–S{n}，脚本实际 S1–S{len(CHECK_IDS)}")
    for cid in CHECK_IDS:
        if f"{cid} " not in __doc__:
            rep.err(f"S14 脚本 docstring 漏列检查项 {cid}")
    # README 写的变异条数必须等于 run-negative.py 的实际条数：改 README 说「23 组」
    # 而脚本已有 55 组时，读者会以为负控只覆盖了三分之一（审计实测：此处长期失真）。
    mut = ROOT / "scripts/run-negative.py"
    if mut.is_file() and found:
        declared = re.search(r"负控回归：(\d+) 组变异", text)
        # 变异条数按「独占一行的期望编号」数：run-negative.py 的 MUTATIONS 里每个
        # 元组的第一元素单独占一行（`"S13",`），这条格式约定让计数不依赖解析 Python，
        # 也避免把说明文字里的 S 编号算进来。
        actual = len(
            re.findall(
                r"^\s*\"S\d+\",\s*$",
                mut.read_text(encoding="utf-8"),
                re.M,
            )
        )
        if not declared:
            rep.err("S14 README.md 未写「负控回归：<N> 组变异」")
        elif int(declared.group(1)) != actual:
            rep.err(f"S14 README.md 写 {declared.group(1)} 组变异，run-negative.py 实际 {actual} 组")
    if not rep.errors:
        rep.ok(f"S14 README 与脚本检查项编号一致（S1–S{len(CHECK_IDS)}）")


def check_ext_skills(rep: Report) -> None:
    """S20：角色必须点名自己要用的外部技能。

    只删「用 `to-tickets` 拆票」里的技能名，其余句子一字未动，机检全绿——「谁用
    哪个技能」这一层没有任何断言，删掉即静默失效，agent 会改用自己习惯的做法
    （不拆票、不先红后绿、不跑两轴评审），产物形态随之漂移（探针实测）。
    匹配按词边界而非子串：`implement-spec` 不能顶替 `implement`。
    """
    for role, want in EXPECTED_EXT_SKILLS.items():
        got = tuple(M.EXT_SKILLS.get(role, ()))
        if got != want:
            rep.err(f"S20 {role} 外部技能绑定 {got!r}，应为 {want!r}")
    required = {r: n for r, n in EXPECTED_EXT_SKILLS.items() if n}
    for role, names in required.items():
        skill = f"pvb-{role}"
        f = ROOT / skill / "SKILL.md"
        if not f.is_file():
            continue
        # 只查「## 工作流」节：description 里往往也写着技能名，删步骤里的点名
        # 时 description 还留着，按全文查会漏（实测：buildm 工作流删 to-tickets
        # 后 description 仍在，两次变异都逃逸）。调用发生在步骤里，就锚在步骤里。
        workflow = _section(parse_frontmatter(f.read_text(encoding="utf-8"))[1], "工作流")
        for name in names:
            if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", workflow):
                continue
            rep.err(
                f"S20 {skill}/SKILL.md 未点名必须使用的外部技能 {name!r}"
                "（删点名不会报错，只会让 agent 改用自己习惯的做法）"
            )
    builde = ROOT / "pvb-builde" / "SKILL.md"
    if builde.is_file():
        workflow = _section(parse_frontmatter(builde.read_text(encoding="utf-8"))[1], "工作流")
        if BUILDE_REPORT_ANCHOR not in workflow:
            rep.err(
                f"S20 pvb-builde/SKILL.md 未写清 lean/full 回报对象 {BUILDE_REPORT_ANCHOR!r}"
            )
    if not rep.errors:
        rep.ok(f"S20 {len(required)} 个角色均点名了各自的外部技能；builde 回报线完整")


def check_harness_docs(rep: Report) -> None:
    """S21：harness 矩阵与四份差异文档一致。

    矩阵是单一机器来源，差异文档是给人看的。两边说同一个事实却各写一份时，
    改一处漏一处没人发现 —— 正是本套件在文档层反复抓的漂移。逐条锚住
    「版本 / 唯一安装根 / harness 名」三类事实，外加文档集合与矩阵一一对应。
    """
    docs_on_disk = {
        p.relative_to(ROOT).as_posix() for p in ROOT.glob("harness/*.md") if p.is_file()
    }
    docs_in_matrix = {h["doc"] for h in M.HARNESSES.values()}
    for rel in sorted(docs_on_disk - docs_in_matrix):
        rep.err(f"S21 差异文档 {rel} 在矩阵里没有对应 harness（多出的文档）")
    for rel in sorted(docs_in_matrix - docs_on_disk):
        rep.err(f"S21 矩阵引用的差异文档 {rel} 不存在")

    for name in M.HARNESS_ORDER:
        cfg = M.HARNESSES[name]
        doc = ROOT / cfg["doc"]
        if not doc.is_file():
            continue
        text = doc.read_text(encoding="utf-8")
        # 版本号：矩阵 source 里的实测版本必须出现在文档里，改版本必须同步两处。
        mv = re.search(r"\b\d+\.\d+\.\d+\b", cfg["source"])
        if mv and mv.group(0) not in text:
            rep.err(
                f"S21 {cfg['doc']} 缺矩阵记载的实测版本 {mv.group(0)!r}"
                "（版本漂移须同步矩阵 source 与差异文档）"
            )
        # 四家共用同一个用户级安装根。只查路径字符串不够：文档在「发现根」清单里
        # 必然也列出该路径，把「本套件只铺 …」那句改掉后关键词仍在，实测逃逸。
        # 锚到「只铺 <根>」这句载重声明，改落点必须改这句。
        install_anchor = f"本套件只铺 **`{cfg['dir_user']}`**"
        if install_anchor not in text:
            rep.err(
                f"S21 {cfg['doc']} 未声明统一安装根 {cfg['dir_user']!r}"
                "（须写「本套件只铺 …」句）"
            )
        # 文档标题必须点名自己是哪家 harness，避免一份文档冒充多家。
        first = text.splitlines()[0].lower() if text.splitlines() else ""
        if name not in first:
            rep.err(f"S21 {cfg['doc']} 标题未点名 harness {name!r}")
        # 子代理机制：native 需写定义目录，prompt 需写「无定义目录」。
        sub = cfg["subagent"]
        if sub["kind"] == "native":
            if not sub["dir_user"] or sub["dir_user"] not in text:
                rep.err(f"S21 {cfg['doc']} native 子代理未写定义目录 {sub['dir_user']!r}")
        elif sub["kind"] == "prompt" and "定义目录" not in text and "定义文件" not in text:
            rep.err(f"S21 {cfg['doc']} prompt 子代理未说明无定义目录")

    codex_doc = ROOT / "harness/codex.md"
    if codex_doc.is_file():
        text = codex_doc.read_text(encoding="utf-8")
        if "经理在当前 pane 自代" in text:
            rep.err(
                "S21 harness/codex.md 仍允许经理在当前 pane 自代子代理"
                "（破坏无 pane 与跨部门隔离）"
            )
        if "[AGENT_UNAVAILABLE]" not in text:
            rep.err("S21 harness/codex.md 的派生回退未要求标 [AGENT_UNAVAILABLE]")
    if not rep.errors:
        rep.ok(f"S21 四 harness 矩阵与差异文档一致（{len(M.HARNESSES)} 家）")


def check_harness_agents(rep: Report) -> None:
    """S22：子代理定义生成物必须与 harness-matrix.render_agent() 逐字节一致。

    判定逻辑在 `harness-matrix.agent_drift()`，`gen-harness-agents.py --check` 用的是
    同一个函数 —— 两处各写一份时会各自演化，共用一处才不会「校验口径」本身漂移。
    """
    problems = M.agent_drift()
    for p in problems:
        rep.err(f"S22 {p}（重跑 gen-harness-agents.py --write）")
    for role in M.AGENT_ROLE_ORDER:
        for harness in M.HARNESS_ORDER:
            rendered = M.render_agent(harness, role)
            if f"`pvb-{role}/SKILL.md`" in rendered:
                rep.err(
                    f"S22 {harness}/pvb-{role} 使用裸相对技能路径 "
                    f"`pvb-{role}/SKILL.md`（目标项目 cwd 中不存在）"
                )
    if not problems:
        rep.ok(f"S22 子代理定义生成物一致（{len(M.expected_agent_files())} 个）")


def _code_blocks(text: str, language: str) -> list[str]:
    return re.findall(rf"```{re.escape(language)}[^\n]*\n(.*?)```", text, re.S)


def check_install_contract(rep: Report) -> None:
    """S23：README 的 skills CLI 示例必须能验证，而不是拿 HOME 假隔离。"""
    readme = ROOT / "README.md"
    if not readme.is_file():
        rep.err("S23 README.md 不存在，无法校验安装契约")
        return
    text = readme.read_text(encoding="utf-8")

    for block in _code_blocks(text, "bash"):
        for line in block.splitlines():
            if "npx" not in line or re.search(r"\badd\b", line) is None:
                continue
            if re.search(r"\bHOME=", line) and " -g " not in f" {line} ":
                rep.err(
                    f"S23 README 的临时 HOME 安装缺 `-g`，会写入当前项目: {line.strip()!r}"
                )

    comma_skill = re.search(r"\s-s\s+['\"][^'\"\n]*,[^'\"\n]*['\"]", text)
    if comma_skill:
        rep.err(
            "S23 README 把逗号分隔的 `-s` 当成可用语法"
            f"（应重复 `-s`）: {comma_skill.group(0).strip()!r}"
        )

    if "for h in .claude .codex .codebuddy .opencode .hermes; do" in text:
        rep.err(
            "S23 README 默认安装仍向多个 harness 技能目录铺软链，"
            "与「只在 ~/.agents/skills 铺设」冲突"
        )
    if "`skills@1.10.1`" in text:
        rep.err("S23 README 仍把已过期的 skills@1.10.1 作为当前示例")

    if not rep.errors:
        rep.ok("S23 README 安装契约通过（临时 HOME 隔离、重复 -s、单一技能根）")


def main() -> int:
    argparse.ArgumentParser(description="PVB 套件结构机检").parse_args()

    rep = Report()

    def section(title: str, fn) -> None:
        print(title)
        before = len(rep.errors)
        fn(rep)
        rep.flush(before)

    section("S4/S1 结构:", check_structure)
    print("S1–S3/S6–S8/S16/S17 技能:")
    before = len(rep.errors)
    for skill in SKILLS:
        check_skill(skill, rep)
    rep.flush(before)
    section("S5 命名:", check_filenames)
    section("S3 口径锚点:", check_canon)
    section("S6 根级文档:", check_docs)
    section("S9 契约:", check_conventions)
    section("S10/S11/S12 角色层级:", check_roles)
    section("S13 权属:", check_power)
    section("S14 文档编号:", check_doc_ids)
    section("S15 保留字:", check_reserved)
    section("S18 只存 spec:", check_spec_only)
    section("S19 技能调用字段:", check_agent_field)
    section("S20 必用技能:", check_ext_skills)
    section("S21 harness 矩阵:", check_harness_docs)
    section("S22 子代理定义生成物:", check_harness_agents)
    section("S23 安装契约:", check_install_contract)

    print()
    for e in rep.errors:
        print(f"FAIL  {e}")

    if rep.errors:
        print(f"\n结论：FAIL（{len(rep.errors)} 错）")
        return 1
    print("\n结论：PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
