import fitz, json, os, numpy as np, cv2, hashlib, glob, shutil, csv
from pathlib import Path
from PIL import Image
import argparse
ap=argparse.ArgumentParser(description='Rebuild the report from captures and metrics.')
ap.add_argument('--data', default=str(Path(__file__).resolve().parent.parent/'capture-data'),
                help='folder with the JPEG captures and metric JSON')
ap.add_argument('--out', default=None, help='output folder')
args=ap.parse_args()
root=Path(args.data).resolve()
if not (root/'urban-metrics.json').exists():
    raise SystemExit(f'urban-metrics.json not found in {root}. Pass --data or see README (capture-data layout).')
os.chdir(root)
out=Path(args.out).resolve() if args.out else root/'publication-v2';out.mkdir(parents=True,exist_ok=True)
mp=Path('videos/motion-metrics.json')
if not mp.exists(): mp=Path('motion-metrics.json')
if not mp.exists():
    raise SystemExit('motion-metrics.json not found in videos/. Run tools/analyze_motion.py first or see README (capture-data layout).')
urban=json.load(open('urban-metrics.json')); motion=json.load(open(mp)); manifest=json.load(open('VIDEO-MANIFEST.json'))
names=['TAA 1440p','SOLIZ 1440p','FSR4 1440p','FSR4 4K','SOLIZ 4K','TAA 4K']
fps=[[40,40,40,40,40,40,40],[40,40,40,41,39,39,38],[38,38,37,39,39,36,36],[29,30,30,28,29,28,29],[34,35,35,32,33,33,33],[40,40,40,39,41,38,37]]
med=[int(np.median(v)) for v in fps]
# Reproduce exploratory forest native-coordinate metrics directly from originals.
forest_files=sorted(glob.glob('Grand Theft Auto VI_2026121011*.jpg'))[:3]
forest_regions={'Distant tree':(.25,.13,.37,.32),'Grass / flowers':(.65,.68,.81,.91),'Central foliage':(.49,.26,.64,.48),'Upper branches':(.79,.055,.94,.17),'Right foliage':(.82,.27,.97,.51),'Middle flowers':(.49,.47,.64,.61),'Shadow grass':(.08,.38,.20,.49),'Tree trunks':(.56,.19,.63,.40),'Roof / pole':(.963,.43,.997,.56)}
def hf(g):
 g=g.astype(np.float32);return float((g-cv2.GaussianBlur(g,(0,0),.7)).std()/((g-cv2.GaussianBlur(g,(0,0),2)).std()+1e-6))
forest={}
for name,b in forest_regions.items():
 vals=[]
 for f in forest_files:
  g=cv2.imread(f,0);h,w=g.shape;x1,y1,x2,y2=[round(v*(w if k%2==0 else h)) for k,v in enumerate(b)]
  vals.append(hf(g[y1:y2,x1:x2]))
 forest[name]=vals
json.dump({'files':forest_files,'regions':forest_regions,'values':forest},open(out/'forest-metrics.json','w'),indent=2)
a=np.array(list(urban['data'].values()));f=np.array(list(forest.values()))
pairs=[(0,1),(2,3),(0,2),(1,3)]
pair_results=[(float((np.median(a[:,i,5]/a[:,j,5])-1)*100),float((np.median(a[:,i,2]/a[:,j,2])-1)*100),int(sum(a[:,i,5]>a[:,j,5]))) for i,j in pairs]
forest_results=[float((np.median(f[:,i]/f[:,j])-1)*100) for i,j in [(0,1),(2,1),(2,0)]]
# PDF design, fixed page composition with fitz
D=fitz.open(); W,H=595,842
navy=(.075,.12,.19); teal=(.03,.45,.43); grey=(.35,.40,.46); muted=(.88,.91,.93); ink=(.12,.16,.22); amber=(.76,.36,.10); white=(1,1,1)
def txt(p,x,y,s,size=10,color=ink,bold=False):
 p.insert_text((x,y),str(s),fontsize=size,fontname='hebo' if bold else 'helv',color=color)
