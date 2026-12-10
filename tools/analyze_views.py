import cv2,numpy as np,glob,os,json,argparse
from pathlib import Path
from PIL import Image,ImageDraw
cv2.setNumThreads(2)
ap=argparse.ArgumentParser(description='Regenerate the per-view checks used by the motion method.')
ap.add_argument('--videos', default=str(Path(__file__).resolve().parent.parent/'capture-data'/'videos'),
                help='folder containing the six .webm clips')
ap.add_argument('--out', default=None)
args=ap.parse_args()
vp=Path(args.videos).resolve()
if not vp.is_dir() or not list(vp.glob('*.webm')):
    raise SystemExit(f'no .webm clips in {vp}. Download them from the release, or pass --videos.')
os.chdir(vp.parent)
fs=sorted(glob.glob('videos/*.webm')); allframes=[]
hud=Image.new('RGB',(1260,6*105),'#111111');d=ImageDraw.Draw(hud)
for i,f in enumerate(fs):
 cap=cv2.VideoCapture(f);frames=[]
 for j,t in enumerate([2,6,10,14,18,22,26]):
  cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,im=cap.read()
  if ok:
   p=Image.fromarray(cv2.cvtColor(im[:39,:180],cv2.COLOR_BGR2RGB)).resize((180,39))
   hud.paste(p,(j*180,i*105+25));d.text((j*180+4,i*105+5),f'{i+1} {t}s',fill='white')
 for t in np.arange(1,29,.5):
  cap.set(cv2.CAP_PROP_POS_MSEC,t*1000);ok,im=cap.read()
  if ok:frames.append((float(t),cv2.cvtColor(im,cv2.COLOR_BGR2GRAY)))
 cap.release();allframes.append(frames)
hud.save('videos/hud-fps.png')
# SIFT matching reference views at beginning and building, choose most similar geometrical view
sift=cv2.SIFT_create(nfeatures=1300);matcher=cv2.BFMatcher()
mask=np.zeros((544,960),np.uint8);mask[72:500,30:310]=255;mask[72:500,570:930]=255
def desc(g):
 sm=cv2.resize(g,(960,544),interpolation=cv2.INTER_AREA)
 return sift.detectAndCompute(sm,mask)
def match(r,f):
 kr,dr=r;k,d=f
 if d is None or dr is None:return None
 pairs=matcher.knnMatch(d,dr,k=2);good=[m for m,n in pairs if m.distance<.75*n.distance]
 if len(good)<12:return None
 a=np.float32([k[m.queryIdx].pt for m in good])*2;b=np.float32([kr[m.trainIdx].pt for m in good])*2
 M,inl=cv2.findHomography(a,b,cv2.RANSAC,3)
 if M is None:return None
 n=int(inl.sum())
 return n,M
# score by matched inliers + penalty large displacement at reference points
references=[('forest',0,2.),('building',1,18.)]
result={}
for name,ri,rt in references:
 ref=min(allframes[ri],key=lambda t:abs(t[0]-rt))[1];rd=desc(ref)
 matches=[]
 for i,frames in enumerate(allframes):
  cand=[]
  for t,g in frames:
   if name=='forest' and t>6:continue
   if name=='building' and t<8:continue
   z=match(rd,desc(g))
   if z is None:continue
   n,M=z
   pts=np.float32([[[300,300],[1600,300],[300,900],[1600,900]]])
   delta=np.linalg.norm(cv2.perspectiveTransform(pts,M)-pts,axis=2).mean()
   cand.append((n/(1+delta/180),n,t,g,M,float(delta)))
  if not cand:matches.append(None);continue
  score,n,t,g,M,delta=max(cand,key=lambda a:a[0]);matches.append((t,g,M,n,delta));print(name,i+1,t,n,round(delta,1),flush=True)
 # native patches at homologous coordinates, no interpolation
 # create reference image with label rectangles from selected regions
 if name=='forest': rois={'left canopy':(.14,.20,.27,.39),'right canopy':(.67,.22,.85,.40),'grass left':(.10,.68,.26,.88),'grass right':(.66,.68,.85,.88)}
 else: rois={'roof':(.10,.46,.28,.55),'cables':(.13,.25,.32,.37),'pole':(.27,.29,.34,.51),'right canopy':(.69,.17,.85,.40),'grass':(.66,.67,.85,.88)}
 result[name]={'matches':[None if v is None else {'t':v[0],'inliers':v[3],'delta':v[4]} for v in matches],'regions':{}}
 refim=Image.fromarray(ref).convert('RGB');rdraw=ImageDraw.Draw(refim)
 for n,b in rois.items():
  x1,y1,x2,y2=[round(v*(1920 if k%2==0 else 1088)) for k,v in enumerate(b)]
  w,h=x2-x1,y2-y1;center=np.float32([[[(x1+x2)/2,(y1+y2)/2]]]);rdraw.rectangle((x1,y1,x2,y2),outline='red',width=3);rdraw.text((x1,y1),n,fill='red')
  out=Image.new('RGB',(3*w,2*(h+20)),'#171717');d=ImageDraw.Draw(out);vals=[]
  for i,v in enumerate(matches):
   if v is None:vals.append(None);continue
   t,g,M,_,_=v
   c=cv2.perspectiveTransform(center,np.linalg.inv(M))[0,0];x,y=round(float(c[0])-w/2),round(float(c[1])-h/2)
   if x<0 or y<0 or x+w>1920 or y+h>1088:vals.append(None);continue
   p=g[y:y+h,x:x+w];a=p.astype(np.float32);hi=a-cv2.GaussianBlur(a,(0,0),.7);mid=a-cv2.GaussianBlur(a,(0,0),2)
   vals.append([float(a.mean()),float(hi.std()/(mid.std()+1e-6)),float(hi.std()),float(cv2.Laplacian(a,cv2.CV_32F).std())])
   xx=i%3*w;yy=i//3*(h+20);out.paste(Image.fromarray(p),(xx,yy+20));d.text((xx+3,yy+3),f'{i+1} {t:.1f}s',fill='white')
  result[name]['regions'][n]=vals;out.save('videos/view-'+name+'-'+n.replace(' ','-')+'.png')
 refim.thumbnail((960,544));refim.save('videos/view-'+name+'-reference.jpg')
json.dump(result,open(args.out or 'videos/view-metrics.json','w'),indent=2)
print('COMPLETE',flush=True)
