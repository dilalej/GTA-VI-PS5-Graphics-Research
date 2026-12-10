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
out=Path(args.out).resolve() if args.out else root/'publication';out.mkdir(parents=True,exist_ok=True)
urban=json.load(open('urban-metrics.json')); motion=json.load(open('videos/motion-metrics.json')); manifest=json.load(open('VIDEO-MANIFEST.json'))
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
 txt(p,34,25,'INDEPENDENT PS5 IMAGE QUALITY STUDY  /  10 DEC 2026',8,white,True)
 txt(p,34,56,title,23,white,True);txt(p,34,76,sub,9,(.77,.85,.89))
 p.draw_line((34,803),(561,803),color=muted)
 txt(p,34,820,'RESEARCH DRAFT  |  Alejandro / assisted analysis  |  Not yet submitted',8,grey)
 txt(p,538,820,f'{num:02d}',9,grey,True)
 return p
def sec(p,y,t):txt(p,34,y,t,14,teal,True);return y+22
def box(p,x,y,w,h,top,body):
 p.draw_rect(fitz.Rect(x,y,x+w,y+h),color=muted,fill=(.96,.97,.98))
 txt(p,x+12,y+27,top,23,teal,True);para(p,x+12,y+45,w-24,body,9,12,grey)
def img(p,path,x,y,w,h):
 path=str(path)
 if not os.path.exists(path):return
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
p=page(1,'FSR4 on base PlayStation 5','Static detail, motion stability and sampled performance | GTA VI')
img(p,'urban-overview.jpg',34,105,527,307)
txt(p,34,426,'EXECUTIVE SUMMARY',13,teal,True)
y=para(p,34,446,527,'A controlled four-screenshot urban comparison and six manually panned gameplay clips reveal a practical trade-off: SOLIZ at 4K increases apparent fine detail relative to TAA, but the neural 4K modes fall short of the 40 FPS target and show greater motion-compensated high-frequency variation.',11,15)
box(p,34,520,166,82,'+15.5%','SOLIZ vs TAA at 4K: median paired static detail indicator')
box(p,214,520,166,82,'33 / 29','Median sampled REAL FPS: SOLIZ / full FSR4 at 4K')
box(p,394,520,166,82,'40 FPS','TAA 1440p and SOLIZ 1440p: sampled medians')
y=sec(p,638,'Recommended interpretation')
para(p,34,y,527,'TAA 1440p is the most consistent sampled 40 FPS baseline. SOLIZ 1440p is a plausible alternative if its small static-detail advantage is perceptually worthwhile. Neither neural 4K mode maintains 40 FPS in this run. More high-frequency energy is not necessarily more accurate detail. No causal claim about a specific integration defect is made.',10,14)
p=page(2,'Test design and evidence','Hardware, acquisition and controls')
y=sec(p,120,'Reported setup')
y=table(p,34,y,[155,372],['Field','Value'],[['Console','Base PS5; firmware 12.02 (reported)'],['Game','GTA VI PPSA38500; build 01.002.001 previously recorded'],['Render / output','1080p internal intended; 1440p / 4K mod output'],['Target','40 FPS; 120 Hz output; FG intended off'],['Image files','7 JPEGs, 3840 x 2160; 3 exploratory + 4 urban'],['Video files','6 VP9 WebM; 1920 x 1088 encoded; ~59.94 FPS'],['Video color','10-bit YUV 4:2:0, BT.2020 / PQ (HDR)'],['Assignment','Tester-confirmed modes, chronological filenames']])
y=sec(p,y+27,'Evidence inventory')
y=para(p,34,y,527,'Urban test: four screenshots over 82 seconds, near-identical framing, identical JPEG quantization tables. SIFT / RANSAC inliers B/C/D vs A: 3066 / 2898 / 2862. Estimated translation <0.1 pixel; scale near unity. Native crops avoid resampling for the main metrics.\nForest test: three screenshots, changing camera, clouds and vegetation; exploratory only.\nMotion test: 11,892 captured frames (~198.4 s), 2,975 sampled, 2,962 tracked intervals, 2,025 accepted intervals and 250,630 local patch pairs. Captured frames are not equivalent to unique game frames.',10,14)
y=sec(p,y+22,'Controls not independently verified')
para(p,34,y,527,'Exact mod build/hash, TAA RUN/SKIP, per-capture settings, capture pipeline position relative to the injected upscaler, and continuous frame-time telemetry remain unverified. Screenshots are 4K files, not proof of native 4K rendering. The 1080-class videos cannot establish native 4K temporal image quality. All results are single runs, not independent statistical replicates.',10,14)
p=page(3,'Exploratory forest test','Three screenshots | weaker controls, useful initial signal')
y=table(p,34,116,[65,225,237],['Image','Tester-confirmed mode','Timestamp'],[['A','SOLIZ 1440p','11:18:43'],['B','TAA 1440p','11:19:39'],['C','SOLIZ 4K','11:28:11']])
y=sec(p,y+27,'Fine-detail indicator: median paired ROI ratios')
y=chart(p,34,y,527,['SOLIZ 1440 / TAA 1440','SOLIZ 4K / TAA 1440','SOLIZ 4K / SOLIZ 1440'],forest_results,40,lambda v:f'{v:+.1f}%')
img(p,'triple-right_foliage.jpg',34,y+10,527,160)
txt(p,34,y+180,'Actual crop montage: A / B / C, left to right (aligned).',9,grey)
img(p,'triple-distant_tree.jpg',34,y+194,527,140)
txt(p,34,y+345,'Actual crop montage: distant foliage (aligned).',9,grey)
para(p,34,y+367,527,'Nine native-coordinate ROIs reproduced from the original screenshots. Camera and illumination differed; the 4K mode cannot be isolated from resolution without a TAA 4K control. The later urban experiment supersedes this as the primary static comparison.',9.5,13)
p=page(4,'Urban static comparison','Four screenshots | confirmed mode labels, near-identical camera')
y=table(p,34,116,[45,167,100,215],['ID','Mode','Time','JPEG bytes'],[['A','SOLIZ 4K','11:37:28','891,611'],['B','TAA 4K','11:37:55','810,779'],['C','SOLIZ 1440p','11:38:25','789,609'],['D','TAA 1440p','11:38:50','782,598']])
y=sec(p,y+25,'Paired median changes across 16 ROIs')
labs=['SOLIZ / TAA 4K','SOLIZ / TAA 1440p','SOLIZ 4K / 1440p','TAA 4K / 1440p']
y=table(p,34,y,[220,105,105,97],['Comparison','Fine detail','Laplacian SD','ROI wins'],[[lab,f'{v[0]:+.2f}%',f'{v[1]:+.2f}%',f'{v[2]}/16'] for lab,v in zip(labs,pair_results)])
y=sec(p,y+25,'Relative fine-detail indicator (D = 100)')
inds=np.median(a[:,:,5]/a[:,3:4,5],axis=0)*100
y=chart(p,34,y,527,['A  SOLIZ 4K','B  TAA 4K','C  SOLIZ 1440p','D  TAA 1440p'],inds,130,lambda v:f'{v:.1f}',[teal,grey,teal,grey],baseline=0)
y=para(p,34,y+8,527,'The normalized indicator is SD(Y - G0.7(Y)) / SD(Y - G2(Y)), where G is Gaussian blur with sigma in pixels. Laplacian SD is a secondary high-frequency indicator. Both may increase with noise, aliasing or sharpening; neither is a perceptual quality or accuracy score.',10,14)
y=sec(p,y+20,'Static subset cross-check')
para(p,34,y,527,'Nine predominantly static geometry/texture ROIs: SOLIZ/TAA +13.05% at 4K, +3.76% at 1440p. Four vegetation ROIs: +15.50% at 4K, +3.82% at 1440p. Percentages are medians of paired ratios; do not subtract aggregate indices to infer paired effects.',10,14)
p=page(5,'Sixteen regions, quantified','SOLIZ compared with TAA at the same output resolution')
rows=[]
for n,v in urban['data'].items():
 z=np.array(v);rows.append([n,f'{(z[0,5]/z[1,5]-1)*100:+.1f}%',f'{(z[2,5]/z[3,5]-1)*100:+.1f}%'])
