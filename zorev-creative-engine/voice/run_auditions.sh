#!/bin/bash
# ZOREV creative engine — the voice audition set: same three-line test conversation across models, voices and styles.
#   A: "Wait... that's actually a lamp?"   B: "Yeah."   A: "Okay, that's pretty cool."
# Output: build/voice/audition/*.wav (+ conversations/), scores in build/voice/audition_scores.json.
# Re-runnable: finished takes are skipped. usage: bash voice/run_auditions.sh [qwen] [light] [chatterbox] [score]
cd /home/user/ce; unset PYTHONPATH; export HOME=/home/user HF_HOME=/home/user/ce/hf
A=build/voice/audition; mkdir -p $A
want="${*:-qwen light chatterbox score}"
for step in $want; do case $step in
  qwen)  bash engine/boot.sh vq && /tmp/vq/bin/python voice/tts_qwen.py voice/jobs/run2_qwen_design_audition.json $A ;;
  light) bash engine/boot.sh vk
         /tmp/vk/bin/pip -q --disable-pip-version-check uninstall -y kittentts >/dev/null 2>&1   # only the official GitHub release, never a PyPI look-alike
         /tmp/vk/bin/pip -q --disable-pip-version-check install https://github.com/KittenML/KittenTTS/releases/download/0.8.1/kittentts-0.8.1-py3-none-any.whl 2>&1 | tail -1
         /tmp/vk/bin/python voice/tts_light.py kokoro $A 2>&1 | grep -v Warn | tail -3
         /tmp/vk/bin/python voice/tts_light.py kitten $A 2>&1 | grep -v Warn | tail -3 ;;
  chatterbox) for v in jess dev mira kai narr; do [ -f $A/ref__$v.wav ] || cp build/voice/takes/ref__$v.wav $A/ref__$v.wav; done
         bash engine/boot.sh vc && /tmp/vc/bin/python voice/tts_chatterbox.py voice/jobs/audition_chatterbox.json $A 2>&1 | grep -v Warn | tail -5 ;;
  score) bash engine/boot.sh vk && SCORE_THREADS=2 /tmp/vk/bin/python voice/score.py $A voice/jobs/audition_texts.json build/voice/audition_scores.json 2>&1 | grep -vi warn | tail -3
         python3 voice/stitch.py $A ;;
esac; done
echo auditions-done $(date +%T)
