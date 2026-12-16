# PVB 共享契约（单一来源）

本文件是 PVB 两块**唯一**的命名、通信与写权来源。七个 `SKILL.md` 只引用、不复制；改约定只改这里。

## 组织

两块：**P&V 块**（定义需求 / 规划 / 验收，5 角色）与 **Builder 块**（构建实施，2 角色）。
每块由若干部门组成，部门各有一位常驻 Herdr agent 经理，部门下辖执行子代理。

两块**不是新的权力层**，四权分立仍是底线：实现与票分支发布权（Builder 块的 builddpt）≠ 验证权（P&V 块的 verifydpt）≠ 合流与主线发布权（P&V 块的 plandpt）≠ 调研与审计权（P&V 块的 analysisdpt）。任角色不得跨部门兼权。

| 部门 | 经理（常驻 Herdr agent） | 子代理（无 pane） | 所属块 | 职责 |
|---|---|---|---|---|
| plandpt 规划设计 | `pvb-planm` | — | P&V | 与用户 grill 澄清 → 按需委托调研 → 直接起草并固化 spec{seq} → full 派 builddpt / lean 直接派 builde → 核验远端票分支与证据 → **merge 与 push main** → 裁决收口 |
| builddpt 构建实现 | `pvb-buildm` | `pvb-builde` | Builder | 按 spec 拆票、派 builde 并行实施、核对 diff 与证据、由 builde 落 **git commit**、**只推当前票分支**并直投 verifym 启动验证；不推 main、不 merge |
| verifydpt 验收发布 | `pvb-verifym` | `pvb-deploye` | P&V | 按 spec{seq}.acc{M} 逐条判 PASS/FAIL/INCONCLUSIVE；本地检查由 verifym 直接执行，**testcase / CI / CD 归本部门**，PR 由 deploye 提交 |
| analysisdpt 调研分析 | `pvb-analysism` | `pvb-analysise` | P&V | 按渠道并行调研、汇总 research report；只读审计：假修、遗漏、伪需求、处方安全洞 |

## 执行模式（full / lean）

- **full**：保留七个角色，用于跨模块、高风险、需要多渠道调研或严格发布审计的工作。spec 仍由 planm 直接起草，不另设起草子代理；验证由 verifym 直接跑本地检查并按需并行派生 deploye。
- **lean**：lean profile 固定为 `planm + builde + verifym` 三角色；`deploye` / `buildm` / `analysism` 按需启用。verifym 直接执行本地只读检查，PASS/FAIL 结论权只属 verifym。
- lean 下 builde 直接向 planm 回报；独立票 ≥2 或出现验证返工需返工时，必须启用 buildm 或升级 full；单票且无并行协调才保持 lean 三经理直跑。
- 分析调研按需启用：仅在外部证据、技术选型或独立审计确有需要时进入 analysisdpt。

四权分立（每个部门独占一权，任角色不得跨部门兼权）：**实现与票分支发布权**（builddpt：builde 改代码并落 commit、buildm 核对并只推当前票分支）≠ **验证权**（verifydpt：verifym 直接跑本地验收并判 PASS/FAIL、deploye 跑 CI 与 staging/preprod CD 并提 PR）≠ **合流与主线发布权**（plandpt：planm 在 PASS 后 merge 并推 main）≠ **调研与审计权**（analysisdpt：analysise 只读出证）。

写操作归属：**git commit** 归 `pvb-builde`（builddpt 子代理），`pvb-buildm` 核对 diff 后放行；`push_ticket` 在 full 模式只归 buildm 的当前票分支，lean 模式由 planm 兜底；`push_main` 与 main 合流只归 planm；**PR 提交、CI、staging/preprod CD** 只归 deploye。生产发布、回滚、删共享分支不属任何角色，只出清单交用户裁定。

权属矩阵是机器可校验的：每个 `SKILL.md` 的 frontmatter 用 `pane` / `push_ticket` / `push_main` / `merge` / `commit` / `pr` 六键声明。`push_ticket` 取 `false` / `current` / `lean_fallback`，`push_main` 取布尔值；取值与 `scripts/check-suite.py` 的 `RIGHTS` 表逐角色比对，正文表述与声明不一致即 FAIL。**声明与实现由同一处期望值校验，不靠字符串黑名单。**

时序：**先推票分支**，再由 verifydpt 取托管 CI 证据。托管 CI 与 PR 都按已推送的分支触发；full 模式由 buildm 推当前票分支后直接投递 `docs/inbox/verifym/`，lean 模式由 planm 代推并派 verifym；planm 不再转派，buildm 只向 planm 回报一次证据摘要。远端 ref 未就绪时不得派 verifydpt；verifym 只在本地跑 testcase 时，CI 读数记为待补项，不得据本地门判 PASS。

