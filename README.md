<div align="center">

# 🧬 SCI 论文全流程复用模板
### CFD · 统计学 · 不确定度量化 (UQ) · 导管泵溶血 (Hemolysis)

**自带 Antigravity 规则与 49 个精选 Skills 的独立科研论文工程模板**

[![Release](https://img.shields.io/badge/Release-v1.7.0-0072B2?style=for-the-badge)](https://github.com/destinYU006/sci-paper-workflow-template/releases/latest)
[![Skills](https://img.shields.io/badge/Skills-49%20(10%20Core%20%2B%2039%20OSS)-009E73?style=for-the-badge)](THIRD_PARTY_SKILLS.md)
[![Audit](https://img.shields.io/badge/Zero--Hallucination-Single%20Source%20of%20Truth-D55E00?style=for-the-badge)](GEMINI.md)
[![Submission QA](https://img.shields.io/badge/Stage%207E-Full--Package%20Parity-56B4E9?style=for-the-badge)](submission/SUBMISSION_CHECKLIST.md)

[核心铁律](#-核心工程铁律) · [闭环流程图](#-端到端闭环工作流stage-07e) · [目录结构](#-项目目录总览) · [分步执行指令](#-直接复制发给-antigravity-的每步指令) · [科研选图与流程图](#-科研选图成图与流程图协同矩阵) · [无损升级](#-旧版本无损升级)

</div>

---

以后每写一篇新论文，只需**复制整个文件夹并改名**，放入你的想法、原始数据和文献，即可按严格可审计的闭环流程完成：

> **结构化提取 → 竞品查新 → 统计/UQ 复算 → 证据优先撰稿（留痕） → 独立红队审稿 → 防回退修回 → 去 AI 味定稿 → 跨模型盲区交叉审查 → 免费 SCI 期刊推荐与官网核验 → 全投稿包同级审校与双轨排版终检**

> [!IMPORTANT]
> **四大常驻铁律（见 [GEMINI.md](GEMINI.md)）**：
> 1. **零编造与唯一数字源**：严禁估算或润色篡改任何数值、$p$ 值、置信区间与参考文献；正文、图表与投稿包所有数字必须溯源至 `extracted/data_ledger.md` 与 `inputs/literature/references.bib`。
> 2. **写审严格分离**：Stage 4 与 Stage 7E 必须启动**全新独立上下文/子代理**执行红队审查，杜绝“既当运动员又当裁判员”。
> 3. **跨轮次防回退**：修回前强制 Git 快照，读取 `reviews/locked_decisions.md`；新审稿意见与已锁定规则冲突时先停下请示。
> 4. **投稿全套件与正文同级处理**：Cover Letter、Highlights、Title Page、Declarations、Graphical Abstract、Rebuttal 与 ESM 必须与正文共用同一套证据校准、去 AI 味、确定性脚本与独立红队审校门禁。

---

## 🔄 端到端闭环工作流（Stage 0–7E）

```mermaid
flowchart LR
    S0["Stage 0–1.5<br/>材料清点与账本提取<br/>data_ledger / lit_matrix / novelty"] --> S2["Stage 2<br/>证据矩阵 · 统计/UQ 复算<br/>图表选型与避坑规划"]
    S2 --> S3["Stage 3<br/>证据优先撰稿<br/>Methods→Results→Discussion→Intro/Abs"]
    S3 --> S4["Stage 4<br/>独立隔离红队审稿<br/>10大攻击面 + 独立算术复核"]
    S4 -->|"Fatal>0 或 Major>0"| S5["Stage 5<br/>Git 快照 + 防回退修回<br/>locked_decisions.md"]
    S5 --> S4
    S4 -->|"Fatal=0 & Major=0"| S6["Stage 6–6.5<br/>去 AI 味 + 回归校验<br/>跨模型完整审阅包二次审计"]
    S6 --> S7A["Stage 7A–7B<br/>免费 SCI 期刊推荐<br/>硬停等选刊 + 官网核验指南"]
    S7A --> S7C["Stage 7C–7E<br/>备份并改格式 · 双轨排版 QA<br/>全投稿包同级审校与独立红队终审"]
```

---

## 📁 项目目录总览

| 目录 / 文件 | 核心职责 | 关键产物 / 说明 |
| :--- | :--- | :--- |
| [GEMINI.md](GEMINI.md) | **项目常驻铁律** | 零编造、写审分离、10 点结构闸门、投稿全套件同级审校与防回退规则 |
| `.agents/skills/` | **Antigravity 自动发现技能库（49 个）** | 10 个核心自建/整合技能 + 39 个第三方开源精选技能（按需加载，不撑爆上下文） |
| `inputs/` | **原始材料投放区** | `idea.md`（想法/目标刊）、`data/`（CSV/Excel/求解器日志）、`literature/`（PDF 与 `references.bib`） |
| `extracted/` | **可审计事实账本** | `data_ledger.md`、`lit_matrix.md`、`novelty_matrix.md`、`evidence_gaps.md` |
| [logs/writing_log.md](logs/writing_log.md) | **全过程留痕日志** | 每一轮提取、撰稿、绘图 AI 工具使用、审核与修回的完整时间线 |
| `manuscript/` | **英文 SCI LaTeX 文稿** | `main.tex`、`sections/`（`00_abstract`–`05_conclusion`）、`figures/` |
| `reviews/` | **审稿与防回退档案** | `review_round_N.md`、`response_round_N.md`、`submission_review.md`、`locked_decisions.md`、[CROSS_MODEL_PROMPT.md](reviews/CROSS_MODEL_PROMPT.md) |
| `submission/` | **Stage 7 选刊与全套投稿包** | `journal_shortlist.md`、`journal_guidelines.md`、[SUBMISSION_CHECKLIST.md](submission/SUBMISSION_CHECKLIST.md) 及 7 份已接入正文同级审校标准的投稿模板；运行时生成 `backup_pre_format/` 与 `package/` |
| `scripts/` | **论文专属复算与模板升级脚本** | 存放 GCI / NIH / GUM / UQ / 统计脚本，内置 [upgrade_template.py](scripts/upgrade_template.py) |

<details>
<summary><b>展开查看 10 个核心自建 / 整合技能包说明</b></summary>

| 技能名 | 职责定位 |
| :--- | :--- |
| `sci-paper-pipeline` | 全流程总控（Stage 0–7E），串联提取、规划、撰稿、隔离审稿、修回、定稿与投稿 |
| `source-extractor` | 从 `inputs/data/` 与 `inputs/literature/` 结构化提取事实账本与缺口清单 |
| `cfd-uq-hemolysis` | CFD / ASME V&V 20 / GUM / UQ / ASTM F1841 导管泵溶血与统计识别领域红线 |
| `red-team-reviewer` | 独立 5 轨红队审稿 + Stage 7E 全投稿包同级审计（含 `external-reviewer-playbook.md` 10 大攻击面、独立算术复核与 `build_review_bundle.py`） |
| `evidence-calibrated-writing` | 结论强度阶梯、统计/量纲/`dispersion`/Poiseuille sanity check、一句一论断与投稿包克制写作规范 |
| `academic-humanizer-gate` | 正文与全套投稿材料去 AI 味、清除推销套话并校准动词强度（保护数值、公式、星号与引用键） |
| `numeric-audit` | 内置两大确定性门禁脚本：`numeric_consistency.py`（`.tex`/`.bib`/`ESM.md`/`submission/package/*.md`）与 `submission_qa.py`（全投稿包、Highlights 字符数、`.docx`/盲审版/`.bbl`/`.pdf`/`.zip` 终检） |
| `manuscript-typesetting-qa` | Word（`.docx`）与 LaTeX（`.tex`/`.bib`/`.pdf`）双轨零瑕疵排版闭环（模板锁样式、OMML 原生公式、三线表、`WINWORD.EXE` COM / `pdflatex` 真机渲染与逐页视觉终审） |
| `reference-checking` | 三遍式确定性文献审计（Pass 1 提取 → Pass 2 线上库核验/`chimeric`/`preprint_superseded`/DBLP → Pass 3 渲染 PDF 核验） |
| `journal-submission-pack` | Stage 7 免费（$0 APC）SCI 期刊推荐、官网指南核验、备份改格式、全套材料准备与同级审校 |

</details>

---

## 🚀 直接复制发给 Antigravity 的每步指令

### 0️⃣ 投放原始材料
填写 [inputs/idea.md](inputs/idea.md)，将原始 CSV/Excel/求解器日志放入 `inputs/data/`，文献 PDF 与 Zotero 导出的 `references.bib` 放入 `inputs/literature/`。

### 1️⃣ 提取 + 规划 + 撰稿（Stage 1–3）
> 请按 `sci-paper-pipeline` 执行 Stage 1 到 Stage 3：先从 `inputs/` 提取生成 `extracted/` 里的三个账本（有缺口直接标出，不要编造），核对统计学/UQ 公式后按证据优先顺序写出 `manuscript/sections/` 英文初稿，并把过程记录到 `logs/writing_log.md`。

### 2️⃣ 独立红队审核（Stage 4 · 写审分离）
> 请**启动一个全新的独立审稿子代理**（不要继承当前写作上下文），按 `red-team-reviewer` + `cfd-uq-hemolysis` + `numeric-audit` 全面核验 `manuscript/`，重点找出**知识上的不合理**和**逻辑上的不合理**，列出**好的地方、不足的地方（Fatal/Major/Minor）和具体改进方案**，保存为 `reviews/review_round_1.md`。

*(也可直接**新开一个对话**发送以上指令，实现更彻底的上下文隔离。)*

### 3️⃣ 按方案修改并防回退复核（Stage 5）
> 按 `reviews/review_round_1.md` 修改文稿：修改前先打 Git 快照并读取 `reviews/locked_decisions.md` 与历史 `response_round_*.md`（如有冲突先问我）；需要我回真实 CFD/实验补算的项停下来列清单给我，其余直接改并写入 `reviews/response_round_1.md` 与 `locked_decisions.md`，改完核对 `git diff` 并提交。

*(修改后重新执行第 2 步独立审稿，循环直至 `Fatal = 0` 且 `Major = 0`。)*

### 4️⃣ 去 AI 味与回归校验定稿（Stage 6）
> 按 `academic-humanizer-gate` 对 `manuscript/` 去 AI 味并校准动词强度，完成后运行 `numeric_consistency.py` 并对比改动，确认数字、公式、图表和引用键零误改。

### 5️⃣ 跨模型完整审阅包二次审稿（Stage 6.5 · 强烈推荐）
运行打包命令生成单文件审阅包，连同 [reviews/CROSS_MODEL_PROMPT.md](reviews/CROSS_MODEL_PROMPT.md) 与 PNG/PDF 结果图发送给**另一个不同厂商的模型**，破除“同源盲区”：
```powershell
python .agents/skills/red-team-reviewer/scripts/build_review_bundle.py --root .
```

### 6️⃣ 免费 SCI 期刊推荐 → 选刊 → 全投稿包同级审校（Stage 7）
- **第一步（推荐免费期刊并等待你选定）**：
  > 请按 `journal-submission-pack` 执行 Stage 7A：结合 `manuscript/` 内容与主题，联网核实并推荐 5–8 本合适的**免费（无 APC / 传统订阅 / 混合非 OA / 钻石 OA）SCI 期刊**，标明是否有隐藏版面费/彩图费，写入 `submission/journal_shortlist.md`，**等我选定后再继续**。
- **第二步（核验官网 + 改格式 + 全套材料同级审校）**：
  > 我选定 ***[期刊名]***。请继续按 `journal-submission-pack` 执行 Stage 7B–7E：联网核实该期刊官方最新投稿指南与 AI 披露政策（记录到 `submission/journal_guidelines.md`），先备份 `manuscript/` 到 `submission/backup_pre_format/`，再严格按该期刊格式修改论文，并在 `submission/package/` 准备好 Cover Letter、Title Page、Highlights、Declarations、Graphical Abstract Brief、Reviewer 模板（修回时含 Response to Reviewers）与 `SUBMISSION_CHECKLIST.md`。**对投稿包所有文件执行与正文相同的 skill 处理**：`evidence-calibrated-writing`（结论、条件性边界 `P3`、标题/数量/数值与正文一致且准确严谨克制）→ `academic-humanizer-gate`（去 AI 味/禁推销夸张词）→ `manuscript-typesetting-qa`（所有 `.docx`/`.pdf` 配套件）→ `numeric_consistency.py` + `submission_qa.py` → **启动全新独立子代理**按 `red-team-reviewer` 出具 `reviews/submission_review.md`（直到 `Fatal = 0` 且 `Major = 0`）。

---

## 🎨 科研选图、成图与流程图协同矩阵

项目按“**定量数据图 → 期刊样式/色板 → 概念流程图 → 配套三线表**”精确分工，严守零编造数据铁律：

| 任务场景 | 主力 Skill | 协同 Skill（按需） | 核心能力与硬性护栏 |
| :--- | :--- | :--- | :--- |
| **定量数据选图、避坑与成图** | `scipilot-figure-skill` | `scientific-visualization` | `profile_data.py` 数据剖析 → 推荐图型 + 备选 → 主动拦截 18 类作图错误 → 期刊 `.mplstyle`/Okabe-Ito 色板 → `visual_qa.py` + 读图复核 + 灰度检查 + `check_figure.py --strict` |
| **方法流程图 / 框架图 / 机理图 / 图文摘要** | `scifig-scientific-figure` | `evidence-calibrated-writing` | `flowchart_and_framework_structuring.md` 结构化拓扑 + `build_figure_prompt.py`；优先可编辑矢量（TikZ/Mermaid/SVG），**严禁 AI 生图绘制任何定量数据曲线/云图**，AI 草稿需记录至 `logs/writing_log.md` |
| **主图 + 精确数值配套三线表** | `publication-chart-skill` | `manuscript-typesetting-qa` | `pubtab` / `booktabs` 出版级三线表、多面板组合与最终 PDF 逐页视觉核验 |

<details>
<summary><b>展开复制：选图画图 & 流程图专用提示词</b></summary>

- **定量数据选图与成图**：
  > 请按 `scipilot-figure-skill` 剖析 `inputs/data/xxx.csv`（`profile_data.py`），结合我要论证的结论推荐图型与 1–2 个备选，主动拦截科研作图错误；确认后按需调用 `scientific-visualization` 的期刊 `.mplstyle`/Okabe-Ito 色板绘制并导出至 `manuscript/figures/`，完成 `visual_qa.py` + 读图复核 + 灰度预览 + `check_figure.py --strict` 自检。
- **方法流程图与 V&V 框架图**：
  > 请按 `scifig-scientific-figure` 的结构化指南帮我规划 `02_methods.tex` 的 CFD-UQ-实验双轨验证框架图（模块层级、箭头语义、锁定符号与单位），优先输出可编辑矢量方案（TikZ / Mermaid / SVG）或结构化生图提示词；如使用 AI 生图草稿制作非数据概念图，请记录到 `logs/writing_log.md` 以供 Stage 7 AI 披露。

</details>

---

## 🧩 已集成的第三方开源 Skill（共 49 个 = 10 Core + 39 OSS）

全部已直接放进 `.agents/skills/`，完整来源、Commit 与开源协议见 [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md)（许可文本保存于 `.agents/third_party_licenses/`）：

| 上游开源仓库 | 协议 | 数量 | 包含技能 |
| :--- | :---: | :---: | :--- |
| **K-Dense-AI/scientific-agent-skills** | MIT | 11 | `scientific-writing`、`statistical-analysis`、`statistical-power`、`statsmodels`、`pymc`、`uncertainty-and-units`、`peer-review`、`citation-management`、`literature-review`、`matplotlib`、`fluidsim` |
| **K-Dense-AI/scientific-agents** | MIT | 8 | `fluid-dynamicist`、`fluid-mechanics-engineer`、`bayesian-statistician`、`biostatistician`、`biomedical-engineer`、`hematologist`、`metrology-scientist`、`numerical-analyst` |
| **Galaxy-Dawn/claude-scholar** | MIT | 10 | `nature-writing`、`nature-polishing`、`nature-response`、`citation-verification`、`paper-self-review`、`review-response`、`writing-anti-ai`、`latex-conference-template-organizer`、`publication-chart-skill`、`results-analysis` |
| **Imbad0202/academic-research-skills** | CC-BY-NC 4.0 | 3 + `shared/` | `academic-paper`、`academic-paper-reviewer`、`deep-research`（仅限非商用学术/个人使用） |
| **dvdsosa/scientific-writing-skills** | MIT | 3 | `sciwrite-manuscript`、`sciwrite-prose`、`sciwrite-publish` |
| **AIScientists-Dev/academic-humanizer** | MIT | 1 | `academic-humanizer` |
| **Haojae/scipilot-figure-skill** | MIT | 1 | `scipilot-figure-skill`（含 `profile_data.py`、`visual_qa.py`、`check_figure.py` 等 6 个脚本） |
| **davila7/claude-code-templates** | MIT | 1 | `scientific-visualization`（期刊 `.mplstyle` 与 Okabe-Ito/Paul Tol 色板库） |
| **lilingm963/scifig-ai-scientific-figure-skill** | MIT | 1 | `scifig-scientific-figure`（流程图/框架图/机理图/图文摘要结构化与提示词生成） |

---

## 🔁 旧版本无损升级

已内置 [scripts/upgrade_template.py](scripts/upgrade_template.py)：仅更新 `.agents/skills/`、规则与模板，**自动备份旧引擎并严禁覆盖** `inputs/`、`extracted/`、`manuscript/`、`logs/`、自定义脚本与历史 `review_round_*` / `response_round_*`；若 `GEMINI.md` 或 `reviews/CROSS_MODEL_PROMPT.md` 在 Git 中有本地修改，会旁置生成 `.new.md` 提醒合并，绝不直接覆盖。

```powershell
# 在线一键从 GitHub 升级旧论文项目（建议先加 --dry-run 预览）
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github --dry-run
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github

# 或离线用下载好的 sci-paper-workflow-template.zip 升级
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-zip "C:\path\to\sci-paper-workflow-template.zip"
```
