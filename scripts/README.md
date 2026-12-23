# `scripts/`

用于存放**本篇论文专属**的数据复算脚本（例如 GCI 计算、ASTM F1841 NIH/MIH 复算、GUM 不确定度预算、蒙特卡洛/PCE/Sobol 或统计检验脚本）。

## 内置无损升级脚本：`upgrade_template.py`
如果你已经在旧版本（如 `v1.2.0`）上搭建了论文项目，可用它一键无损升级到最新版（自动备份旧引擎到 `reviews/upgrade_backup_*`，**绝不覆盖** `inputs/`、`extracted/`、`manuscript/`、`logs/`、你的自定义脚本、历史 `review_round_*`/`response_round_*` 以及本地改过的 `GEMINI.md`/`CROSS_MODEL_PROMPT.md`）：

```powershell
# 在线直接从 GitHub 拉取最新版升级旧论文目录
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github

# 或离线用下载好的 zip 升级（可先加 --dry-run 预览）
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-zip "C:\path\to\sci-paper-workflow-template.zip"
```

通用审查与辅助脚本已内置在：
- `.agents/skills/numeric-audit/scripts/numeric_consistency.py`（支持 `--strict-outline` 校验 `extracted/outline_plan.json`）与 `submission_qa.py`
- `.agents/skills/reference-checking/scripts/verify_bib_api.py`（限流 Pass 2 API 校验、`--offline` 体检与候选发现）
- `.agents/skills/red-team-reviewer/scripts/gate_regression_check.py`（跨轮次 `P1`–`P10` 零退步门禁 `KEEP` / `HALT_AND_REVERT`）
- `benchmark/run_benchmark.py`（5 组隔离回归基准测试）
