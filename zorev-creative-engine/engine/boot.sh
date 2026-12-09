#!/bin/bash
# ZOREV creative engine — bring up local tools on a fresh render box from caches kept in /home/user/ce/cache.
# /home/user survives box changes; /tmp does not, so every job starts with:  bash engine/boot.sh blender edit vq vk ...
#   prep   : (once) fill the caches: Blender tarball, wheelhouses, edit node_modules tarball
unset PYTHONPATH; export HOME=/home/user
CE=/home/user/ce; C=$CE/cache; WH=$CE/wheels; CPU=https://download.pytorch.org/whl/cpu
mkdir -p $C $WH
BL=blender-4.5.17-linux-x64.tar.xz
for want in "$@"; do case $want in
  prep)
    [ -f $C/$BL ] || curl -sSfL -o $C/$BL https://download.blender.org/release/Blender4.5/$BL
    for v in vq vk vc; do mkdir -p $WH/$v; done
    python3 -m pip download -q -d $WH/vq torch torchaudio --index-url $CPU
    python3 -m pip download -q -d $WH/vq qwen-tts soundfile --extra-index-url $CPU
    python3 -m pip download -q -d $WH/vk torch torchaudio --index-url $CPU
    python3 -m pip download -q -d $WH/vk kokoro soundfile faster-whisper librosa onnxruntime opencv-contrib-python-headless pillow --extra-index-url $CPU
    echo prep-done ;;
  blender)
    [ -x /tmp/blender/blender ] || { mkdir -p /tmp/blender && tar -xJf $C/$BL -C /tmp/blender --strip-components=1; } ;;
  edit)
    E=${CE_EDIT:-/tmp/edit}
    if [ ! -d $E/node_modules ]; then
      mkdir -p $E && cp -r $CE/edit/package.json $CE/edit/tsconfig.json $CE/edit/remotion.config.ts $E/
      if [ -f $C/edit_node_modules.tar ]; then tar -xf $C/edit_node_modules.tar -C $E
      else (cd $E && npm install --silent --no-audit --no-fund >/dev/null 2>&1 && tar -cf $C/edit_node_modules.tar node_modules); fi
    fi
    rm -rf $E/src.new && cp -r $CE/edit/src $E/src.new && rm -rf $E/src && mv $E/src.new $E/src
    mkdir -p $E/public && for d in $CE/edit/public/*; do ln -sfn $d $E/public/$(basename $d); done ;;
  vq|vk)
    [ -x /tmp/$want/bin/python ] || { python3 -m venv /tmp/$want && /tmp/$want/bin/pip install -q --no-index --find-links $WH/$want \
      $( [ $want = vq ] && echo "torch torchaudio qwen-tts soundfile" || echo "torch torchaudio kokoro soundfile faster-whisper librosa onnxruntime opencv-contrib-python-headless pillow" ) \
      || /tmp/$want/bin/pip install -q --find-links $WH/$want --extra-index-url $CPU \
      $( [ $want = vq ] && echo "torch torchaudio qwen-tts soundfile" || echo "torch torchaudio kokoro soundfile faster-whisper librosa onnxruntime opencv-contrib-python-headless pillow" ); } ;;
  vc)
    [ -x /tmp/vc/bin/python ] || bash $CE/voice/setup_voice.sh vc ;;
esac; done
