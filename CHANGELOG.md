# 变更记录

本文件记录 PVB 套件的结构性与口径性变更。版本遵循 `<major>.<minor>.<patch>`：

- **major**：角色编制、权力划分、产物链形状变化（需要重装与重读契约）
- **minor**：新增检查项、新增保留字、新增必用外部技能
- **patch**：文字修正、锚点同步、负控补组

9 个 `SKILL.md` 各自带 `version:`，其期望值钉在 `scripts/check-suite.py` 的
`SKILL_VERSIONS`；任何升版都必须同时改那张表，否则 S1 判 FAIL —— 版本漂移必须在
diff 里显形。

## 8.1.0 — 2026-12-16

按 P0/P1/P2 继续收紧流程，减少卡点、重复往返与串行等待：

- **P0 补流程缺口**：lean 模式由 planm 建唯一票分支与 worktree 并登记
  `docs/plan/worktrees.tsv`，full 模式 buildm 创建后交 planm 统一登记；
  产物链改为「澄清 → 按需调研 → 起草并固化 spec」；handoff 明确仅在会话结束
  或切换上下文时更新；analysism 的旧「pane 消息」表述改为 inbox + 门铃。
- **P1 去重复与返工**：buildm 不再双重回报 planm（原件留 `docs/build/`，
  verifym/planm 各收一次引用回执）；planm 证据只核一次；planm 合并后仅跑跨票
  受影响集成测试或冒烟；verifym 新增返工增量复验（按 `verify_head_sha` 复用
  未受影响 acc 读数）；builde 明确每票一个 commit。
- **P2 减瓶颈**：lean 独立票 ≥2 或出现返工时强制启用 buildm / 升级 full；
  verifym 独立 acc 域 ≥2 时并行分批执行；analysism 单来源直接取证、≥2 个独立
  取证单元才派生 analysise；原始读数只落报告目录原件，inbox 只引用路径；同一
  波次多票可合并一次 inbox 与门铃。
- 7 份 `SKILL.md` 与 `SKILL_VERSIONS` 升 8.1.0；锚点与负控同步扩到 107 组。

## 8.0.0 — 2026-12-16

**瘦身与减往返**（breaking：角色编制与派生链形状变化，需重装并重读契约）：

- **角色编制 9 → 7**：删除只做中间转手的 `pvb-plane` 与 `pvb-verifye`。
  spec 起草与固化始终由 `pvb-planm` 直接用 `to-spec` 承担；本地 Standards / Spec
  与 acc 验收由 `pvb-verifym` 直接执行，只保留 `pvb-deploye` 跑流水线与提 PR。
  四部门与四权分立不变：4 经理 + 3 子代理（builde / deploye / analysise）。
- **full 模式去一次转派**：`pvb-buildm` 推当前票分支后直接投递
  `docs/inbox/verifym/` 并异步通知 verifym、抄送 planm；verifym 立即开工，
  planm 只核对远端 SHA 与证据，不再做「收 buildm 回执 → 再派 verifym」的中转。
  lean 模式仍由 planm 代推并派 verifym。
- **门去重**：builde 跑定向门，buildm 只核 diff / commit / 证据完整性（缺失、
  含糊或触及共享门才定向复核），verifym 是唯一权威验收，planm 合并后只跑受影响
  集成门，不再重跑全量矩阵。
- **减少重复交流**：一次派发写全（目标、范围、判据/工单、分支与基点 SHA、证据
  落点、回报格式），收件人直接开工、不回复「已收到」；缺信息才提问，回复即给
  结论或读数。full 缺陷直通 buildm、lean 机械派发保持不变。
- **文档与机检同步**：7 份 `SKILL.md` 与 `SKILL_VERSIONS` 升 8.0.0；四 harness
  子代理生成物 20 → 12；锚点、S4/S13/S20/README 计数与负控同步，负控扩到
  102 组（新增直投、门去重、一次派发写全与禁止空回执等退化变异）。

## 7.1.0 — 2026-12-15

- **安装契约**：`skills` 示例升级并修正临时 `HOME`、重复 `-s`、agent 落点与单一
  `~/.agents/skills` 根；目标项目显式保留 `CONVENTIONS.md` 契约快照。
