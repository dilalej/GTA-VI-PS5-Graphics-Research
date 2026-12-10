#!/usr/bin/env python3
"""Radial spectrum of the same asphalt ROI in the four 3840x2160 captures.
Read-only check: a 1440p game image shown on a 4K canvas must lose energy above
~2/3 of the 4K Nyquist (the 1.5x system scale). Not a quality score."""
import cv2, numpy as np, argparse
from pathlib import Path
from numpy.fft import fft2, fftshift
ap=argparse.ArgumentParser(description='Radial spectrum check on the four urban captures.')
ap.add_argument('--data', default=str(Path(__file__).resolve().parent.parent / 'capture-data'),
                help='folder with the seven JPEG captures')
a0=ap.parse_args()
ROOT=Path(a0.data).resolve()
if not list(ROOT.glob('Grand Theft Auto VI_*.jpg')):
    raise SystemExit(f'no captures in {ROOT}. See README (capture-data layout).')
files=sorted(ROOT.glob('Grand Theft Auto VI_2026121011*.jpg'))
labels=['A SOLIZ 4K','B TAA 4K','C SOLIZ 1440p','D TAA 1440p']
for f,l in zip(files[-4:],labels):
    g=cv2.imread(str(f),0).astype(np.float32); h,w=g.shape
    x1,y1,x2,y2=[round(v*(w if k%2==0 else h)) for k,v in enumerate((0.55,0.78,0.76,0.93))]
    c=g[y1:y2,x1:x2]; ch,cw=c.shape; s=min(256,ch,cw)
    c=c[(ch-s)//2:(ch-s)//2+s,(cw-s)//2:(cw-s)//2+s]; c-=c.mean()
    win=np.outer(np.hanning(s),np.hanning(s))
    F=np.abs(fftshift(fft2(c*win)))**2
    yy,xx=np.mgrid[-s//2:s//2,-s//2:s//2]; r=np.sqrt(xx*xx+yy*yy)/(s/2)
    prof=np.array([F[(r>=i/100)&(r<(i+1)/100)].mean() if ((r>=i/100)&(r<(i+1)/100)).any() else 0 for i in range(100)])
    prof/=prof[:20].mean()
    vals={q:prof[min(99,int(q*100))] for q in (0.30,0.333,0.40,0.50,0.60)}
    print(l, ' '.join(f'{q:.3f}:{v:.4f}' for q,v in vals.items()))
