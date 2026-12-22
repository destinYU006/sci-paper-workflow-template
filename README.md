# SCI 论文全流程复用模板（CFD / 统计学 / UQ / 溶血）

这是一个**自带 Antigravity 规则与 Skills 的独立论文项目模板**。  
以后每写一篇新论文，只需**复制整个文件夹并改名**，放进你的想法、原始数据和文献，即可按闭环流程完成：**提取 → 核验 → 撰稿（留痕） → 独立红队审稿（优缺点 + 改进方案） → 修改复核 → 去 AI 味定稿 → 推荐免费期刊并按官方要求准备全套投稿资料与改格式**。

---

## 目录说明

- `GEMINI.md`：本项目常驻铁律（禁编造数据、唯一数字源、写审分离、过程留痕）。
- `.agents/skills/`：Antigravity 自动发现的项目技能包：
  - `sci-paper-pipeline`：全流程总控（Stage 0–7）
  - `source-extractor`：从你的原始数据与文献中结构化提取事实账本
  - `cfd-uq-hemolysis`：CFD / ASME V&V 20 / GUM / UQ / ASTM F1841 导管泵溶血领域规范
  - `red-team-reviewer`：独立 5 轨红队审稿（含 `references/external-reviewer-playbook.md` 10 大外部审稿攻击面、独立算术复核及通用 `scripts/build_review_bundle.py` 打包脚本）
  - `academic-humanizer-gate`：定稿去 AI 味与动词强度校准（保护数值、公式、引用键）
  - `numeric-audit`：内置两套确定性校验脚本：`scripts/numeric_consistency.py`（`.tex`/`.bib`/`ESM.md` 审计）与 `scripts/submission_qa.py`（导出后 `.docx`/盲审版/`.bbl`/`.pdf`/`.zip` 终检）
  - `journal-submission-pack`：Stage 7 免费 SCI 期刊推荐、联网核对官方投稿要求、改格式与全套投稿材料生成
  - `manuscript-typesetting-qa`：Word（`.docx`）与 LaTeX（`.tex`/`.bib`/`.pdf`）双轨零瑕疵排版闭环规范（模板锁样式、OMML 原生公式、三线表、防断页/断行、静态与日志硬检、`WINWORD.EXE` COM / `pdflatex` 真机渲染 PDF 与逐页视觉终审）
  - `reference-checking`：三遍式确定性文献审计（Pass 1 提取 → Pass 2 线上库核验/`chimeric`/`preprint_superseded`/DBLP → Pass 3 渲染 PDF 核验）
  - `evidence-calibrated-writing`：融合 `评审注意点.txt` 与精简文风规则（结论强度分级、统计/量纲/`dispersion`/Poiseuille sanity check、一句一论断、禁破折号、`<...>` 内联指令与可选 Overleaf Git 同步；科学克制优先于强硬 brevity）
- `inputs/`：你投放原始材料的地方
  - `idea.md`：写下你的想法、目标期刊和核心假设
  - `data/`：放 CSV、Excel、求解器日志、测试记录
  - `literature/`：放 PDF、标准摘录、笔记和 Zotero 导出的 `references.bib`
- `extracted/`：AI 自动提取生成的可审计账本（`data_ledger.md`、`lit_matrix.md`、`novelty_matrix.md`、`evidence_gaps.md`）
- `logs/writing_log.md`：**写作过程留痕日志**（每一轮提取、撰稿、审核、修改都会记录）
- `manuscript/`：英文 SCI LaTeX 文稿（`main.tex`、`sections/`、`figures/`）
- `reviews/`：每一轮审稿报告、逐条修回记录、跨轮次已锁定约束（`locked_decisions.md`）与跨模型交叉审稿提示词（`CROSS_MODEL_PROMPT.md`）
- `submission/`：Stage 7 选刊与投稿材料包（`journal_shortlist.md`、`journal_guidelines.md`、`SUBMISSION_CHECKLIST.md`、各类材料模板；运行时生成 `backup_pre_format/` 与 `package/`）
- `scripts/`：本篇论文的数据统计 / UQ 复算脚本

---

## 每次怎么执行（直接复制发给 Antigravity）

