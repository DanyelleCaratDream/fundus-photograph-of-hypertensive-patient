# 移出清单（2026-10-16）

原因：combined_sq256 中 10 个文件是重复/镜像内容（详见 EXPERIMENTS.md DL-EX-019 数据卫生节）。
移回方法：把文件挪回 fundus/combined_sq256 与 ddpm/conditions_combined 即可。

| 移出图片 | 对应 mask | 关系 | 保留 |
|--|--|--|--|
| HRSRC_CASE_041.jpg | HRSRC_CASE_041.png | 族1(043,102,140,150,041 同底图) | 043 |
| HRSRC_CASE_102.jpg | HRSRC_CASE_102.png | 族1 | 043 |
| HRSRC_CASE_140.jpg | HRSRC_CASE_140.png | 族1 | 043 |
| HRSRC_CASE_150.jpg | HRSRC_CASE_150.png | 族1 | 043 |
| HRSRC_CASE_132.jpg | HRSRC_CASE_132.png | ≡023 | 023 |
| HRSRC_CASE_115.jpg | HRSRC_CASE_115.png | 镜像114 | 114 |
| HRSRC_CASE_026.jpg | HRSRC_CASE_026.png | 镜像009 | 009 |
| HRSRC_CASE_131.jpg | HRSRC_CASE_131.png | 镜像130 | 130 |
| HRSRC_CASE_81.jpg | HRSRC_CASE_81.png | ≡78 | 78 |
| HRSRC_CASE_101.jpg | HRSRC_CASE_101.png | ≡042 | 042 |

移出后：combined_sq256 = 229 张，conditions_combined = 229 张。
## 第二批（2026-10-16 晚，泄漏修复 + 全量去重）

复扫发现：① 老师官方 split 的 train/val/test severe 存在跨 split 同图（泄漏，见 EXPERIMENTS.md DL-EX-019）；
② combined 内老师图与网络图同图 16 对、老师 train 内部 6 族重复。

| 移出文件 | 类型 | 原因 |
|--|--|--|
| 1ffa95a7-8d87-11e8-9daf-6045cb817f5b..JPG | 泄漏 | ≈test/severe 1ffa95a6（连拍近重复） |
| 15457.jpg | 泄漏 | ≈val/severe 46472；族{15457,15458,46593,46594,45312} |
| 15458.jpg | 泄漏 | 同上族 |
| 46593.jpg | 泄漏 | 同上族 |
| 46594.jpg | 泄漏 | 同上族 |
| 45312.jpg | 泄漏 | 同上族 |
| 80054.png | 去重 | ≡80026 |
| htn_retinopathy.jpg | 去重 | ≡80027 |
| IIH-4.jpg | 去重 | ≡80030 |
| 80053.jpg | 去重 | ≡80025 |
| HRSRC_CASE_002.jpg | 去重 | ≡28_left(老师) |
| HRSRC_CASE_004.jpg | 去重 | ≡32_right(老师) |
| 1003_right.jpg | 去重 | ≈32_right(低质量重压缩) |
| HRSRC_ATLAS_153_A.jpg | 去重 | ≡101a77...(老师) |
| HRSRC_ATLAS_154_A.jpg | 去重 | ≡21e27...(老师) |
| HRSRC_CASE_038.jpg | 去重 | ≡861_left(老师) |
| HRSRC_ATLAS_151_A.jpg | 去重 | ≡0bf8a...(老师) |
| HRSRC_ATLAS_157_A.jpg | 去重 | ≡3eed6...(老师) |
| HRSRC_ATLAS_165_A.jpg | 去重 | ≡f40442...(老师) |
| HRSRC_ATLAS_156_A.jpg | 去重 | ≡3de36...(老师) |
| HRSRC_ATLAS_159_A.jpg | 去重 | ≡6a5ac...(老师) |
| HRSRC_DATASET_220.jpg | 去重 | ≡8e06c...(老师) |
| HRSRC_CASE_040.jpg | 去重 | ≡983_right(老师) |
| HRSRC_ATLAS_158_A.jpg | 去重 | ≡62e53...(老师) |
| HRSRC_CASE_194_A.jpg | 去重 | ≡80045(老师) |
| HRSRC_CASE_198_A.jpg | 去重 | ≡80040(老师) |

两批合计后：combined_sq256 = 193，conditions_combined = 193（全部唯一内容，且与 val/test 无同图）。

## 补录（2026-11-30，第二批缺失的 10 个文件）

> 背景：原表第二批只列 26 个文件，但 `_removed_dups_sq256/combined_sq256/` 实际有 46 张图。
> 2026-11-30 用目录清单与 256px 最近邻复核补齐 10 个文件；第二批合计 26+10=36，全表 46。
> 机器可读版：`removal_list_46.csv`。MSE 为 256×256 RGB 均值方差，仅用于证明近似关系。

| 移出文件 | 类型 | 对应 / 原因 | 证据 |
|--|--|--|--|
| 32_left.jpg | 泄漏 | ≈val/severe/1003_left.jpg | MSE 5.33e-4 |
| 80038.jpg | 泄漏 | ≡val/severe/80029.jpg | MD5 相同（audit CSV） |
| 80052.jpg | 泄漏 | ≡val/severe/80024.jpg | MD5 相同（audit CSV） |
| 80055.jpg | 泄漏 | ≡test/severe/80028.jpg | MD5 相同（audit CSV） |
| HRSRC_ATLAS_152_A.jpg | 泄漏 | ≈val/severe/1004c8163b0f...jpg | MSE 6e-6 |
| HRSRC_ATLAS_155_A.jpg | 泄漏 | ≈test/severe/239904f2225e...jpg | MSE 5e-6 |
| HRSRC_CASE_003.jpg | 泄漏 | ≈test/severe/28_right.jpg | MSE 4e-6 |
| HRSRC_CASE_005.jpg | 去重 | ≈train/severe/32_left.jpg | MSE 5e-6；另 ≈val/1003_left 5.3e-4 |
| HRSRC_CASE_012.jpg | 泄漏 | ≈val/severe/139_right.jpg | MSE 4e-6 |
| HRSRC_CASE_039.jpg | 泄漏 | ≈test/severe/861_right.jpg | MSE 5e-6 |

两批合计：第一批 10 + 第二批 36 = **46**；最终 combined_sq256 = 193。