y=table(p,34,116,[275,126,126],['Region of interest','4K detail change','1440p detail change'],rows,rowh=20)
y=sec(p,y+24,'Edge transition widths (10-90%, pixels)')
edges=[['ALPHA','3.15','3.18','3.39','2.92'],['Road lettering','2.01','2.42','1.89','2.02'],['Wall','4.48','4.49','4.28','4.16'],['Awnings','3.47','3.54','3.33','3.64'],['Posts','3.46','3.47','3.00','3.06']]
y=table(p,34,y,[179,87,87,87,87],['Element','A','B','C','D'],edges)
para(p,34,y+22,527,'236 matched edge locations, 944 profiles; A is not consistently the narrowest. Extra high-frequency content is not simply evidence of sharper isolated edges. Changes in local lighting, animated vegetation, compression and texture remain confounds.',10,14)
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
para(p,34,y+20,527,'The 40 FPS budget is 25 ms/frame. SOLIZ 4K implies ~30.30 ms and full FSR4 4K ~34.48 ms at their sampled medians. These reciprocals are not direct GPU timings. TAA at 4K retained near-target performance, with sampled drops to 37 FPS. No 1% lows, pacing trace or independent validation of HUD telemetry are available.',10,14)
p=page(8,'Temporal stability','Motion-compensated local high-frequency residual | lower means less change')
vals=[v['bins']['12-25']['HF_residual'][1] for v in motion.values()];fast=[v['bins']['25-60']['HF_residual'][1] for v in motion.values()]
y=sec(p,120,'Moderate movement: 12-25 px per four capture frames')
y=chart(p,34,y,527,names,vals,.75,lambda v:f'{v:.3f}',[grey,teal,teal,amber,amber,grey])
y=sec(p,y+12,'Faster movement: 25-60 px per four capture frames')
y=chart(p,34,y,527,names,fast,.75,lambda v:f'{v:.3f}',[grey,teal,teal,amber,amber,grey])
y=table(p,34,y+7,[197,85,80,85,80],['Mode','Moderate','n','Faster','n'],[[n,f'{a:.4f}',v['bins']['12-25']['n'],f'{b:.4f}',v['bins']['25-60']['n']] for n,a,b,v in zip(names,vals,fast,motion.values())],fs=8.5,rowh=17)
para(p,34,y+18,527,'SOLIZ 4K vs TAA 4K: +19.3% residual at moderate speed; full FSR4 4K: +29.2%. Higher residual is consistent with instability but is not a direct aliasing measurement. Lower FPS, wind, codec, blur and tracking error contribute. Unequal sample counts and dependent frames prevent formal significance claims.',9,12)
p=page(9,'Motion method and visual checks','Reproducible pipeline | evidence and exclusions')
img(p,'videos/roof-matched-angle.jpg',34,110,527,430)
txt(p,34,553,'Six real frames around the roof/cable view; angle differences remain.',9,grey)
y=sec(p,580,'Processing pipeline')
para(p,34,y,527,'Decode and retrieve every fourth capture frame; exclude HUD and central character; track background features by forward/backward Lucas-Kanade at half resolution; RANSAC partial affine consensus; compare 24 x 24 high-pass patches around local tracked points. Residual = RMS of patch difference / pooled RMS high-pass energy. Accept intervals with inlier fraction >0.65 and median reprojection residual <1.4 native pixels. Stratify by tracked displacement.\nDirect cross-clip roof alignment was unreliable and excluded. Specific edge and ghosting measurements remain inconclusive. The full FSR4 1440p clip includes a pause menu near 31 s; the reported moving bins do not rely on static-hold ranks.',9.5,13)
p=page(10,'Conclusions and next steps','Practical recommendation and proposed developer investigation')
y=sec(p,120,'Decision matrix')
y=table(p,34,y,[155,68,124,180],['Mode','FPS','Static evidence','Motion / interpretation'],[['TAA 1440p','40','Baseline','Most consistent baseline'],['SOLIZ 1440p','40','+3.73% vs TAA','Modest detail trade-off'],['FSR4 1440p','38','Not controlled','Promising moderate residual'],['FSR4 4K','29','Not controlled','Highest measured residual'],['SOLIZ 4K','33','+15.50% vs TAA','Detail vs stability / FPS'],['TAA 4K','40','+2.83% vs 1440p','Near target; sampled drops']],fs=8.5,rowh=22)
y=sec(p,y+25,'Open technical questions')
y=para(p,34,y,527,'1. Verify payload version/hash, actual render/output settings, TAA RUN/SKIP, and capture point.\n2. Repeat controlled pans in each mode with matched exposure, camera speed and several independent runs. Test equal FPS caps to separate temporal reconstruction from cadence.\n3. Capture continuous frame-time and GPU telemetry; report medians, percentiles and pacing.\n4. Investigate motion vectors, jitter, history/disocclusion handling and possible interaction with game TAA only as hypotheses.\n5. Obtain native 4K motion evidence if possible; isolate specific cable/roof aliasing and ghosting. Compare full FSR4 static images in the same scene.',10,14)
y=sec(p,y+22,'Publication recommendation')
y=para(p,34,y,527,'Submit one concise English discussion or issue to windystrife/ps5-mvfg-fsr4 after checking the repository and confirming the build. Link the report, representative crops and reproducible data. Preserve raw originals separately and share only with the tester\'s approval. No code change, bug diagnosis or upstream acceptance is claimed.',10,14)
para(p,34,y+17,527,'Reference project: https://github.com/windystrife/ps5-mvfg-fsr4\nSupporting files: urban-metrics.json, forest-metrics.json, motion-metrics.json, VIDEO-MANIFEST.json, analyze_motion.py, analyze_views.py, build_report.py; original images and clips.',9,12,grey)
D.set_metadata({'title':'FSR4 on base PS5 - independent image quality study','author':'Alejandro (AI-assisted analysis)','subject':'Static detail, temporal stability, sampled FPS','keywords':'FSR4 SOLIZ TAA PS5 GTA VI'})
pdf=out/'FSR4_BASE_PS5_TECHNICAL_REPORT.pdf';D.save(pdf,garbage=4,deflate=True);print('PDF',pdf,pdf.stat().st_size,len(D))
# source manifest and concise submission text; no upload
with open(out/'summary.csv','w') as h:
 w=csv.writer(h);w.writerow(['mode','median_real_fps','sample_min','sample_max','moderate_residual','moderate_n','fast_residual','fast_n'])
 for n,fr,v,a,b in zip(names,fps,motion.values(),vals,fast):w.writerow([n,int(np.median(fr)),min(fr),max(fr),a,v['bins']['12-25']['n'],b,v['bins']['25-60']['n']])
