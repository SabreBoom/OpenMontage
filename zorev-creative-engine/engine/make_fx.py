"""Film-grain tiles for the Remotion edit (edit/public/fx/grain0-3.png).
Mid-grey noise, used with mix-blend-mode: overlay, so 128 = no change."""
import os, sys
import numpy as np
from PIL import Image, ImageFilter

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), '..', 'edit', 'public', 'fx')
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(7)
for i in range(4):
    n = rng.normal(0, 1, (960, 540)).astype(np.float32)
    img = Image.fromarray(np.clip(128 + n * 38, 0, 255).astype(np.uint8), 'L')
    img = img.filter(ImageFilter.GaussianBlur(0.6))
    img.save(os.path.join(out, f'grain{i}.png'), optimize=True)
print('grain tiles ->', out)
