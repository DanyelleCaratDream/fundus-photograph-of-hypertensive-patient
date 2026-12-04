# 任务 4：涉及 test 的重复组明细（冻结版，2026-11-17）

> 数据源：`cross_split_audit_2026-11-06.csv`（32 对候选，5 exact + 27 near，MSE≤1e-3）。
> 本文件只提取**涉及 test** 的 9 行 / 5 个 test 文件；冻结后不得因看到新 QWK 再改规则。
> 机读版：`test_involving_groups_frozen.csv`。

## 1. 五个 test 文件及其重复对象

| # | test 文件 | test 类 | 重复对象 | 对方类 | 类型 | mse_same |
|---|---|---|---|---|---|---|
| 1 | test/mild/15155.jpg | mild | train/moderate/46222.jpg | moderate | near | 9.74e-4 |
| 1 | test/mild/15155.jpg | mild | train/moderate/46420.jpg | moderate | near | 9.73e-4 |
| 1 | test/mild/15155.jpg | mild | **val**/moderate/46680.jpg | moderate | near | 9.89e-4 |
| 2 | test/mild/45475.jpg | mild | train/mild/45316.jpg | mild | near | 7.19e-4 |
| 3 | test/moderate/15696.jpg | moderate | train/mild/32129.jpg | mild | near | 5.44e-4 |
| 3 | test/moderate/15696.jpg | moderate | train/moderate/15695.jpg | moderate | near | 3.11e-3 |
| 4 | test/moderate/16858.jpg | moderate | **val**/moderate/16414.jpg | moderate | near | 6.07e-3 |
| 5 | test/severe/80028.jpg | severe | train/severe/80055.jpg | severe | **exact** | 0.0 |
| 5 | test/severe/80028.jpg | severe | train/severe/80055_aug_1.jpg | severe | near（翻转） | 1.14e-2 |

## 2. 三个必须在规则里处理的结构问题

1. **第 4 组没有训练侧重复**：`test/moderate/16858` 的唯一重复对象在 **val**。
   "只删训练侧 + test 侧"对这条不成立；**已定一并移除 val 中的 16414**（影响 checkpoint 选择）。
2. **第 1 组同时有训练侧与 val 侧对象**：除两张 train 外，`val/moderate/46680` 也近似，
   **已定一并移除**。
3. **跨类近重复**：第 1、3 组的对方类与 test 类不同（moderate↔mild）。
   删除后训练集类别构成会变（不只是数量减少），必须在结果里报告逐类数量。

## 3. 去重后样本量（按当前 552/135/71）

| split | 原 | 移除 | 去重后 | 说明 |
|---|---|---|---|---|
| train | 552 | **7** | **545** | normal 120 / mild 138 / moderate 137 / severe 150 |
| val | 135 | **2** | **133** | moderate 40→38；**已定移除**（2026-11-17） |
| test | 71 | **5** | **66** | normal 18 / mild 18 / moderate 18 / **severe 12** |

- train 移除：46222、46420（moderate）、45316、32129（mild）、15695（moderate）、80055、80055_aug_1（severe）。
- val 移除：46680、16414（均 moderate）。
- test 移除：15155、45475、15696、16858、80028。
- **severe test 由 13 → 12**：1 张 ≈ 8.3 个百分点召回波动，报告必须注明。
- train 545 张时，A0 每轮 `ceil(545/16)=35` 步 → 30 轮仍为 **1050 步**，与 T3 的步数一致。

## 4. 不得声称的结论

- 不是"患者级去泄漏验证"：只处理**已识别**的重复组，未识别近重复仍在。
- 不能把 66 张 test 的 QWK 与 71 张 test 的 QWK 之差直接叫"泄漏造成的提升"：
  测试集组成和样本量同时变了。只能并列报告两套数字并注明差异来源。
- QWK 0.747 等旧数字仍只作"含未知乐观偏差"的参考。