(out/'GITHUB-DRAFT.md').write_text("""# Base PS5: SOLIZ / FSR4 vs GAME TAA — independent static and temporal measurements

Tested on base PS5 (reported FW 12.02), GTA VI, intended 1080p render / 40 FPS target. Exact payload version and TAA RUN/SKIP still to verify.

Four matched 4K JPEG captures show SOLIZ vs TAA at the same output setting increased our normalized fine-detail indicator by **15.50% at 4K** and **3.73% at 1440p** (16/16 regions in both cases). This is not a perceptual quality score.

Six 1080-class HDR gameplay clips show median sampled REAL FPS of 40 / 40 / 38 / 29 / 33 / 40 for TAA 1440p / SOLIZ 1440p / FSR4 1440p / FSR4 4K / SOLIZ 4K / TAA 4K. Motion-compensated high-frequency residual during moderate motion was higher for the neural 4K modes (+19.3% SOLIZ, +29.2% full FSR4 vs TAA 4K). Lower FPS, capture compression, lighting and vegetation may contribute; this is not proof of an aliasing defect.

The tester observed jagged/shimmering edges while panning at 4K. We would appreciate guidance on the correct TAA RUN/SKIP state, motion-vector/jitter integration, and whether PS5 native captures reflect the post-upscaler output. Full methodology, screenshots, scripts and data are available in the attached report and evidence bundle.

**Draft — verify exact build and settings before submission. No publication yet.**
""")
# save evidence references and hashes, including original names
files=sorted(glob.glob('Grand Theft Auto VI*.jpg'))+sorted(glob.glob('videos/*.webm'))
with open(out/'SHA256SUMS.txt','w') as h:
 for fn in files:
  h.write(hashlib.sha256(open(fn,'rb').read()).hexdigest()+'  '+fn+'\n')