门不重复跑：builde 跑定向门与单测，buildm 只核 diff / commit / 证据完整性（缺失、含糊或触及共享门才定向复核），verifym 是唯一权威验收；planm 合并后仅跑跨票受影响集成测试或冒烟，无跨票影响则跳过，不重跑单票 acc 与全量矩阵。

## 产物链（spec 驱动，单向）

```
用户 grill ─planm─→ 需求澄清（grill-with-docs / grilling）
          ─planm─→ 按需委托 analysisdpt 调研（Herdr agent prompt，不自己查）
       ─analysism─→ 必要时派生 analysise 并行取证 → research report（单来源由 analysism 直接取证）
          ─planm─→ 直接用 to-spec 起草并固化 spec{seq}（含 acc），落 docs/plan/spec/
          ─planm─→ full 派 buildm；lean 建票分支/worktree 后直接派 builde
          ─buildm─→ to-tickets 拆工单 → 建票分支/worktree → 派 builde 并行实施 → commit → 推当前票分支 → 直投 verifym
          ─planm─→ lean 代推当前票分支 → 派 verifym
       ─verifym─→ 本地 acc + Standards/Spec；按需并行派生 deploye（CI + PR + staging/preprod CD）→ 验证报告
          ─planm─→ 收 PASS → merge → push main → 收口
```

产品规格只保存为 spec 文档，**不写 PRD**。spec 的验收标准编码为 `{seq}.acc{M}-v{N}`，写在 spec 正文，不另立文件。

无依赖工单全部并行派发，但不设固定最低 builde 数量；并行度等于真实独立工作单元数。有依赖时按 ticket 的 blocking 边分批，每批内仍并行。

## 目录（相对被服务项目根）

```
docs/plan/           planm 唯一写：spec、计划、状态、worktrees.tsv
docs/plan/spec/      spec 本体（唯一写者 planm；其余角色只读）
docs/build/          buildm 唯一写：工单、实施记录
docs/verify/         verifym 唯一写：验证报告、CI/PR/CD 原始证据；deploye 只回报
docs/analysis/       analysism 唯一写：调研报告、审计报告
docs/handoff/        跨会话交接：仅在会话结束或切换上下文时各经理更新自己的 `handoff-{role}-{YYYY-MM-DD}.md`；新会话开工先读最近交接；子代理不写
docs/inbox/<role>/   经理间通信收件箱，role ∈ {planm, buildm, verifym, analysism}
```

子代理没有收件箱：经理直接派生它、它直接回报。

并行实施采用 **一票一分支一 worktree**：full 模式 buildm 按工单创建、lean 模式 planm 创建，映射统一由 planm 登记 `docs/plan/worktrees.tsv`；一票只派一个 builde，full 由 buildm、lean 由 planm 只推当前票分支；planm 负责 main 合流与最终回收。禁止多个 builde 共用可写 worktree。

## 文件名（唯一格式，不得自创第二种）

- 通信：`{NN}-{sender}2{receiver}-{YYMMDD}T{HHMM}.md`（落 `docs/inbox/<receiver>/`）
- 状态：`status-{YYYY-MM-DD}.md`（只 planm 写，落 `docs/plan/`）
- 交接：`handoff-{role}-{YYYY-MM-DD}.md`（落 `docs/handoff/`）
- SPEC：`spec{seq}-{slug}-{YYMMDD}T{HHMM}-v{N}.md`（落 `docs/plan/spec/`）
- 验收标准编码：`{seq}.acc{M}-v{N}`（spec 正文内的标题或表格行，不是文件名）
- 调研报告：`{seq}.analysisreport{N}-{slug}-{YYMMDD}T{HHMM}-v{N}.md`（落 `docs/analysis/`）
- 工单：`{seq}.ticket{M}-{slug}-{YYMMDD}T{HHMM}-v{N}.md`（落 `docs/build/`）
- 验证报告：`{seq}.vrf-{slug}-{YYMMDD}T{HHMM}-v{N}.md`（落 `docs/verify/`）
- 实施记录：`{seq}.bld{M}-{slug}-{YYMMDD}T{HHMM}.md`（落 `docs/build/`）

规则：

