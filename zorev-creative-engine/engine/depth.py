#!/usr/bin/env python3
"""ZOREV creative engine: depth maps with Depth-Anything-V2-Small (Apache-2.0) through onnxruntime on CPU.
usage: python3 depth.py model.onnx image.png [image2.png ...]   -> writes <image>_depth.png (16-bit, 0 = far, 1 = near)
"""
import sys
import numpy as np
import cv2
import onnxruntime as ort

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)


def predict(sess, img_bgr, long_side=770):
    h, w = img_bgr.shape[:2]
    s = long_side / max(h, w)
    th, tw = max(14, int(round(h * s / 14)) * 14), max(14, int(round(w * s / 14)) * 14)
    x = cv2.cvtColor(cv2.resize(img_bgr, (tw, th), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    x = ((x - MEAN) / STD).transpose(2, 0, 1)[None]
    name = sess.get_inputs()[0].name
    try:
        out = sess.run(None, {name: x})[0]
    except Exception:  # fixed-size export: fall back to 518x518
        x = cv2.cvtColor(cv2.resize(img_bgr, (518, 518), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB).astype(np.float32) / 255
        out = sess.run(None, {name: ((x - MEAN) / STD).transpose(2, 0, 1)[None]})[0]
    d = np.squeeze(out).astype(np.float32)
    d = cv2.resize(d, (w, h), interpolation=cv2.INTER_CUBIC)
    lo, hi = np.percentile(d, 1), np.percentile(d, 99.5)
    d = np.clip((d - lo) / max(1e-6, hi - lo), 0, 1)       # relative inverse depth: 1 = near
    # edge-aware cleanup: guide the depth with the image so depth edges sit on object edges
    g = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255
    try:
        d = cv2.ximgproc.guidedFilter(g, d, 8, 1e-3)
    except Exception:
        d = cv2.bilateralFilter(d, 9, 0.1, 5)
    return np.clip(d, 0, 1)


if __name__ == '__main__':
    so = ort.SessionOptions(); so.intra_op_num_threads = 4
    sess = ort.InferenceSession(sys.argv[1], so, providers=['CPUExecutionProvider'])
    for p in sys.argv[2:]:
        img = cv2.imread(p, cv2.IMREAD_COLOR)
        d = predict(sess, img)
        out = p.rsplit('.', 1)[0] + '_depth.png'
        cv2.imwrite(out, (d * 65535).astype(np.uint16))
        print(out, d.shape, flush=True)
