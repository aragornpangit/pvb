# 变更记录

本文件记录 PBV 套件的结构性与口径性变更。版本遵循 `<major>.<minor>.<patch>`：

- **major**：角色编制、权力划分、产物链形状变化（需要重装与重读契约）
- **minor**：新增检查项、新增保留字、新增必用外部技能
- **patch**：文字修正、锚点同步、负控补组

9 个 `SKILL.md` 各自带 `version:`，其期望值钉在 `scripts/check-suite.py` 的
`SKILL_VERSIONS`；任何升版都必须同时改那张表，否则 S1 判 FAIL —— 版本漂移必须在
diff 里显形。

## 3.0.0 — 2026-12-10

按「spec 驱动、四部门九角色」重写整套契约。**不兼容 2.x**：角色名、目录、产物
文件名全部更换。

### 编制

- 四部门：`planDpt`（planM / planE）、`buildDpt`（buildM / buildE）、
  `verifyDpt`（verifyM / verifyE / deployE）、`analysisDpt`（analysisM / analysisE）。
- 四权分立：实现与 commit 权（buildDpt）≠ 验证权（verifyDpt）≠ 推送与合流权
  （planDpt）≠ 调研与审计权（analysisDpt）。
- 新增 `pbv-deployE`：PR 提交、testcase / CI / CD 执行归它，但**不 push、不 merge、
  不发布**。此前「发布」既无归属也无禁令，实际是谁都能做。
- 经理仍是常驻 pane，子代理无 pane。

### 契约

- frontmatter 声明键从四键扩成 **五键** `pane / push / merge / commit / pr`，
  `pr` 单列出来盯住「提 PR 不是合流」这条缝。
- 产物链改为单向 spec 驱动：grill → planE 起草（不落盘）→ 委托 analysisDpt 调研 →
  planM 固化 `spec{seq}`（含 `{seq}.acc{M}`）→ buildM `to-tickets` → buildE 并行实施
  → planM 先推票分支 → verifyDpt 验收 + deployE 跑流水线 → PASS 后 planM 合流。
- **不写 PRD**：产品规格只存 spec 文档。新增 S18 机检。
- 无依赖工单派满并行且不少于 4 个 buildE，写进契约与 planM / buildM 两处锚点。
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
- **S20 必用技能**：七个角色各自必须点名 f157 规格指定的外部技能（planM 的
  `grill-with-docs` / `grilling` / `to-spec`、buildM 的 `to-tickets` /
  `implement-spec`、buildE 的 `implement` / `tdd` / `code-review` 等）。只查
  「## 工作流」节：description 里通常也写着技能名，删步骤里的点名时按全文查会漏。

同时修掉三处实测逃逸：

- `WRITE_VERB` 排除「合并请求」（deployE 提 PR 被误判成自揽合流权）。
- 经理侧 pane / 收件箱检查从白名单改成「占有动词 + 自指」合取，合法描述句不再
  大面积误报，而「本经理持有两个 pane」「收件箱由本经理统一代收」仍被抓住。
- S13 自指扩权检查放行「…归 planM」的正名句，自揽仍由按分句切的写动词检查兜住。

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