- 点号后只允许 `acc` / `analysisreport` / `ticket` / `vrf` / `bld`。这份清单在脚本里是 `scripts/check-suite.py` 的 `RESERVED_EXTS`；新增保留字须同时改本行与 `RESERVED_EXTS`，S15 会比对二者，不一致即 FAIL。
- `{seq}` 是 spec 序号，从 `1` 起自增、跨天不重置、作废不回收；`{M}` 是 spec 内的验收标准序号，同 spec 内自增；`{N}` 是同一身份的第 N 版。三者不可混用。
- 时间戳用真实时间，`YYMMDD` 从年份起算（2026-12-10 → `261210`）。写错年份即视为过期件，由 verifym 判红。
- 文件名一律 ASCII 小写，分隔只用 `-` 与 `.`；连续点、下划线、未登记的点文件均非法。大写只有两处例外：
  1. 固定名：`SKILL.md`、`README.md`、`CONVENTIONS.md`、`CHANGELOG.md`、`LICENSE`；
  2. 时间戳分隔符 `T`：`{YYMMDD}T{HHMM}`（如 `261210T1500`）里的 `T` 两侧必须都是数字。
  固定点文件只允许 `.gitignore`、`.gitlab-ci.yml`。
  角色名不在此列：七个技能目录与子代理定义生成物（`harness/agents/<harness>/pvb-<role>.{md,toml}`）全部小写（`pvb-planm` / `pvb-buildm` / `pvb-builde` / `pvb-verifym` / `pvb-deploye` / `pvb-analysism` / `pvb-analysise`），与技能 `name:` 逐字一致。
  机检 `scripts/check-suite.py` 的 S5 按上述固定名、时间戳与点文件白名单实现；新增例外须同时改本节与 S5。
- 版本分隔符是小写 `v`，大写 `V` 写法已废止，出现即 FAIL。

## 通信协议（经理之间两步，缺一不可）

运行时前置：Herdr 主路径必须在 Herdr-managed pane 内执行 `test "${HERDR_ENV:-}" = 1`；Orca 次路径必须先解析 `ORCA_CLI_COMMAND`、`orca-dev`、Linux `orca-ide` 或 `orca`，并用 `<ORCA> status --json` 验证。禁止在 Linux 直接运行裸 `/usr/bin/orca`，也禁止在未验证时跨 runtime 猜 target。

1. **落盘**：写 `docs/inbox/<receiver>/{NN}-{sender}2{receiver}-{YYMMDD}T{HHMM}.md`，含结论、证据路径、需对方做的动作。一次派发写全（目标、范围、判据/工单、分支与基点 SHA、证据落点、回报格式），收件人直接开工，不回复「已收到」；只有缺信息才提问，回复即给结论或读数。
- **证据单一来源与批量交接**：原始读数、日志与报告只落在本部门报告目录或 `docs/build/` 原件，inbox 只引用路径不重复粘贴；同一波次或里程碑的多票交接可合并为一份 inbox（逐票分节）并只响一次门铃，单票仅在需立即并行验证时逐票通知。
2. **门铃**：用 **agent 间通道**通知收件人，不要把文字敲进对方终端输入框：

```
herdr agent prompt "<项目名>-<receiver>" \
  "【pvb {sender}→{receiver}】已写入 {路径}；请先读取 inbox 原件再继续。"
```

- Orca 次路径使用 terminal handle 投递，`terminal send` 仍只用于 shell / REPL：

```
orca-ide orchestration send --to "<terminal-handle>" \
  --subject "【pvb {sender}→{receiver}】已写入 {路径}" \
  --body "请先读取 inbox 原件再继续。" --type handoff --json
```

- 常规门铃默认异步：写入 inbox 后调用 `herdr agent prompt` 但不带 `--wait`；只有用户明确要求当前回合结果或存在硬依赖时，才可显式等待。
- Herdr 通过 `agent prompt`、Orca 通过 `orchestration send` 向经理投递；`pane send-text` / `terminal send` 只用于 shell、REPL 或明确的人工诊断。
- agent 名是 runtime-scoped：每次发送前现查，不缓存旧名或旧 pane ID，不 dual-send。
- 收件人必须在开工前读 inbox 原件，**不接受只凭门铃文字开工**。
- 经理→子代理**不走 inbox**，直接派生 subagent 并把工单写进派生提示。
- planm 委托 analysism 调研时，收件人是 Herdr agent 名 `<项目名>-analysism`（带项目前缀），不是技能名。
- 实现/门/测试缺陷在 full 模式由 verifym 直写 buildm inbox；lean 模式只发 `dispatch-builde` 请求给 planm，planm 只做机械派发，不做缺陷解释或审批。

## 寻址（Herdr 现查，命中必须恰为 1 个）

```
target="<项目名>-planm"
herdr agent get "$target"
```

- Herdr 只接受唯一 live agent 名或当前承载它的 pane ID；不接受 terminal ID 或裸 agent kind。
- 经理 agent 名必须匹配 `[a-z][a-z0-9_-]{0,31}`；因为上限 32 字符，项目前缀不能无限长。
- `herdr agent get` 未命中 = 对端未启动；返回歧义 = 命名冲突。两种都不许猜着投递。
- 批量发现用 `herdr agent list`，读取 `.result.agents[]` 的 `agent` / `pane_id` / `terminal_id` / `agent_status`，不推测 ID。
- 只读**自己的直接下属**的 pane 与屏幕，不越级。

