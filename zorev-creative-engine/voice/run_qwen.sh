#!/bin/bash
# usage: bash voice/run_qwen.sh JOB.json OUT_DIR   (installs the CPU venv from cached wheels if this is a fresh box)
cd /home/user/ce && bash engine/boot.sh vq && unset PYTHONPATH && export HOME=/home/user HF_HOME=/home/user/ce/hf &&
/tmp/vq/bin/python voice/tts_qwen.py "$1" "$2"
