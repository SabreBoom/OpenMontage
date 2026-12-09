#!/usr/bin/env python3
"""ZOREV creative engine — small CPU voice models for auditions: Kokoro-82M and KittenTTS (both Apache-2.0).
Neither takes style prompts, so 'styles' here are speaking-rate variants.
usage: python3 tts_light.py kokoro|kitten OUT_DIR"""
import os, sys
import numpy as np, soundfile as sf

LINES = {'a1': "Wait... that's actually a lamp?", 'a3': 'Yeah.', 'a2': "Okay, that's pretty cool."}
eng, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
STYLES = {'natural': 1.0, 'casual': 0.94, 'playful': 1.08}

if eng == 'kokoro':
    from kokoro import KPipeline
    pipe = KPipeline(lang_code='a')
    for voice in ['af_heart', 'af_bella', 'am_michael', 'am_puck']:
        for style, speed in STYLES.items():
            for k, text in LINES.items():
                path = f'{out}/kk__{voice}__{style}__{k}.wav'
                if os.path.exists(path):
                    continue
                audio = np.concatenate([np.asarray(a, np.float32) for _, _, a in pipe(text, voice=voice, speed=speed)])
                sf.write(path, audio, 24000); print(os.path.basename(path), round(len(audio) / 24000, 2), flush=True)
elif eng == 'kitten':
    try:   # KittenTTS phonemizes with espeak-ng; use the library bundled by espeakng-loader (no system install needed)
        import espeakng_loader
        from phonemizer.backend.espeak.wrapper import EspeakWrapper
        EspeakWrapper.set_library(espeakng_loader.get_library_path())
        os.environ['ESPEAK_DATA_PATH'] = espeakng_loader.get_data_path()
    except Exception as e:
        print('espeak-ng loader not available:', e)
    from kittentts import KittenTTS
    m = KittenTTS(os.environ.get('KITTEN_MODEL', 'KittenML/kitten-tts-nano-0.2'))
    for voice in ['expr-voice-2-f', 'expr-voice-3-m', 'expr-voice-4-f', 'expr-voice-5-m']:
        for style, speed in STYLES.items():
            for k, text in LINES.items():
                path = f'{out}/kt__{voice}__{style}__{k}.wav'
                if os.path.exists(path):
                    continue
                try:
                    audio = m.generate(text, voice=voice, speed=speed)
                except TypeError:
                    audio = m.generate(text, voice=voice)
                audio = np.asarray(audio, np.float32).reshape(-1)
                sf.write(path, audio, 24000); print(os.path.basename(path), round(len(audio) / 24000, 2), flush=True)
