#!/usr/bin/env bash
set -e

# Use the Linux venv created inside WSL, not the Windows project .venv.
source ~/atheris-venv/bin/activate
cd "$(dirname "$0")"

python fuzz_target.py -max_total_time=60 2>&1 | tee atheris_output.txt
