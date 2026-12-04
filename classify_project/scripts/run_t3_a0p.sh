#!/usr/bin/env bash
# DL-EX-035：T3 的 A0' 非合成填充对照（2 臂 × 3 seed = 6 次训练）
#   用法：bash classify_project/scripts/run_t3_a0p.sh          # 全部 6 次
#         bash classify_project/scripts/run_t3_a0p.sh A0p8     # 只跑某臂
#   设计：552 真实 + 32 张重复真实图 = 584；每轮固定抽 552，其余同 DL-EX-032。
set -u
cd "$(dirname "$0")/../.."

# 必须在启动 Python（CUDA 初始化）之前生效，供确定性模式的 cuBLAS 使用
export CUBLAS_WORKSPACE_CONFIG=:4096:8

DATA=fundus/HRSG_4_758_sq256
OUT=classify_project/results/t3_a0p_20261204
CW="1.15,0.985714,0.985714,0.907895"     # 冻结：与 DL-EX-032 完全一致
SEEDS="42 52 62"
DETERMINISTIC="--deterministic"
MAX_GPU_TEMP="${MAX_GPU_TEMP:-75}"
mkdir -p "$OUT"

run() {
  local tag="$1"; shift
  echo "########## ${tag} ##########"
  python -X utf8 classify_project/scripts/train_classifier.py \
    --data "$DATA" --size 256 --seeds $SEEDS --epochs 30 \
    --batch-size 16 --lr 1e-4 --num-workers 0 --quiet \
    --class-weights "$CW" --arm-label "$tag" $DETERMINISTIC \
    --max-gpu-temp "$MAX_GPU_TEMP" \
    --dump-predictions "$OUT/predictions" \
    --out "$OUT/${tag}_20261204.json" "$@"
}

want="${1:-ALL}"
case "$want" in
  ALL|A0p8) run A0p8 --extra-train-severe-dir fundus/t3_a0p_dup8x4 --fixed-draws 552 ;;
esac
case "$want" in
  ALL|A0p32) run A0p32 --extra-train-severe-dir fundus/t3_a0p_dup32 --fixed-draws 552 ;;
esac

echo "########## 完成 ##########"