def para(p,x,y,w,s,size=10,lh=14,color=ink,bold=False):
 # wrap using font metrics; preserve paragraph spacing
 font='hebo' if bold else 'helv'
 for line in s.split('\n'):
  words=line.split(); row=''
  for word in words:
   trial=(row+' '+word).strip()
   if fitz.get_text_length(trial,fontname=font,fontsize=size)>w and row:
    txt(p,x,y,row,size,color,bold);y+=lh;row=word
   else:row=trial
  if row:txt(p,x,y,row,size,color,bold);y+=lh
  else:y+=lh*.55
 return y
def page(num,title,sub):
 p=D.new_page(width=W,height=H);p.draw_rect(fitz.Rect(0,0,W,94),color=navy,fill=navy)
 txt(p,34,25,'SINGLE-SESSION EXPLORATORY STUDY  /  10 DEC 2026',8,white,True)
 txt(p,34,56,title,23,white,True);txt(p,34,76,sub,9,(.77,.85,.89))
 p.draw_line((34,803),(561,803),color=muted)
 txt(p,34,820,'CORRECTED EDITION v2  |  La Banda del Patio  |  v1 preserved unmodified',8,grey)
 txt(p,538,820,f'{num:02d}',9,grey,True)
 return p
def sec(p,y,t):txt(p,34,y,t,14,teal,True);return y+22
def box(p,x,y,w,h,top,body):
 p.draw_rect(fitz.Rect(x,y,x+w,y+h),color=muted,fill=(.96,.97,.98))
 txt(p,x+12,y+27,top,23,teal,True);para(p,x+12,y+45,w-24,body,9,12,grey)
MISSING=[]
def img(p,path,x,y,w,h):
 path=str(path)
 if not os.path.exists(path):
  MISSING.append(path);return
 p.insert_image(fitz.Rect(x,y,x+w,y+h),filename=path,keep_proportion=True)
def chart(p,x,y,w,labels,vals,maxv,fmt,colors=None,baseline=0):
 for j,(lab,val) in enumerate(zip(labels,vals)):
  yy=y+j*30;txt(p,x,yy+11,lab,9,ink,True)
  bx=x+150;bw=w-205
  p.draw_rect(fitz.Rect(bx,yy,bx+bw,yy+14),color=muted,fill=muted)
  col=(colors[j] if colors else teal)
  bar=max(0,(val-baseline)/(maxv-baseline))*bw
  if bar>0:p.draw_rect(fitz.Rect(bx,yy,bx+bar,yy+14),color=col,fill=col)
  txt(p,x+w-48,yy+11,fmt(val),9,ink,True)
 return y+30*len(vals)
def table(p,x,y,widths,headers,rows,fs=9,rowh=20):
 xx=x;p.draw_rect(fitz.Rect(x,y,x+sum(widths),y+rowh),color=navy,fill=navy)
 for w,h in zip(widths,headers):txt(p,xx+5,y+rowh-6,h,fs,white,True);xx+=w
 y+=rowh
 for k,row in enumerate(rows):
  if k%2==0:p.draw_rect(fitz.Rect(x,y,x+sum(widths),y+rowh),color=None,fill=(.95,.96,.97))
  xx=x
  for w,v in zip(widths,row):txt(p,xx+5,y+rowh-6,str(v),fs);xx+=w
  y+=rowh
 return y
