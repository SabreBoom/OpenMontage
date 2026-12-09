"""Cut a real product photo out of its studio background (rembg isnet-general-use, MIT/Apache).
usage: cutout.py out.png=src.jpg [...]   (run with PYTHONPATH unset; model in ~/.u2net)"""
import sys
from rembg import remove, new_session
from PIL import Image
sess = new_session('isnet-general-use')
for out, src in (a.split('=') for a in sys.argv[1:]):
    im = Image.open(src).convert('RGB')
    res = remove(im, session=sess, post_process_mask=True)
    res = res.crop(res.getbbox())
    res.save(out); print(out, res.size, flush=True)