- **可移植派生**：Codex/Pi 生成物改用技能名或 `~/.agents/skills/...`，禁止目标项目
  不存在的裸相对 `pvb-<role>/SKILL.md`。
- **失败回退**：Codex 原生派生失败不得由经理在当前 pane 自代，必须换 harness 或
  标 `[AGENT_UNAVAILABLE]`。
- **MANUAL 验收闭环**：人工项必须有执行者、步骤、预期/实际观察、`MANUAL-NEG`
  与证据路径；缺失记 INCONCLUSIVE，不被 rc 规则错误排除。
- **回报与清理**：builde 的 spec 争议按 full/lean 回报正确经理；同步 OpenCode、
  Claude Code、Herdr 字段说明，删除重复负控与过期注释。
- 九份 `SKILL.md` 与 `SKILL_VERSIONS` 同步升 7.1.0；新增 S23，负控扩到 97 组。

## 7.0.0 — 2026-12-14

- **生产发布隔离**：deploye 的 CD 权限明确限定为 staging/preprod；生产发布与
  回滚必须由用户单独批准。
- **验证目录唯一写者**：verifye/deploye 只向 verifym 回报原始证据，`docs/verify/`
  始终由 verifym 唯一落盘，消除目录写权矛盾。
- **推送权限拆分**：frontmatter 从单一 `push` 改为 `push_ticket` / `push_main`；
  planm 的票分支推送明确标为 lean 兜底，buildm 只持当前票分支权限。
- **lean 快速路径**：lean/低风险由 planm 直接起草 spec；plane 只在 full、跨模块
  或高风险任务中按需派生。
- **并行验证**：锁定 HEAD 后并行派生 verifye 与 deploye；本地 acc 和 CI/PR 不再
  串联等待。
- **门层去重**：builde 只跑定向门，buildm 复跑 ticket 门，planm 只核证据与 SHA；
  verifym 是权威验收，merge 后再跑一次集成门。
- **调研预算**：analysisdpt 改为最小充分证据集，官方来源优先，默认 1–2 个独立
  来源，只有争议或用户经验问题才扩项。
- 九份 `SKILL.md` 与 `SKILL_VERSIONS` 同步升 7.0.0；负控扩到 92 组。

## 6.0.0 — 2026-12-14

- **推送作用域拆分**：`pvb-buildm` 获得当前 spec 票分支的 push 权，只允许
  `git push origin <当前票分支>`，不得 force push、推 main、其它票分支、全部 ref
  或 tag；不得 merge。full 模式由 buildm 推送票分支并在回报中给远端 SHA。
- **主线权保持独立**：`pvb-planm` 继续独掌 main 的 merge 与 push；lean 模式没有
  buildm 时由 planm 代推当前票分支。buildm 不因获得票分支发布权而获得合流权。
- **权属编码升级**：五键 frontmatter 保持不变，`push` 从布尔值改为作用域
  `false` / `ticket` / `all`。`RIGHTS`、S13 与负控同步，新增对 buildm 推 main、
  force push 和共享合流权的退化检测。
- **四权重新划界**：实现与票分支发布权（builddpt）≠ 验证权（verifydpt）≠
  合流与主线发布权（plandpt）≠ 调研与审计权（analysisdpt）。
- 九份 `SKILL.md` 与 `SKILL_VERSIONS` 同步升 6.0.0。负控仍为 86 组，原
  planm 独占票分支 push 的旧负控改为作用域越界负控。

## 5.3.0 — 2026-12-14

- **外部技能绑定调整**：`pvb-analysise` 增加 `research`，按一手来源完成渠道取证；
  `pvb-verifye` 增加 `code-review`，直接对待验 diff 做 Standards / Spec 两轴检查；
  `pvb-verifym` 只裁决 PASS/FAIL/INCONCLUSIVE，不再绑定 `code-review`。
- **Orca 次运行时**：新增 CLI 解析、terminal handle、`orchestration send`、
  worktree 和共享技能契约，Herdr 主路径保持不变。
- `EXT_SKILLS` 增加逐角色精确期望，避免绑定漂移后仅靠“点名存在”蒙混通过。
- 新增三条 S20 负控，覆盖 research / code-review 漏用及 verifym 错绑；
  另新增 Orca runtime 寻址负控；九份 `SKILL.md` 与 `SKILL_VERSIONS` 同步升
  5.3.0，负控 86 组。

