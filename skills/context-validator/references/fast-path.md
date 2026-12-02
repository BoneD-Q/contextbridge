# Validator 快速路径（默认） / Fast path (default)

本文件是 **context-validator 的默认入口**。

**不要**在跑脚本之前通读 `validation-rules.md` / `report-format.md` / `semantic-review-boundary.md`。
那些文件只在需要解释 FAIL、手写回退检查、或用户追问 L4 边界时按需打开。

硬性规则仍以 `SKILL.md` 为准（只读包、不伪造结果、不写 `validation/`、L4 永不自动语义 PASS）。

---

## 1. 默认动作（一条命令）

在能解析到脚本的路径执行（ContextBridge 仓库根，或绝对路径）：

```bash
python skills/context-validator/scripts/validate_package.py <package-root>
```

把 **stdout JSON** 存到**包外**文件（例如 `../report-<label>.json`）。  
exit `1` 仅当 `final_status == invalid`；其它含 `semantically_unreviewed` 均为 exit `0`。

向用户回报：

1. `final_status` + `layers`（L1–L4）
2. 所有 `FAIL` 的 check id + 短 message
3. `wrote_to_package` 必须为 false / 未改包
4. 明确：**L4 / H\* 为 NOT_CHECKED ≠ PASS**；I14/I20 PASS ≠ 语义充分

---

## 2. 反卡顿

1. **先跑脚本，再读长文。**
2. 不要为了“理解协议”去打开全部 Schema。
3. 不要扫描包外仓库；只读 `<package-root>`。
4. 解释失败时：只打开与 FAIL id 相关的 `validation-rules.md` 小节。

---

## 3. 结果怎么说（诚实话术）

| `final_status` | 对用户怎么说 |
| --- | --- |
| `invalid` | 结构失败；先修包再导入 |
| `not_fully_validated` | 结构未跑完/有未查项；勿当通过 |
| `structurally_valid_with_warnings` | 有 WARNING；可读但需披露 |
| `semantically_unreviewed` | L1–L3 结构侧 OK，**语义未审**（常态） |
| `structurally_valid` | 仅当 L4 已人工审查；自动化辅助达不到 |

**禁止**说“验证通过”而不带上 `final_status` 与 L4 状态。

---

## 4. 交给 Importer

- 附上会话 JSON 路径 + 包根
- 提醒：Importer 只读；报告绑定 `package_id`