状态件是异步里程碑记录，不承担锁或确认机制；planm 按阶段批量更新，任何人不得为等待状态确认阻塞主线。

## 外部技能

本套件**引用而不 vendored**，一律按名调用；不可用时标 `[SKILL_UNAVAILABLE]`。已知绝对路径时直读其 `SKILL.md`；`pr` 缺失时改用 `gh` / `glab`，仍不可用则 fail closed。

| 技能 | 用者 | 用途 |
|---|---|---|
| `grill-with-docs` / `grilling` | planm | 与用户盘问澄清意图，边谈边出文档 |
| `to-spec` | planm | 本部门直接起草并固化 spec{seq} |
| `to-tickets` | buildm | 把 spec 拆成带 blocking 边的工单 |
| `implement-spec` | buildm | 按 spec + 工单编排实施 |
| `implement` / `tdd` | builde | 实施、先红后绿、内联两轴自审 |
| `research` | analysise | 按一手来源调研并把证据整理成 Markdown |
| `pr` | deploye | 提交合并请求 |
| Brave Search 等 MCP | analysism / analysise | 渠道检索的补充来源 |

`code-review` 是会再派生 reviewer 的编排技能，不绑定给无 pane 的叶子角色；builde / verifym 使用内联 Standards / Spec 清单，避免破坏一层子代理边界。

被外部技能带进来的 `disable-model-invocation` 字段须先从其 frontmatter 删除：该字段让技能只能被人工 `/` 调起，子代理派生时调不到，工作流会静默退化成「agent 自己瞎猜」。本仓技能与根级文档**不得把该字段写成 frontmatter 键**（S19 判 FAIL，`scripts/` 与 `harness/` 不在 S19 扫描范围）；S20 逐角色校验「该用的技能确实被点名」。

## 多 harness 子代理定义

三个子代理（builde / deploye / analysise）在 codex / pi / opencode 三家核心 harness 上派生；claudecode 仅保留兼容定义。机制不同，事实集中在 `scripts/harness-matrix.py`，给人看的差异写在 `harness/<name>.md`。

- 技能只在 `~/.agents/skills` 一处铺设；四家各自的额外技能目录若也放同名实体会重复登记，软链到同一实体不算重复。
- claude / codex / pi / opencode 的子代理定义都是生成物，由 `harness-matrix.py` 的 `render_agent()` 单一来源产出，手改必漂：S21 校验矩阵与差异文档一致，S22 校验生成物逐字节等于渲染结果。
- codex 使用 `~/.codex/agents/*.toml` standalone custom agents；角色身份由 TOML 的 `name` / `description` / `developer_instructions` 承载。
- manager 四个角色是常驻 Herdr agent，不生成 harness 子代理定义；Herdr agent 名是 runtime 身份，不能和技能名混用。

**工具白名单不等于安全沙箱。** 只读角色仍可能通过 `Bash` 写文件；若要硬隔离，必须在 runtime 层配置 sandbox、hooks 或独立用户。本套件的 frontmatter 与 agent 定义是权责契约，不是操作系统级强制边界。

## 验证语义（verifym 与 planm 共用的判据口径）

- 机检判据的退出码即结论：`0` PASS、`1` FAIL、`4` INCONCLUSIVE。这是**被验项目判据**的口径，与套件自检脚本 `scripts/check-suite.py` 的 `0/1/2` 工具退出码无关；`MANUAL` 不得伪造 rc。
- 一段都没真跑过 → INCONCLUSIVE，**不得判 PASS**。
- 机检判据写成「命令 + 预期退出码 + 关键读数 + 负控」；`MANUAL` 写成「步骤 + 预期/实际观察 + `MANUAL-NEG` 反向场景 + 证据」。
- 负控的唯一写者：**改门/改判据的人**（通常是 builde）；verifym 只负责验证负控确实会红。
- 验收颗粒是 spec{seq} 的 `{seq}.acc{M}`，一条 acc 一份读数，不许把多条 acc 合并成一句「已通过」。
- 返工增量复验：以 `verify_head_sha` 固定上次一手读数；HEAD 变化后只重验受影响 acc、负控与受影响门，未受影响 acc 复用上次读数并标注基线 SHA；受影响范围不确定时退回全量。
- `MANUAL` 不是 PASS 豁免：必须记录执行者、步骤、预期/实际观察、`MANUAL-NEG` 反向场景与证据路径；未执行或证据不全记 INCONCLUSIVE。

## 禁止项（全角色）

- 不记录任何 PAT / 凭据值。
- 不写 PRD；不另立需求文档以外的平行规格。
- 不改他人部门目录；不 stash 他人改动；不改他人 worktree。
- 外部技能不可用时标 `[SKILL_UNAVAILABLE]`：已知路径则直读其 `SKILL.md`；否则停在该步骤并报告缺失，不静默跳过。