1. **放材料**：填 `inputs/idea.md`，把原始数据放进 `inputs/data/`，文献 PDF 与 `references.bib` 放进 `inputs/literature/`。
2. **提取 + 规划 + 撰稿（Stage 1–3）**：
   > “请按 `sci-paper-pipeline` 执行 Stage 1 到 Stage 3：先从 `inputs/` 提取生成 `extracted/` 里的三个账本（有缺口直接标出，不要编造），核对统计学/UQ 公式后按证据优先顺序写出 `manuscript/sections/` 英文初稿，并把过程记录到 `logs/writing_log.md`。”
3. **独立红队审核（Stage 4，写审分离）**：
   > “请**启动一个全新的独立审稿子代理**（不要继承当前写作上下文），按 `red-team-reviewer` + `cfd-uq-hemolysis` + `numeric-audit` 全面核验 `manuscript/`，重点找出**知识上的不合理**和**逻辑上的不合理**，列出**好的地方、不足的地方（Fatal/Major/Minor）和具体改进方案**，保存为 `reviews/review_round_1.md`。”
   *（也可以直接**新开一个对话**发送同样的审稿指令，隔离更彻底。）*
4. **按方案修改并复核（Stage 5，含跨轮次防回退）**：
   > “按 `reviews/review_round_1.md` 修改文稿：修改前先打 Git 快照并读取 `reviews/locked_decisions.md` 与历史 `response_round_*.md`（如有冲突先问我）；需要我回真实 CFD/实验补算的项停下来列清单给我，其余直接改并写入 `reviews/response_round_1.md` 与 `locked_decisions.md`，改完核对 `git diff` 并提交。”
   *（改完后再跑一次第 3 步，直到 `Fatal = 0` 且 `Major = 0`。）*
5. **去 AI 味 + 回归校验定稿（Stage 6）**：
   > “按 `academic-humanizer-gate` 对 `manuscript/` 去 AI 味并校准动词强度，完成后运行 `numeric_consistency.py` 并对比改动，确认数字、公式、图表和引用键零误改。”
6. **（强烈推荐）跨模型完整审阅包二次审稿**：运行 `python .agents/skills/red-team-reviewer/scripts/build_review_bundle.py --root .` 生成单文件审阅包，连同 `reviews/CROSS_MODEL_PROMPT.md` 与 PNG/PDF 结果图丢给另一个不同厂商的模型再做 10 点结构/统计/代码审计，破除“同源盲区”。
7. **推荐免费期刊 → 你选定 → 按官方要求改格式并打包投稿材料（Stage 7）**：
   * 先发（推荐阶段）：
     > “按 `journal-submission-pack` 执行 Stage 7A：结合 `manuscript/` 内容与主题，联网核实并推荐 5–8 本合适的**免费（无 APC / 传统订阅 / 混合非 OA / 钻石 OA）SCI 期刊**，标明是否有隐藏版面费/彩图费，写入 `submission/journal_shortlist.md`，**等我选定后再继续**。”
   * 你选定期刊后发（核验 + 改格式 + 备料阶段）：
     > “我选定 ***[期刊名]***。请继续按 `journal-submission-pack` 执行 Stage 7B–7E：联网核实该期刊官方最新投稿指南与 AI 披露政策（记录到 `submission/journal_guidelines.md`），先备份 `manuscript/` 到 `submission/backup_pre_format/`，再严格按该期刊格式修改论文，并在 `submission/package/` 准备好 Cover Letter、Title Page、Highlights、Declarations、Reviewer 模板与 `SUBMISSION_CHECKLIST.md`，最后跑 `numeric_consistency.py` 和 `submission_qa.py` 做回归与导出后终检。”

---

## 科研选图、成图与流程图按需协同指南

项目按“**定量数据图 → 样式/色板库 → 概念流程图 → 配套三线表**”分工集成绘图技能，严格遵循禁编造数据铁律（所有真实定量图均须由真实求解器/Python/MATLAB 输出生成）：