p=page(1,'FSR4 on base PlayStation 5','Static high-frequency proxy, motion stability and sampled performance | GTA VI')
img(p,'urban-overview.jpg',34,105,527,307)
txt(p,34,792,'Text and data CC BY 4.0; game imagery (c) Rockstar Games / Take-Two, used for research and commentary. See LICENSING.md.',7.5,grey)
txt(p,34,426,'EXECUTIVE SUMMARY',13,teal,True)
y=para(p,34,446,527,'A single-session comparison of four urban screenshots and six manually panned gameplay clips measures how the neural upscalers behave on a base PlayStation 5. The headline is not a detail gain: it is that the FSR4 test path ran with the game TAA still active in every logged window, so the comparison is TAA+FSR4 against TAA, and the static metric is a normalized high-frequency energy ratio, not a perceptual quality score.',11,15)
box(p,34,520,166,82,'+15.5%','SOLIZ vs TAA at 4K: median paired high-frequency energy ratio (proxy, not quality)')
box(p,214,520,166,82,'33 / 29','Sampled REAL FPS: SOLIZ / full FSR4 at 4K, seven HUD reads per clip')
box(p,394,520,166,82,'40 cap','TAA 1440p held the 40 FPS cap in all seven samples; the cap censors headroom')
y=sec(p,638,'Recommended interpretation')
para(p,34,y,527,'TAA 1440p is the most stable sampled baseline, but 40 is a locked ceiling rather than a measured headroom. SOLIZ 1440p is a plausible alternative if its small within-pair high-frequency difference is perceptually worthwhile; the same metric is 3.73% higher at 1440p. Neither neural 4K mode reaches 40 FPS in this run, and a 4K FPS reading includes about 3.3 ms of TAA that a SKIP build would not pay. More high-frequency energy is not more accurate detail. No causal claim about a specific integration defect is made.',10,14)
p=page(2,'Test design and evidence','Hardware, acquisition and controls')
y=sec(p,120,'Reported setup')
y=table(p,34,y,[155,372],['Field','Value'],[['Console','Base PS5; firmware 12.02 (reported)'],['Game','GTA VI PPSA38500; build 01.002.001 previously recorded'],['Render / output','1080p internal intended; 1440p / 4K mod output'],['Target','40 FPS; 120 Hz output; FG intended off'],['Image files','7 JPEGs, 3840 x 2160; 3 exploratory + 4 urban'],['Video files','6 VP9 WebM; 1920 x 1088 encoded; ~59.94 FPS'],['Video color','10-bit YUV 4:2:0, BT.2020 / PQ (HDR)'],['Assignment','Tester-declared modes; not verified inside the image']])
y=sec(p,y+27,'Evidence inventory')
y=para(p,34,y,527,'Urban test: four screenshots over 82 seconds, near-identical framing, identical JPEG quantization tables. SIFT / RANSAC inliers B/C/D vs A: 3066 / 2898 / 2862. Estimated translation <0.1 pixel; scale near unity. Native crops avoid resampling for the main metrics.\nForest test: three screenshots, changing camera, clouds and vegetation; exploratory only.\nMotion test: 11,892 captured frames (~198.4 s), 2,975 sampled, 2,962 tracked intervals, 2,025 accepted intervals and 250,630 local patch pairs. Captured frames are not equivalent to unique game frames.',10,14)
y=sec(p,y+22,'Controls verified after the fact')
y=para(p,34,y,527,'Payload log (667 logged windows): TAA RUN in 667 of 667, frames with TAA dispatches skipped 0. SKIP was never exercised, so no SKIP result is reported. Build F4x 3e20749, SHA-256 9b7d32b3..., 40,472,240 B, pre-fix; the log shows Sharpness and Color OFF in 665 of 668 blocks, RCAS 0. Output 4K is a 2160p post chain from a 1080p render; Output 1440P is a 1440p output scaled 1.5x by the system when the JPEG is saved. The 1440p pair therefore includes the system scaler. Per-capture insertion is not logged: 29% of logged blocks fall below 80% insertion, so a captured frame may contain TAA only.',10,14)
p=page(3,'Exploratory forest test','Three screenshots | weaker controls, useful initial signal')
y=table(p,34,116,[65,225,237],['Image','Tester-declared mode','Timestamp'],[['A','SOLIZ 1440p','11:18:43'],['B','TAA 1440p','11:19:39'],['C','SOLIZ 4K','11:28:11']])
y=sec(p,y+27,'High-frequency energy ratio: median paired ROI ratios (exploratory)')
y=chart(p,34,y,527,['SOLIZ 1440 / TAA 1440','SOLIZ 4K / TAA 1440','SOLIZ 4K / SOLIZ 1440'],forest_results,40,lambda v:f'{v:+.1f}%')
img(p,'triple-right_foliage.jpg',34,y+10,527,160)
txt(p,34,y+180,'Actual crop montage: A / B / C, left to right (aligned).',9,grey)
img(p,'triple-distant_tree.jpg',34,y+194,527,140)
txt(p,34,y+345,'Actual crop montage: distant foliage (aligned).',9,grey)
para(p,34,y+367,527,'Nine native-coordinate ROIs reproduced from the original screenshots. Camera, clouds and illumination differed, and there is no TAA 4K control, so these are cross-resolution comparisons and cannot isolate upscaler from resolution. Treat the largest value as a reason to run a controlled test, not as a result. The urban experiment supersedes this as the primary static comparison.',9.5,13)
p=page(4,'Urban static comparison','Four screenshots | tester-declared labels, near-identical camera')
y=table(p,34,116,[45,167,100,215],['ID','Mode (declared)','Time','JPEG bytes'],[['A','SOLIZ 4K','11:37:28','891,611'],['B','TAA 4K','11:37:55','810,779'],['C','SOLIZ 1440p','11:38:25','789,609'],['D','TAA 1440p','11:38:50','782,598']])
y=sec(p,y+25,'Pairwise median ratios across 16 ROIs')
labs=['SOLIZ / TAA 4K','SOLIZ / TAA 1440p','SOLIZ 4K / 1440p','TAA 4K / 1440p']
y=table(p,34,y,[220,105,105,97],['Comparison','HF ratio','Laplacian SD','ROI wins'],[[lab,f'{v[0]:+.2f}%',f'{v[1]:+.2f}%',f'{v[2]}/16'] for lab,v in zip(labs,pair_results)])
y=sec(p,y+25,'Relative high-frequency energy (D = 100)')
inds=np.median(a[:,:,5]/a[:,3:4,5],axis=0)*100
y=chart(p,34,y,527,['A  SOLIZ 4K','B  TAA 4K','C  SOLIZ 1440p','D  TAA 1440p'],inds,130,lambda v:f'{v:.1f}',[teal,grey,teal,grey],baseline=0)
y=para(p,34,y+8,527,'The normalized indicator is SD(Y - G0.7(Y)) / SD(Y - G2(Y)), where G is Gaussian blur with sigma in pixels. Laplacian SD is a secondary high-frequency indicator. Both may increase with noise, aliasing or sharpening; neither is a perceptual quality or accuracy score. The two 4K/1440p rows mix a different output path and the system 1.5x scaler, so they do not isolate resolution.',10,14)
y=sec(p,y+20,'Static subset cross-check')
para(p,34,y,527,'Nine predominantly static geometry/texture ROIs: SOLIZ/TAA +13.05% at 4K, +3.76% at 1440p. Four vegetation ROIs: +15.50% at 4K, +3.82% at 1440p. These are medians of paired ratios within one image pair; 16 of 16 regions pointing the same way is spatial consistency, not statistical significance, and does not extend beyond this pair.',10,14)
p=page(5,'Sixteen regions, quantified','SOLIZ compared with TAA at the same output resolution')
rows=[]
for n,v in urban['data'].items():
 z=np.array(v);rows.append([n,f'{(z[0,5]/z[1,5]-1)*100:+.1f}%',f'{(z[2,5]/z[3,5]-1)*100:+.1f}%'])