## 5.2.0 — 2026-12-14

- **减少验证往返**：full 模式中 verifym 遇到实现缺陷直接写 buildm inbox；
  lean 模式只向 planm 发 `dispatch-builde`，planm 机械派发，不重新解释或审批。
- **动态并行**：删除「无依赖至少 4 个 builde」的固定人数要求，改为按真实独立
  ticket 数全部并行派发。
- **lean profile**：固定 `planm + builde + verifym`；verifye / deploye / buildm /
  plane / analysism 按需启用，verifym 可直接执行只读验收。
- **调研按需**：只有外部证据、技术选型或独立审计需要时才启用 analysisdpt。
- **默认异步**：常规门铃不等待，状态件按里程碑批量更新；只有硬依赖或用户要求
  当前回合结果时才显式等待。
- 九份 `SKILL.md`、`SKILL_VERSIONS` 与负控回归同步升 5.2.0；负控 82 组。

## 5.1.0 — 2026-12-14

- **Codex 适配现代化**：改用 Codex 0.177.4 的 standalone TOML custom agents，
  生成 `harness/agents/codex/pvb-<role>.toml`；四家 harness 共 20 个子代理定义。
  删除 Codex「无定义目录 / 无 `[agents]`」的过期说明。
- **工作区契约修正**：并行实施明确为一票一分支一 worktree，由 buildm 创建并记录，
  planm 推送、合流和回收，避免多个 builde 共用可写工作区。
- **门禁修正**：文件名校验不再放行下划线、伪时间戳、连续点或未登记点文件；
  脚本矩阵改名为 `harness-matrix.py` 以符合自身命名契约。
- **缓存隔离**：S5 不再扫描 `.ruff_cache` 等常见工具缓存；负控基线主动加入缓存夹具。
- **单一来源**：负控检查项集合直接读取 `check-suite.CHECK_IDS`，不再复制 S1–S22。
- **效率与失败语义**：PR 技能缺失时允许使用仓库已配置的 `gh` / `glab`，否则
  deploye 必须报 INCONCLUSIVE；补齐经理 handoff 写权。
- **文档与合规**：修正目录名、版本号、脚本数量、`main` 分支名和 harness 版本；
  新增 MIT `LICENSE`。
- 九份 `SKILL.md`、`SKILL_VERSIONS` 与负控回归同步升 5.1.0；负控 79 组。

## 5.0.0 — 2026-12-14

角色名全部小写化（**breaking**，需重装）。仅改名字，不改角色编制、权力划分、
产物链形状；S1–S22、`ROLES`/`RIGHTS`/`EXT_SKILLS` 的角色集与 77 组负控的**含义**均不变。

- **九个技能目录与 `name:` 全小写**：`pvb-planM` → `pvb-planm`、`pvb-planE` → `pvb-plane`、
  `pvb-buildM` → `pvb-buildm`、`pvb-buildE` → `pvb-builde`、`pvb-verifyM` → `pvb-verifym`、
  `pvb-verifyE` → `pvb-verifye`、`pvb-deployE` → `pvb-deploye`、`pvb-analysisM` → `pvb-analysism`、
  `pvb-analysisE` → `pvb-analysise`。15 个子代理定义生成物（`harness/agents/<harness>/pvb-<role>.md`）
  随 `harness_matrix.AGENT_ROLE_ORDER` 一起小写，由 `gen-harness-agents.py --write` 重新落盘。
- **脚本与负控同步**：`check-suite.py` 的 `DEPARTMENTS` / `RIGHTS` / `SKILL_VERSIONS` /
  `NEG_CONTROL_ROLES` / `NEG_CONTROL_ANCHORS` / `CANON_RULINGS` 键、`harness_matrix.py` 的
  `AGENT_ROLES` / `EXT_SKILLS` 键、`run-negative.py` 的 77 组 old/new 串与夹具路径，
  全部改为小写角色名。
- **S5 少一个例外**：角色名不再含大写，`_is_generated_agent()` 随之删除，
  `filename_ok()` 只剩「固定名 + 时间戳 `T`」两处例外；角色集越界仍由 S22 判。
  `CONVENTIONS.md`「文件名」节同步改成两例外。
