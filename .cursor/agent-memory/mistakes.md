# Agent mistakes (contextbridge)

## Exporter 整仓卡死
- 现象：用户在其它大仓跑 context-exporter → “Taking longer than expected…”，长时间无包。
- 错误：Agent 先通读全部 references/Schema，再递归扫仓库，迟迟不写文件。
- 正确：默认 fast-path；`scaffold_package.py` → `ingest_sources.py`（≤3 文件）→ 再填 knowledge；禁止未授权整仓扫描。

## Validator / Importer 预习卡死
- 现象：只想校验或导入，Agent 先读三份长 references 很久才动手。
- 错误：把「校验前请阅读」当成必须通读。
- 正确：各 Skill 的 `references/fast-path.md` — Validator 先跑脚本；Importer 先门禁再加载 JSON。

## install --dest 被真实目录挡住
- 现象：对方项目 `.cursor/skills/context-*` 是拷贝出来的真目录，链接安装失败。
- 错误：强行删目录或放弃安装。
- 正确：`python scripts/install_skills.py --dest <other> --force`（改名为 `.bak-<utc>` 再链，不删）。

## 证据锚在空行仍 I14 PASS
- 现象：`line_range` 指向空行、`excerpt` 为空，结构仍 PASS。
- 错误：当作语义已验证。
- 正确：excerpt 必须命中非空真实行；L4/人工审查质疑弱证据；快速路径备忘已写明。
