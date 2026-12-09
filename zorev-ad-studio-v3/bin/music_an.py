import subprocess, numpy as np, sys, glob, os
SR=22050
def load(p):
    raw=subprocess.run(['ffmpeg','-v','error','-i',p,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True).stdout
    return np.frombuffer(raw,np.float32)
for p in sys.argv[1:]:
    x=load(p); dur=len(x)/SR
    hop=512; n=2048
    frames=np.lib.stride_tricks.sliding_window_view(x,n)[::hop]
    win=np.hanning(n); S=np.abs(np.fft.rfft(frames*win,axis=1))
    freqs=np.fft.rfftfreq(n,1/SR)
    cent=(S*freqs).sum(1)/(S.sum(1)+1e-9)
    flux=np.maximum(0,np.diff(np.log1p(S),axis=0)).sum(1)
    flux=(flux-flux.mean())/(flux.std()+1e-9)
    ac=np.correlate(flux[:4000],flux[:4000],'full')[3999:]
    fps=SR/hop
    lags=np.arange(len(ac))/fps
    sel=(lags>60/180)&(lags<60/70)
    bpm=60/lags[sel][np.argmax(ac[sel])]
    rms=np.sqrt(np.mean(frames**2,axis=1))
    # 1-second RMS (dB)
    sec=int(fps)
    r1=[20*np.log10(rms[i:i+sec].mean()+1e-9) for i in range(0,len(rms),sec)]
    r1=np.array(r1)
    jumps=np.argsort(-(r1[1:]-r1[:-1]))[:3]+1
    print(f"{os.path.basename(p):10} {dur:5.0f}s bpm~{bpm:5.1f} cent={np.median(cent):5.0f}Hz loud={np.median(r1):5.1f}dB intro(0-4s)={r1[:4].mean():5.1f} jumps@{sorted(jumps.tolist())} ")
    print('    dB/s:', ' '.join(f"{v:.0f}" for v in r1[:40]))