- **九份 `SKILL.md` 与 `SKILL_VERSIONS` 同步升 5.0.0**（S1 会校验一致性）。
- **装到本机需重装**：旧的大小写混写软链不会自动跟随。按 README「装到本机」节重跑
  `SKILLS=` / `AGENTS=` 两段（`~/.agents/skills`、四个 harness 的 `skills/` 落点，
  以及 `~/.claude/agents` / `~/.pi/agent/agents` / `~/.config/opencode/agents` 三处子代理定义）；
  旧名软链不删会造成同一技能两份登记。未重装时按 `[SKILL_UNAVAILABLE]` 口径直读 `SKILL.md`。
- **`npx skills` 的小写化冲突消失**：4.0.x 的告警「安装器把目录名小写后与 `name:` 不符」不再成立；
  但 npx 仍是**拷贝**且只装 9 份 `SKILL.md`（不装 15 个子代理定义），生产安装继续走软链。
  外部技能（`grill-with-docs` 等）的小写化核对仍是必要动作。
- 本条之前的版本条目保留历史原貌（含当时的大小写混写角色名），不随改名回改。

## 4.0.1 — 2026-12-14

- `pvb-verifym` 新增**发现问题主动上报**纪律：测试/验证发现的问题不等收敛或用户追问，及时经 `orca orchestration send` 通知 planm，消息必须含具体问题描述（命令/rc/读数）、问题位置、原因、建议解决方案；落盘 inbox 与门铃同时做。同步更新 `CANON_RULINGS` 锚点与 `SKILL_VERSIONS`（verifym 4.0.1）。

## 4.0.0 — 2026-12-11

项目改名 PVB，组织从「四部门」改说成「两块」；角色编制、四权分立语义、
S1–S22 编号、77 组负控与所有口径锚点的**含义**均不变，只换名字与组织表述。
九份 `SKILL.md` 与 `SKILL_VERSIONS` 同步升 4.0.0（S1 会校验一致性）。

- **技能名前缀全部更换**：九个技能目录、15 个 agent 定义生成物、
  脚本字面量与负控 old/new 串、`CANON_RULINGS` 键、文档里的旧前缀一律改为 `pvb-*`。
  旧前缀的同名软链**不会自动跟随**，装到本机需按 README「装到本机」节重装（`SKILLS=` 与 `AGENTS=`
  变量、`~/.agents/skills` 软链、`~/.claude/agents` / `~/.pi/agent/agents` /
  `~/.config/opencode/agents` 三处子代理定义）。未重装时按 `[SKILL_UNAVAILABLE]`
  口径直读 `SKILL.md`。
- **组织两块**：**P&V 块**（定义需求 / 规划 / 验收）= plandpt + verifydpt +
  analysisdpt（6 角色）；**Builder 块**（构建实施）= builddpt（3 角色）。两块不是
  新的权力层，四权分立仍是底线；契约组织表新增「所属块」列。
- 本条之前的版本条目保留历史原貌（含当时的旧技能前缀与「四部门」说法），
  它们是已发生的事实，不随改名回改。

## 3.1.1 — 2026-12-11

文档矛盾清理与机检逃逸加固，幂等改动（角色编制、口径、版本表不变）：

- **文档矛盾**：planm 委托调研的收件人从裸 `analysism` 改为 `<项目名>-analysism`（原写法 pane 命中为 0，委托会静默丢件）；契约四权分立句把「verifye 判 PASS/FAIL」改为 verifye 出读数、verifym 据读数判定（原写法与 verifye「不判 PASS」边界冲突）；analysism 的「只读」限定为对他人产物只读（它本就是 `docs/analysis/` 唯一写者）；deploye 的证据落点明确为 `docs/verify/`；契约的 `disable-model-invocation` 规则区分「外部技能文件须删字段」与「本仓不得写成键（S19）」；CHANGELOG 删掉无来源的 f157 引用。
- **机检逃逸加固**（均配负控）：S13 的否定判定改走 `_negated()`，堵住「无碍，合并由本角色执行」这类假否定词绕过；S18 的 `POSITIVE_PRD` 补「另有/出/准备/提供/编制」，堵住「另有 PRD 供参考」；S3 锚点自我封闭补句后续写判定，堵住「…不判 PASS。」后接「此时可以让本部门代为裁决」；S6 的 `\bpba\b` / `\bdmt\b` 改 lookaround，堵住中文紧邻字母时 ASCII 词边界不成立。
- 负控 73 组 → **77 组**（新增 S3 锚点续写、S6 中文紧贴 pba、S13 假否定词、S18 另有 PRD 各一条），README 与 pre-commit 注释同步。

