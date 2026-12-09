import sys, os
from rembg import remove, new_session
from PIL import Image
sess = new_session('isnet-general-use')
pairs = [a.split('=') for a in sys.argv[1:]]
for out, src in pairs:
    im = Image.open(src).convert('RGB')
    res = remove(im, session=sess, post_process_mask=True)
    bb = res.getbbox(); res = res.crop(bb)
    res.save(out); print(out, res.size, flush=True)