- **定量数据选图、避坑与出版级成图（主入口 `scipilot-figure-skill`，按需联用 `scientific-visualization`）**：
  > “请按 `scipilot-figure-skill` 剖析 `inputs/data/xxx.csv`（`profile_data.py`），结合我要论证的结论推荐图型与 1–2 个备选，主动拦截科研作图错误；确认后按需调用 `scientific-visualization` 的期刊 `.mplstyle`/Okabe-Ito 色板绘制并导出至 `manuscript/figures/`，完成 `visual_qa.py` + 读图复核 + 灰度预览 + `check_figure.py --strict` 自检。”
- **方法流程图、V&V 总体框架图、物理机理图与图文摘要（按需 `scifig-scientific-figure`）**：
  > “请按 `scifig-scientific-figure` 的结构化指南帮我规划 `02_methods.tex` 的 CFD-UQ-实验双轨验证框架图（模块层级、箭头语义、锁定符号与单位），优先输出可编辑矢量方案（TikZ / Mermaid / SVG）或结构化生图提示词；如使用 AI 生图草稿制作非数据概念图，请记录到 `logs/writing_log.md` 以供 Stage 7 AI 披露。”
- **“主图 + 配套精确数值三线表”组合**：按需联用 `publication-chart-skill`（`pubtab`）生成 LaTeX `booktabs` 表格。

---

## 已集成的第三方开源 Skill（共 49 个 = 10 个自建/整合 + 39 个开源精选）

全部已直接放进本项目的 `.agents/skills/`（按需加载，不撑爆上下文），完整来源、commit 与开源协议见 [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md)：

* **K-Dense-AI/scientific-agent-skills**（MIT，11 个）：`scientific-writing`、`statistical-analysis`、`statistical-power`、`statsmodels`、`pymc`、`uncertainty-and-units`、`peer-review`、`citation-management`、`literature-review`、`matplotlib`、`fluidsim`
* **K-Dense-AI/scientific-agents**（MIT，8 个领域专家视角）：`fluid-dynamicist`、`fluid-mechanics-engineer`、`bayesian-statistician`、`biostatistician`、`biomedical-engineer`、`hematologist`、`metrology-scientist`、`numerical-analyst`
* **AIScientists-Dev/academic-humanizer**（MIT，1 个）：`academic-humanizer`
* **Imbad0202/academic-research-skills**（**CC-BY-NC 4.0，非商用学术**，3 个 + `shared/`）：`academic-paper`、`academic-paper-reviewer`、`deep-research`
* **Galaxy-Dawn/claude-scholar**（MIT，10 个）：`nature-writing`、`nature-polishing`、`nature-response`、`citation-verification`、`paper-self-review`、`review-response`、`writing-anti-ai`、`latex-conference-template-organizer`、`publication-chart-skill`、`results-analysis`
* **dvdsosa/scientific-writing-skills**（MIT，3 个，含 `prose_audit.py` 等脚本）：`sciwrite-manuscript`、`sciwrite-prose`、`sciwrite-publish`
* **Haojae/scipilot-figure-skill**（MIT，1 个，含 `profile_data.py`、`visual_qa.py`、`check_figure.py` 等 6 个脚本）：`scipilot-figure-skill`
* **davila7/claude-code-templates**（MIT，1 个，含期刊 `.mplstyle` 与色盲安全色板库）：`scientific-visualization`
* **lilingm963/scifig-ai-scientific-figure-skill**（MIT，1 个，流程图/框架图/机理图/图文摘要结构化与提示词生成）：`scifig-scientific-figure`

---

## 旧版本无损升级（如从 `v1.2.0` 升级到最新版）

已内置 [scripts/upgrade_template.py](scripts/upgrade_template.py)：只更新 `.agents/skills/`、规则与模板，**自动备份旧引擎并严禁覆盖** `inputs/`、`extracted/`、`manuscript/`、`logs/`、你的自定义脚本和历史 `review_round_*` / `response_round_*`；若 `GEMINI.md` 或 `reviews/CROSS_MODEL_PROMPT.md` 在 Git 中有本地修改，会旁置生成 `.new.md` 提醒合并，绝不直接覆盖。

```powershell
# 在线一键从 GitHub 升级旧论文项目（建议先加 --dry-run 预览）
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github --dry-run
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github

# 或离线用下载好的 sci-paper-workflow-template.zip 升级
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-zip "C:\path\to\sci-paper-workflow-template.zip"
```