y=table(p,34,116,[275,126,126],['Region of interest','4K HF ratio','1440p HF ratio'],rows,rowh=20)
y=sec(p,y+24,'Edge widths: the v1 table is withdrawn')
y=para(p,34,y,527,'Version 1 printed a table of 10-90% edge transition widths for 236 matched locations and 944 profiles. No generator script and no raw measurements exist for it, so it cannot be reproduced and is withdrawn here rather than reprinted. Its own numbers do not support the detail reading either: the 4K SOLIZ widths are 0.01 to 0.41 px narrower than TAA at 4K, but the 4K SOLIZ image is not the narrowest of the four in any of the five elements, while the 1440p SOLIZ column is the narrowest in three of the five. Extra high-frequency content is therefore not evidence of sharper isolated edges, and the subjective impression of a sharper image at 4K remains an impression.',10,14)
p=page(6,'Visual evidence: urban crops','Original-pixel crops | A/B top row, C/D bottom row')
img(p,'urban-ALPHA-sign.jpg',34,112,250,140);img(p,'urban-fence.jpg',310,112,250,140)
txt(p,34,265,'ALPHA sign',10,teal,True);txt(p,310,265,'Metal fence',10,teal,True)
img(p,'urban-distant-canopy.jpg',34,278,527,238)
txt(p,34,530,'Distant canopy',10,teal,True)
img(p,'urban-yellow-text.jpg',34,542,527,201)
txt(p,34,758,'Road lettering | All images are actual generated crop montages, not mockups.',9,grey)
p=page(7,'Performance: six modes','REAL counter | seven observations per clip, not continuous telemetry')
y=chart(p,34,122,527,names,med,42,lambda v:f'{v} FPS',[grey,teal,teal,amber,amber,grey])
y=table(p,34,y+8,[145,42,42,42,42,42,42,42,48],['Mode','2s','6s','10s','14s','18s','22s','26s','Med.'],[[n,*v,m] for n,v,m in zip(names,fps,med)],fs=8.5,rowh=22)
y=sec(p,y+26,'Frame-time equivalents')
y=table(p,34,y,[210,105,106,106],['Mode','Median FPS','ms / frame','vs 40 FPS'],[[n,m,f'{1000/m:.2f}',f'{(m/40-1)*100:+.1f}%'] for n,m in zip(names,med)],rowh=19)
para(p,34,y+20,527,'The 40 FPS budget is 25 ms/frame. These reciprocals are not GPU timings. The continuous payload telemetry gives lower medians than the HUD: 38.9 at SOLIZ 1440p (n=30), 32.2 at SOLIZ 4K (n=20), 36.3 at full FSR4 1440p (n=8) and 26.8 at full FSR4 4K (n=2). TAA 1440p and SOLIZ 1440p sit at the 40 LOCK ceiling, limiter 39.96, so their FPS tells us nothing about remaining headroom; full FSR4 1440p does not sit at the cap. TAA costs 3.3 ms at 4K, which is why a 4K FPS number here includes redundant work that an experimental SKIP path would remove. No 1% lows, pacing trace or independent validation of HUD telemetry are available.',10,14)
p=page(8,'Temporal stability','Motion-compensated local high-frequency residual | lower means less change')
vals=[v['bins']['12-25']['HF_residual'][1] for v in motion.values()];fast=[v['bins']['25-60']['HF_residual'][1] for v in motion.values()]
y=sec(p,120,'Moderate movement: 12-25 px per four capture frames')
y=chart(p,34,y,527,names,vals,.75,lambda v:f'{v:.3f}',[grey,teal,teal,amber,amber,grey])
y=sec(p,y+12,'Faster movement: 25-60 px per four capture frames')
y=chart(p,34,y,527,names,fast,.75,lambda v:f'{v:.3f}',[grey,teal,teal,amber,amber,grey])
y=table(p,34,y+7,[197,85,80,85,80],['Mode','Moderate','n','Faster','n'],[[n,f'{a:.4f}',v['bins']['12-25']['n'],f'{b:.4f}',v['bins']['25-60']['n']] for n,a,b,v in zip(names,vals,fast,motion.values())],fs=8.5,rowh=17)
para(p,34,y+18,527,'Exploratory, not an effect of mode. The +19.3% and +29.2% figures come from 4K clips running at 33 and 29 sampled FPS against 40 for TAA 4K; cadence and image quality are confounded, with r = -0.886 between FPS and residual. At matched cadence in 1440p the residual is +8.4% for SOLIZ and -6.0% for full FSR4, which is the only like-for-like reading, and it rests on one clip per mode. Residual is computed on 8-bit PQ luma; the duplicate-frame noise floor is at most 0.06, and it is not calibrated photometry. Higher residual is consistent with instability but mixes position, width, contrast, cadence and compression; it is not an aliasing measurement, and it is not equivalent to a worse image.',9,12)
p=page(9,'Motion method and visual checks','Reproducible pipeline | evidence and exclusions')
img(p,'videos/roof-matched-angle.jpg',34,110,527,430)
txt(p,34,553,'Six real frames around the roof/cable view; angle differences remain.',9,grey)
y=sec(p,580,'Processing pipeline')
para(p,34,y,527,'Decode and retrieve every fourth capture frame; exclude HUD and central character; track background features by forward/backward Lucas-Kanade at half resolution; RANSAC partial affine consensus; compare 24 x 24 high-pass patches around local tracked points. Residual = RMS of patch difference / pooled RMS high-pass energy. Accept intervals with inlier fraction >0.65 and median reprojection residual <1.4 native pixels. Stratify by tracked displacement.\nDirect cross-clip roof alignment was unreliable and excluded. The clips are 1920 x 1088: the 4K output arrives downscaled about 2x from a 2x downscale, and the 1440p clips about 1.33x, so cross-output temporal comparison is confounded too. The full FSR4 1440p clip includes a pause menu near 31 s; the reported moving bins do not rely on static-hold ranks.',9.5,13)
p=page(10,'Conclusions and next steps','What the evidence supports, what it does not, and what to test')
y=sec(p,116,'Decision matrix')
y=table(p,34,y,[155,68,124,180],['Mode','FPS','Static evidence','Motion / interpretation'],[['TAA 1440p','40','Baseline','At the 40 cap; no headroom information'],['SOLIZ 1440p','40','+3.73% vs TAA','Within-pair HF proxy; not perceptual'],['FSR4 1440p','38','Not controlled','Residual -6.0% at matched cadence'],['FSR4 4K','29','Not controlled','Residual confounded with 29 FPS'],['SOLIZ 4K','33','+15.50% vs TAA','Residual confounded with 33 FPS'],['TAA 4K','40','+2.83% vs 1440p','At the cap; costs 3.3 ms per frame']],fs=8.5,rowh=22)
y=sec(p,y+25,'Open technical questions')
y=para(p,34,y,527,'1. Test SKIP TAA against RUN in the same 4K scene. It is the single measurement this study lacks, and it is worth about 3.3 ms: SOLIZ would move from 33 to roughly 37-38 FPS and full FSR4 from 29 to about 32.\n2. Repeat controlled pans per mode with matched exposure, speed and several independent runs; test equal FPS caps to separate reconstruction from cadence.\n3. Log each capture with absolute timestamps and the inserted/applies counters, so labels stop being testimony.\n4. Capture continuous frame-time and GPU telemetry; report medians, percentiles and pacing.\n5. Treat motion vectors, jitter sign, history resets and reactive-mask absence as hypotheses only; measure them with an A/B matrix.\n6. Obtain native or higher-bitrate 4K motion evidence before claiming anything about 4K aliasing.',10,14)
y=sec(p,y+22,'Publication status')
y=para(p,34,y,527,'This corrected edition is published as a single-session exploratory study, AI-assisted, and is not an independent replication. It is a question to the developers and to the community, not a bug report: the useful contribution is the verified TAA RUN state and the SKIP cost, not the image comparison. Reference project: https://github.com/windystrife/ps5-mvfg-fsr4\nSupporting files: urban-metrics.json, forest-metrics.json, motion-metrics.json, VIDEO-MANIFEST.json, analyze_motion.py, analyze_views.py, build_report.py; original images and clips.',9,12)
p=page(11,'Corrections in this edition','v2, 10 December 2026 | v1 preserved unmodified')
y=sec(p,116,'Blocking corrections')
y=para(p,34,y,527,'B1  Framing. "Controlled four-screenshot comparison" and "confirmed mode labels" corrected throughout: this is a single session, one image pair per resolution, and the labels are declared by the tester and not verified inside the image.',9.5,13)
y=para(p,34,y+6,527,'B2  TAA state. "TAA RUN/SKIP remain unverified" replaced by the live payload log: TAA RUN in 667 of 667 windows, 0 dispatches skipped, SKIP never tested. The comparison is TAA+FSR4 against TAA, not FSR4 instead of TAA.',9.5,13)
y=para(p,34,y+6,527,'B3  Temporal attribution. The +19.3% and +29.2% figures are marked exploratory and confounded with cadence; the matched-cadence 1440p values (+8.4% SOLIZ, -6.0% full FSR4) are added.',9.5,13)
y=sec(p,y+22,'Major and minor corrections')
y=para(p,34,y,527,'M1: "fine detail" renamed to normalized high-frequency energy ratio, a proxy and not a quality score. M2: edge widths do not consistently favour SOLIZ. M3: 40 FPS is a locked ceiling, continuous telemetry medians added. M4: the hardcoded edge-width table withdrawn. M5: seven HUD observations per clip, continuous log medians added. M6: output chains and the system 1.5x scaler stated. M7: build hash, size and settings stated.\nm1: forest figures labelled cross-resolution and exploratory. m2: 4K/1440p rows labelled as output-path effects. m3: TAA 4K described as at the cap, with its 3.3 ms cost. m4: residual definition and noise floor added. m5: publication recommendation changed to hold until SKIP is measured. m6: "independent study" corrected to single-session exploratory, AI-assisted. m7: residual is not equivalent to a worse image. m8: video downscale factors stated. m9: the tester observation stays an observation. m10: the fork README claim "in place of TAA" does not hold for this build, where TAA ran.',9,12)
y=sec(p,y+18,'What did not change')
para(p,34,y,527,'No number from v1 was found wrong. build_report.py regenerates v1 with identical text and size, and 13 of 13 hashes match. The measurements stand; the attribution and framing did not. v1 remains available for comparison so readers can audit the corrections rather than trust them.',10,14)
D.set_metadata({'title':'FSR4 on base PS5 - single-session image quality study (v2, corrected)','author':'Alejandro / La Banda del Patio (AI-assisted analysis)','subject':'Static high-frequency proxy, temporal stability, sampled FPS','keywords':'FSR4 SOLIZ TAA PS5 GTA VI SKIP'})
if MISSING:
 raise SystemExit('Missing figures, no PDF written:\n  - '+'\n  - '.join(MISSING)+'\nCopy them from comparisons/screenshots/ as shown in README (capture-data layout).')
