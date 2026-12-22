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

通用审查脚本已内置在 `.agents/skills/numeric-audit/scripts/numeric_consistency.py` 和 `submission_qa.py`。
