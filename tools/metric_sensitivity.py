#!/usr/bin/env python3
"""Reproduce the report's 16-ROI fine-detail indicator and test its sensitivity to a
generic high-frequency boost. No console, no image modification; read-only on the captures."""
import json, cv2, numpy as np, argparse
from pathlib import Path
ap = argparse.ArgumentParser(description='Reproduce the 16-ROI indicator and its sensitivity.')
ap.add_argument('--data', default=str(Path(__file__).resolve().parent.parent / 'capture-data'),
                help='folder with urban-metrics.json and the seven JPEG captures')
a0 = ap.parse_args()
ROOT = Path(a0.data).resolve()
if not (ROOT/'urban-metrics.json').exists():
    raise SystemExit(f'urban-metrics.json not found in {ROOT}. See README (capture-data layout).')
u = json.load(open(ROOT/'urban-metrics.json'))
files = [ROOT/f for f in u['files']]
A,B,C,D = [cv2.imread(str(f),0).astype(np.float32) for f in files]
regions = u['regions']

def fine(g):
    hi = g - cv2.GaussianBlur(g,(0,0),0.7)
    mid = g - cv2.GaussianBlur(g,(0,0),2.0)
    return float(hi.std()/(mid.std()+1e-6))
def lap(g):
    return float(cv2.Laplacian(g,cv2.CV_32F).std())
def crop(g,r):
    h,w=g.shape
    x1,y1,x2,y2=[round(v*(w if k%2==0 else h)) for k,v in enumerate(r)]
    return g[y1:y2,x1:x2]
def med(g1,g2,fn):
    return (float(np.median([fn(crop(g1,r))/fn(crop(g2,r)) for r in regions.values()]))-1)*100
print('reproduction (should match the report):')
print('  SOLIZ 4K / TAA 4K      fine %+.2f%%  lap %+.2f%%' % (med(A,B,fine), med(A,B,lap)))
print('  SOLIZ 1440p / TAA 1440p fine %+.2f%%  lap %+.2f%%' % (med(C,D,fine), med(C,D,lap)))
print('generic unsharp on TAA 4K (sensitivity only; RCAS was OFF in the session):')
for amt in (0.3,0.5,0.7,1.0):
    S=np.clip(B+amt*(B-cv2.GaussianBlur(B,(0,0),1.0)),0,255)
    print('  amount %.1f            fine %+.2f%%  lap %+.2f%%' % (amt, med(S,B,fine), med(S,B,lap)))