pdf=out/'FSR4_BASE_PS5_TECHNICAL_REPORT_v2.pdf';D.save(pdf,garbage=4,deflate=True);print('PDF',pdf,pdf.stat().st_size,len(D))
with open(out/'summary.csv','w') as h:
 w=csv.writer(h);w.writerow(['mode','median_real_fps','sample_min','sample_max','moderate_residual','moderate_n','fast_residual','fast_n'])
 for n,fr,v,aa,bb in zip(names,fps,motion.values(),vals,fast):w.writerow([n,int(np.median(fr)),min(fr),max(fr),aa,v['bins']['12-25']['n'],bb,v['bins']['25-60']['n']])
files=sorted(glob.glob('Grand Theft Auto VI*.jpg'))+sorted(glob.glob('videos/*.webm'))
with open(out/'SHA256SUMS.txt','w') as h:
 for fn in files:
  h.write(hashlib.sha256(open(fn,'rb').read()).hexdigest()+'  '+fn+'\n')
from PIL import ImageDraw
contact=Image.new('RGB',(800,1125),'white');draw=ImageDraw.Draw(contact)
for i,pg in enumerate(D):
 pix=pg.get_pixmap(matrix=fitz.Matrix(.32,.32),alpha=False)
 im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); x=(i%4)*200;y=(i//4)*375
 contact.paste(im,(x,y+20));draw.text((x+5,y+5),str(i+1),fill='black')
 print('page',i+1,len(pg.get_text()),'chars')
contact.save(out/'report-preview.jpg',quality=90)
print('COMPLETE',flush=True)