# preserve data and scripts in a compact publication bundle, videos remain separately available
import zipfile
with zipfile.ZipFile(out/'FSR4_ANALYSIS_EVIDENCE.zip','w',zipfile.ZIP_DEFLATED,compresslevel=3) as z:
 for fn in [str(pdf.relative_to(root)),'publication/forest-metrics.json','publication/summary.csv','publication/GITHUB-DRAFT.md','publication/SHA256SUMS.txt','urban-metrics.json','VIDEO-MANIFEST.json','URBAN-FSR4-REPORT-DRAFT.md','videos/TEMPORAL-REPORT-DRAFT.md','videos/motion-metrics.json','videos/view-metrics.json','videos/analyze_motion.py','videos/analyze_views.py','build_report.py']+sorted(glob.glob('Grand Theft Auto VI*.jpg'))+sorted(glob.glob('urban-*.jpg'))+sorted(glob.glob('triple-*.jpg'))+sorted(glob.glob('videos/*-timeline.jpg'))+['videos/hud-fps.png','videos/hud-sheet.png','videos/roof-matched-angle.jpg']:
  z.write(fn,fn)
print('ZIP', (out/'FSR4_ANALYSIS_EVIDENCE.zip').stat().st_size)
# render contact sheet and validate every page has content
from PIL import ImageDraw
contact=Image.new('RGB',(800,1125),'white');draw=ImageDraw.Draw(contact)
for i,p in enumerate(D):
 pix=p.get_pixmap(matrix=fitz.Matrix(.32,.32),alpha=False)
 im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples); x=(i%4)*200;y=(i//4)*375
 contact.paste(im,(x,y+20));draw.text((x+5,y+5),str(i+1),fill='black')
 print('page',i+1,len(p.get_text()),'chars')
contact.save(out/'report-preview.jpg',quality=90)
print('COMPLETE',flush=True)