## 3.1.0 — 2026-12-11

补全四 harness 子代理定义功能，把它从半成品接进机检与提交门：

### 机检与负控

- **S21**：四 harness 矩阵（`scripts/harness_matrix.py`）与差异文档（`harness/<name>.md`）一致——逐家锚住实测版本、统一安装根、harness 名与子代理机制，并校验文档集合与矩阵一一对应。
- **S22**：子代理定义生成物逐字节等于 `harness_matrix.render_agent()`，手改/漏文件/多文件都 FAIL。与 `gen-harness-agents.py --check` 共用同一判定。
- 检查项 S1–S20 → **S1–S22**；负控 70 组 → **73 组**，新增 S21 两条（改安装根、改标题）、S22 两条（手改白名单、多出未登记角色），另删一条与既有 S5 变异同手法的重复项。README 的区间与条数同步。
- `harness/` 登记进非技能目录，生成物文件名（带大写 E/M）开精确例外，不把大写放行到全树。

### 兼容性实测修正

- 四家实测版本全部刷新：claude 2.1.337→2.1.345、codex 0.174.0→0.177.1、pi 1.8.0→1.9.1、opencode 2.4.5→2.5.1；矩阵与差异文档同步。
- 删掉 opencode「`~/.opencode/skills` 不是发现根」的过期说法（2.5.1 实测该目录参与发现）。
- `scripts/pre-commit` 注释的负控组数 48 → 73。

### 审计清理

- **死代码**：`check-suite.py` 的 `SELF_REF`（定义后从未引用）、`Report.warn()` 与 `--strict`（`warn()` 从未被调用，该开关是空功能）、`NON_SKILL_DIRS` 里不存在的 `tests`、`harness_matrix._common_body()` 未使用的 `harness` 形参，全部删除。
- **单一来源**：外部技能绑定表从两份（`check-suite.REQUIRED_EXT_SKILLS` + `harness_matrix.EXT_SKILLS`）并成一份，S20 改读 `harness_matrix.EXT_SKILLS`；原注释称 S20 用它、实际没用，已一并纠正。
- **文档矛盾**：README「verifye 判 PASS」改 verifym（与 `pvb-verifye` 边界冲突）；契约 `acc{MM}` 改 `acc{M}`；`paneName=analysism`（带项目前缀）改为 `<项目名>-analysism`（原写法自相矛盾，锚点同步）；「例外只有三类」补齐 `CHANGELOG.md` 与生成物角色名两类实际例外；删掉无人使用的 `researchReport` / `analysisReport` 术语规则；README 把「四家只铺一处」与五家软链落点的冲突写清（`.codebuddy` / `.hermes` 未实测、不进矩阵）；S19 扫描范围表述改为「技能与根级文档」（`scripts/` 与 `harness/` 不在扫描范围）。
- **过期事实**：`implement-spec` 只在 `~/.claude/skills` 有、`pr` 全盘未装，写进 README 的 `[SKILL_UNAVAILABLE]` 提示；三份 harness 文档的装法去掉硬编码 `/home/pxy/skills/pvb`，改 `git rev-parse --show-toplevel`。

## 3.0.0 — 2026-12-10

按「spec 驱动、四部门九角色」重写整套契约。**不兼容 2.x**：角色名、目录、产物
文件名全部更换。

### 编制

- 四部门：`plandpt`（planm / plane）、`builddpt`（buildm / builde）、
  `verifydpt`（verifym / verifye / deploye）、`analysisdpt`（analysism / analysise）。
- 四权分立：实现与 commit 权（builddpt）≠ 验证权（verifydpt）≠ 推送与合流权
  （plandpt）≠ 调研与审计权（analysisdpt）。
