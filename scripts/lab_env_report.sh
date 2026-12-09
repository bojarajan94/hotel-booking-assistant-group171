#!/usr/bin/env bash
# Prints the environment details the assignment asks you to document (reproducibility).
# Run in the BITS Prayogshala terminal:  bash scripts/lab_env_report.sh | tee logs/lab_env.txt
mkdir -p logs
echo "=== Date";            date
echo "=== OS";              uname -a
echo "=== Python";          python --version
echo "=== GPU";             (nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv 2>/dev/null || echo "no GPU visible")
echo "=== Git commit";      git rev-parse --short HEAD 2>/dev/null; git describe --tags 2>/dev/null
echo "=== Key packages";    pip freeze 2>/dev/null | grep -iE "^(streamlit|pytest|vllm|torch|transformers)=="
