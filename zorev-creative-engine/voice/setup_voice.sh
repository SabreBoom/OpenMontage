#!/bin/bash
# ZOREV creative engine — CPU voice environments on the render box (re-run after the box is replaced; /tmp is not kept).
#   /tmp/vq : Qwen3-TTS (Apache-2.0)            /tmp/vc : Chatterbox Turbo/Nano (MIT, Perth watermark kept)
#   /tmp/vk : Kokoro (Apache-2.0) + scoring tools (faster-whisper for transcripts, SpeechMOS UTMOS for a naturalness estimate)
unset PYTHONPATH; export HOME=/home/user
CPU=https://download.pytorch.org/whl/cpu
want="${1:-vq vc vk}"
for v in $want; do
  [ -x /tmp/$v/bin/python ] && { echo "$v ready"; continue; }
  case $v in
    vq) python3 -m venv /tmp/vq && /tmp/vq/bin/pip install -q --upgrade pip &&
        /tmp/vq/bin/pip install -q torch torchaudio --index-url $CPU &&
        /tmp/vq/bin/pip install -q qwen-tts soundfile && echo "vq installed" ;;
    vc) # Chatterbox pins its own torch; install the CPU build of that version first
        if ! command -v uv >/dev/null; then python3 -m pip install -q --user uv 2>/dev/null || curl -LsSf https://astral.sh/uv/install.sh | sh; fi
        UV=$(command -v uv || echo $HOME/.local/bin/uv)
        $UV venv -q -p 3.11 /tmp/vc && VIRTUAL_ENV=/tmp/vc $UV pip install -q torch==2.6.0 torchaudio==2.6.0 --index-url $CPU &&
        VIRTUAL_ENV=/tmp/vc $UV pip install -q chatterbox-tts --index-strategy unsafe-best-match --extra-index-url $CPU && echo "vc installed" ;;
    vk) python3 -m venv /tmp/vk && /tmp/vk/bin/pip install -q --upgrade pip &&
        /tmp/vk/bin/pip install -q torch torchaudio --index-url $CPU &&
        /tmp/vk/bin/pip install -q kokoro soundfile faster-whisper librosa && echo "vk installed" ;;
  esac
done
