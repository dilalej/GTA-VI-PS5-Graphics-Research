import cv2,numpy as np,glob,os,json,subprocess,argparse
from pathlib import Path
from PIL import Image,ImageDraw
cv2.setNumThreads(3)
ap=argparse.ArgumentParser(description='Regenerate motion metrics from the six clips.')
ap.add_argument('--videos', default=str(Path(__file__).resolve().parent.parent/'capture-data'/'videos'),
                help='folder containing the six .webm clips')
ap.add_argument('--out', default=None)
args=ap.parse_args()
vp=Path(args.videos).resolve()
if not vp.is_dir() or not list(vp.glob('*.webm')):
    raise SystemExit(f'no .webm clips in {vp}. Download them from the release, or pass --videos.')
os.chdir(vp.parent)
files=sorted(glob.glob('videos/*.webm'))
out={}
# full resolution luma, sampled 15Hz; track static background at half resolution
def hp(g,s=.9):
 return g-cv2.GaussianBlur(g,(0,0),s)
def metrics(g):
 h=hp(g,.7);m=hp(g,2)
 return float(h.std()/(m.std()+1e-6)),float(h.std()),float(m.std())
def q(a):
 return [round(float(x),4) for x in np.percentile(a,[10,50,90])] if len(a) else []
for f in files:
 name=os.path.basename(f);print('START',name,flush=True)
 cap=cv2.VideoCapture(f);fps=cap.get(cv2.CAP_PROP_FPS);prev=None;ps=None;records=[];samples=[];i=0;decoded=0
 # select only stable side background, remove character and HUD and outer borders
 mask=np.zeros((544,960),np.uint8);mask[72:500,30:300]=255;mask[72:500,570:930]=255
 mask[:100,:150]=0
 fullmask=cv2.resize(mask,(1920,1088),interpolation=cv2.INTER_NEAREST)>0
 while True:
  ok=cap.grab()
  if not ok:break
  i+=1
  if (i-1)%4:continue
  ok,im=cap.retrieve()
  if not ok:continue
  decoded+=1
  g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32)
  s=cv2.resize(g,(960,544),interpolation=cv2.INTER_AREA).astype(np.uint8)
  t=(i-1)/fps
  if i%60==1:
   samples.append((t,s.copy()))
  if prev is not None:
   p=cv2.goodFeaturesToTrack(ps,maxCorners=400,qualityLevel=.015,minDistance=8,mask=mask)
   if p is not None and len(p)>20:
    v,st,err=cv2.calcOpticalFlowPyrLK(ps,s,p,None,winSize=(21,21),maxLevel=3)
    back,st2,_=cv2.calcOpticalFlowPyrLK(s,ps,v,None,winSize=(21,21),maxLevel=3)
    good=(st.ravel()>0)&(st2.ravel()>0)&(np.linalg.norm(back-p,axis=2).ravel()<.7)
    a=p[good].reshape(-1,2);b=v[good].reshape(-1,2)
    if len(a)>20:
     M,inl=cv2.estimateAffinePartial2D(b,a,method=cv2.RANSAC,ransacReprojThreshold=1.5)
     if M is not None:
      inl=inl.ravel()>0
      # median tracked displacement at native size, per 4-frame interval
      speed=float(np.median(np.linalg.norm(b[inl]-a[inl],axis=1))*2)
      residual=float(np.median(np.linalg.norm(cv2.transform(b[inl][None,:,:],M)[0]-a[inl],axis=1))*2)
      # use local patches around reliable tracks, translation only via subpixel patch sampling
      # high-pass of original frames, restrict to textures with sufficient energy
      ph=hp(prev);gh=hp(g);rr=[];edge=[];details=[];raw=[]
      for aa,bb in zip(a[inl][::3],b[inl][::3]):
       ax,ay=aa*2;bx,by=bb*2
       if min(ax,bx,ay,by)<20 or max(ax,bx)>1900 or max(ay,by)>1068:continue
       p0=cv2.getRectSubPix(ph,(24,24),(float(ax),float(ay)))
       p1=cv2.getRectSubPix(gh,(24,24),(float(bx),float(by)))
       e0=float(np.sqrt(np.mean(p0*p0)));e1=float(np.sqrt(np.mean(p1*p1)))
       if min(e0,e1)<.7:continue
       # relative local HF difference after tracking; includes wind, geometry and compression
       rr.append(float(np.sqrt(np.mean((p0-p1)**2))/(np.sqrt((e0*e0+e1*e1)/2)+1e-6)))
       details.append((e0+e1)/2)
       # classify coherent edge using covariance of Sobel gradients on prev patch
       pp=cv2.getRectSubPix(prev,(24,24),(float(ax),float(ay)))
       dx=cv2.Sobel(pp,cv2.CV_32F,1,0);dy=cv2.Sobel(pp,cv2.CV_32F,0,1)
       xx=float(np.mean(dx*dx));yy=float(np.mean(dy*dy));xy=float(np.mean(dx*dy))
       coherence=np.sqrt((xx-yy)**2+4*xy*xy)/(xx+yy+1e-6)
       if coherence>.65:edge.append(rr[-1])
      if len(rr)>=8:
       records.append([round(t,3),speed,residual,float(inl.mean()),len(rr),float(np.median(rr)),float(np.median(edge)) if len(edge)>=3 else None,len(edge),float(np.median(details))])
  prev=g;ps=s
 cap.release()
 print('decoded sample',decoded,'records',len(records),'duration',i/fps,flush=True)
 # group by measured image displacement; only robust tracking
 valid=[r for r in records if r[3]>.65 and r[2]<1.4]
 bins={}
 for lo,hi in [(0,.25),(.25,2),(2,6),(6,12),(12,25),(25,60),(60,200)]:
  rs=[r for r in valid if lo<=r[1]<hi]; es=[r[6] for r in rs if r[6] is not None]
  bins[f'{lo}-{hi}']={'n':len(rs),'speed':q([r[1] for r in rs]),'HF_residual':q([r[5] for r in rs]),'edge_residual':q(es),'edge_n':len(es),'detail':q([r[8] for r in rs])}
 print('BINS',json.dumps(bins),flush=True)
 out[name]={'total_frames':i,'sampled_frames':decoded,'fps':fps,'records':records,'bins':bins}
 json.dump(out,open(args.out or 'videos/motion-metrics.json','w'),indent=2)
 # montage views each second
 thumb=Image.new('RGB',(960,((len(samples)+3)//4)*151),'#171717');d=ImageDraw.Draw(thumb)
 for k,(t,s) in enumerate(samples):
  x=k%4*240;y=k//4*151
  thumb.paste(Image.fromarray(s).resize((240,136)),(x,y+15));d.text((x+3,y+1),f'{t:.1f}s',fill='white')
 thumb.save(f.replace('.webm','-timeline.jpg'),quality=85)
print('COMPLETE',flush=True)
