# Importer 快速路径（默认） / Fast path (default)

本文件是 **context-importer 的默认入口**。

**不要**在门禁判定与加载 JSON 之前通读三份长 references。  
完整 `import-rules.md` / `trust-boundaries.md` / `understanding-report.md` 仅在：强制导入、报告无法绑定、缺文件、或用户质疑信任边界时按需打开。

硬性规则仍以 `SKILL.md` 为准（包只读、不升级信任、不填 Unknown、不写包、不重做 Validator）。

---

## 1. 最短流程

1. **门禁（先做）**  
   - 有会话报告且 `package_id` 匹配、无 L1–L3 FAIL、`final_status ≠ invalid` → **normal**  
   - 无会话报告 → 允许导入，显著标记 `structurally_unvalidated_in_this_session`  
   - invalid / FAIL → **默认阻止**完整接管（除非用户明确 force → 全节 `UNTRUSTED_STRUCTURE`）

2. **只读加载（按需打开文件，勿扫仓）**  
   `manifest.yaml` → `source/source-index.json` → `knowledge/*` → `evidence/*` → `uncertainty/*` → `handoff/*`  
   仅当 `readable === true` 时打开 `source/original/` 正文。

3. **在会话中输出 12 节报告**（模板见 `understanding-report.md` §3；可边填边写）  
   不得写入 Package。

4. **每节进度**：gate → identity → facts → … → limitations。

---

## 2. 反卡顿

1. 有 Validator JSON 就用它，**不要**重跑/重实现 L1–L3。
2. 不要打开用户 `user_path` 原文（除非本会话明确授权，且仍不可信）。
3. 不要为“补全”去读整仓代码或上网。
4. Unknown → **OPEN — DO NOT FILL**；Conflict → 不选胜方。

---

## 3. 12 节清单（不得漏）

1. Package identity（含门禁 + 已绑定报告摘要）  
2. Background and goals（叙事）  
3. Known facts by status  
4. Claims and evidence  
5. Decisions  
6. Constraints  
7. Glossary  
8. Unknowns（OPEN）  
9. Conflicts  
10. Open questions  
11. Suggested next actions（pending 保持 pending）  
12. Receiver limitations（L4 NOT_CHECKED、只读、脱敏尽力而为等）

---

## 4. 完成时对用户说什么

- 门禁结果 + 是否绑定报告  
- 关键 OPEN unknowns / unresolved conflicts 数量  
- 包未被修改  
- 下一步应由用户目标驱动；勿假装语义已验证
