# SCI 论文全流程复用模板（CFD / 统计学 / UQ / 溶血）

这是一个**自带 Antigravity 规则与 Skills 的独立论文项目模板**。  
以后每写一篇新论文，只需**复制整个文件夹并改名**，放进你的想法、原始数据和文献，即可按闭环流程完成：**提取 → 核验 → 撰稿（留痕） → 独立红队审稿（优缺点 + 改进方案） → 修改复核 → 去 AI 味定稿**。

---

## 目录说明

- `GEMINI.md`：本项目常驻铁律（禁编造数据、唯一数字源、写审分离、过程留痕）。
- `.agents/skills/`：Antigravity 自动发现的项目技能包：
  - `sci-paper-pipeline`：全流程总控（Stage 0–6）
  - `source-extractor`：从你的原始数据与文献中结构化提取事实账本
  - `cfd-uq-hemolysis`：CFD / ASME V&V 20 / GUM / UQ / ASTM F1841 导管泵溶血领域规范
  - `red-team-reviewer`：独立审稿（输出**好的地方 + 不足的地方 + 改进方案 + 模拟结论**）
  - `academic-humanizer-gate`：定稿去 AI 味与动词强度校准（保护数值、公式、引用键）
  - `numeric-audit`：内置 Python 一致性校验脚本 `scripts/numeric_consistency.py`
- `inputs/`：你投放原始材料的地方
  - `idea.md`：写下你的想法、目标期刊和核心假设
  - `data/`：放 CSV、Excel、求解器日志、测试记录
  - `literature/`：放 PDF、标准摘录、笔记和 Zotero 导出的 `references.bib`
- `extracted/`：AI 自动提取生成的可审计账本（`data_ledger.md`、`lit_matrix.md`、`novelty_matrix.md`、`evidence_gaps.md`）
- `logs/writing_log.md`：**写作过程留痕日志**（每一轮提取、撰稿、审核、修改都会记录）
- `manuscript/`：英文 SCI LaTeX 文稿（`main.tex`、`sections/`、`figures/`）
- `reviews/`：每一轮审稿报告、逐条修回记录与跨模型交叉审稿提示词（`CROSS_MODEL_PROMPT.md`）
- `scripts/`：本篇论文的数据统计 / UQ 复算脚本

---

## 每次怎么执行（直接复制发给 Antigravity）

1. **放材料**：填 `inputs/idea.md`，把原始数据放进 `inputs/data/`，文献 PDF 与 `references.bib` 放进 `inputs/literature/`。
2. **提取 + 规划 + 撰稿（Stage 1–3）**：
   > “请按 `sci-paper-pipeline` 执行 Stage 1 到 Stage 3：先从 `inputs/` 提取生成 `extracted/` 里的三个账本（有缺口直接标出，不要编造），核对统计学/UQ 公式后按证据优先顺序写出 `manuscript/sections/` 英文初稿，并把过程记录到 `logs/writing_log.md`。”
3. **独立红队审核（Stage 4，写审分离）**：
   > “请**启动一个全新的独立审稿子代理**（不要继承当前写作上下文），按 `red-team-reviewer` + `cfd-uq-hemolysis` + `numeric-audit` 全面核验 `manuscript/`，重点找出**知识上的不合理**和**逻辑上的不合理**，列出**好的地方、不足的地方（Fatal/Major/Minor）和具体改进方案**，保存为 `reviews/review_round_1.md`。”
   *（也可以直接**新开一个对话**发送同样的审稿指令，隔离更彻底。）*
4. **按方案修改并复核（Stage 5）**：
   > “按 `reviews/review_round_1.md` 修改文稿：需要我回真实 CFD/实验补算的项停下来列清单给我，其余文稿内问题直接改并写入 `reviews/response_round_1.md`。”
   *（改完后再跑一次第 3 步，直到 `Fatal = 0` 且 `Major = 0`。）*
5. **去 AI 味 + 回归校验定稿（Stage 6）**：
   > “按 `academic-humanizer-gate` 对 `manuscript/` 去 AI 味并校准动词强度，完成后运行 `numeric_consistency.py` 并对比改动，确认数字、公式、图表和引用键零误改。”
6. **（强烈推荐）跨模型二次审稿**：把 `reviews/CROSS_MODEL_PROMPT.md` 连同 `manuscript/`、`extracted/data_ledger.md`、`extracted/novelty_matrix.md` 和关键图丢给另一个不同厂商的模型再挑一次刺，破除“同源盲区”。

---

## 已集成的第三方开源 Skill（共 42 个 = 6 个自建 + 36 个开源精选）

全部已直接放进本项目的 `.agents/skills/`（按需加载，不撑爆上下文），完整来源、commit 与开源协议见 [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md)：

* **K-Dense-AI/scientific-agent-skills**（MIT，11 个）：`scientific-writing`、`statistical-analysis`、`statistical-power`、`statsmodels`、`pymc`、`uncertainty-and-units`、`peer-review`、`citation-management`、`literature-review`、`matplotlib`、`fluidsim`
* **K-Dense-AI/scientific-agents**（MIT，8 个领域专家视角）：`fluid-dynamicist`、`fluid-mechanics-engineer`、`bayesian-statistician`、`biostatistician`、`biomedical-engineer`、`hematologist`、`metrology-scientist`、`numerical-analyst`
* **AIScientists-Dev/academic-humanizer**（MIT，1 个）：`academic-humanizer`
* **Imbad0202/academic-research-skills**（**CC-BY-NC 4.0，非商用学术**，3 个 + `shared/`）：`academic-paper`、`academic-paper-reviewer`、`deep-research`
* **Galaxy-Dawn/claude-scholar**（MIT，10 个）：`nature-writing`、`nature-polishing`、`nature-response`、`citation-verification`、`paper-self-review`、`review-response`、`writing-anti-ai`、`latex-conference-template-organizer`、`publication-chart-skill`、`results-analysis`
* **dvdsosa/scientific-writing-skills**（MIT，3 个，含 `prose_audit.py` 等脚本）：`sciwrite-manuscript`、`sciwrite-prose`、`sciwrite-publish`
