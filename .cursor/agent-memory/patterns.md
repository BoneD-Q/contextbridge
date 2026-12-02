# Agent patterns (contextbridge)

## 三 Skill 快速路径流水线
1. Exporter：`scaffold_package.py` → `ingest_sources.py --source …` → 填 knowledge/evidence（caps）
2. Validator：直接 `validate_package.py`，会话 JSON 存包外；先读 `references/fast-path.md`
3. Importer：绑定报告 → 12 节会话报告；先读 `references/fast-path.md`

## 跨项目发现 Skill
`python scripts/install_skills.py --dest <other-project-root> [--force]`  
canonical 仍在 ContextBridge `skills/`。