- 新增 `pvb-deploye`：PR 提交、testcase / CI / CD 执行归它，但**不 push、不 merge、
  不发布**。此前「发布」既无归属也无禁令，实际是谁都能做。
- 经理仍是常驻 pane，子代理无 pane。

### 契约

- frontmatter 声明键从四键扩成 **五键** `pane / push / merge / commit / pr`，
  `pr` 单列出来盯住「提 PR 不是合流」这条缝。
- 产物链改为单向 spec 驱动：grill → plane 起草（不落盘）→ 委托 analysisdpt 调研 →
  planm 固化 `spec{seq}`（含 `{seq}.acc{M}`）→ buildm `to-tickets` → builde 并行实施
  → planm 先推票分支 → verifydpt 验收 + deploye 跑流水线 → PASS 后 planm 合流。
- **不写 PRD**：产品规格只存 spec 文档。新增 S18 机检。
- 无依赖工单派满并行且不少于 4 个 builde，写进契约与 planm / buildm 两处锚点。
- 目录改为 `docs/plan/spec`、`docs/build`、`docs/verify`、`docs/analysis`、
  `docs/handoff`、`docs/inbox/<role>`。
- 保留字改为 `acc / analysisreport / ticket / vrf / bld`。
- 版本分隔符统一小写 `v`，大写 `V` 写法废止。

### 机检（`scripts/check-suite.py`）

检查项 S1–S17 → **S1–S20**，新增三项：

- **S18 只存 spec**：九份技能与契约都必须以否定形态声明「不写 PRD」，且不得出现
  正向 PRD 断言。
- **S19 技能调用字段**：任何文件不得把 `disable-model-invocation` 写成 frontmatter
  键 —— 该字段让被引用技能只能人工 `/` 调起，子代理派生时调不到，工作流会静默
  退化。判「键行」而不是「字段名出现」，文档才能直呼其名地讲这条规则。
- **S20 必用技能**：七个角色各自必须点名各自负责的外部技能（planm 的
  `grill-with-docs` / `grilling` / `to-spec`、buildm 的 `to-tickets` /
  `implement-spec`、builde 的 `implement` / `tdd` / `code-review` 等）。只查
  「## 工作流」节：description 里通常也写着技能名，删步骤里的点名时按全文查会漏。

同时修掉三处实测逃逸：

- `WRITE_VERB` 排除「合并请求」（deploye 提 PR 被误判成自揽合流权）。
- 经理侧 pane / 收件箱检查从白名单改成「占有动词 + 自指」合取，合法描述句不再
  大面积误报，而「本经理持有两个 pane」「收件箱由本经理统一代收」仍被抓住。
- S13 自指扩权检查放行「…归 planm」的正名句，自揽仍由按分句切的写动词检查兜住。

### 负控（`scripts/run-negative.py`）

变异表整表重写：55 组（旧契约）→ **70 组**，覆盖 S1–S20 全部 20 项。新增的逃逸面
都配了变异：结论表私加第四档、契约级口径反转、「视情况可记通过」换词、
委托收件人从 pane 名改成技能名、私开未登记技能目录、技能目录私加参考件、
经理多持 pane、经理代收收件箱、`pr: false` 角色自揽提 PR、绕过合流权直接
commit 到 main。

### 工程

- 首次纳入版本控制，并加 `scripts/pre-commit` 钩子：`git commit` 前跑
  `check-suite.py` 与 `run-negative.py`，任一失败即拒绝提交。
- 新增本 CHANGELOG。

## 2.1.0 — 2026-12-10（未纳入版本控制）

审计发现机检系统性假绿：12 组负控变异里 8 组 `rc=0` 逃逸，且逃逸全部属
「语义反转 / 扩权」类 —— 判定全靠「关键词在不在」，改一种说法就过。

- 引入逐字口径锚点 `CANON_RULINGS` / `NEG_CONTROL_ANCHORS` / `CONVENTIONS_ANCHORS`
  与锚点自我封闭检查（锚点后紧跟括号/逗号即判「追加例外」）。
- 引入 `RIGHTS` 权属期望表与 `SKILL_VERSIONS`，把声明与期望值逐角色比对。
- 检查项扩到 S1–S17，负控变异扩到 55 组。
