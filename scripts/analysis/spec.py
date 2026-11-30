# usage: spec.py <demucs_dir> <out.png> "t1,t2,..."  -> mel spectrogram of music/SFX stem with green event markers
# spectrogram of non-vocal stem, rows of 15 s, 40 px/s, with second ticks and marked times
import sys, numpy as np, librosa, warnings; warnings.filterwarnings("ignore")
from PIL import Image, ImageDraw, ImageFont
d,out=sys.argv[1],sys.argv[2]; marks=[float(x) for x in sys.argv[3].split(",")] if len(sys.argv)>3 and sys.argv[3] else []
y,sr=librosa.load(f"{d}/no_vocals.wav",sr=22050,mono=True)
hop=int(sr/40); S=librosa.feature.melspectrogram(y=y,sr=sr,hop_length=hop,n_mels=96,fmax=11000); D=librosa.power_to_db(S,ref=np.max)
img=np.clip((D+80)/80,0,1)[::-1]; img=(img*255).astype(np.uint8)
row=15*40; n=(img.shape[1]+row-1)//row; H=96+16
canvas=Image.new("RGB",(row,n*H),"black"); dr=ImageDraw.Draw(canvas); F=ImageFont.truetype("C:/Windows/Fonts/arial.ttf",11)
import matplotlib.cm as cm
col=(cm.magma(img/255.)[:,:,:3]*255).astype(np.uint8)
for r in range(n):
    seg=col[:,r*row:(r+1)*row]; canvas.paste(Image.fromarray(seg),(0,r*H+16))
    for s in range(16):
        x=s*40; dr.line([x,r*H+12,x,r*H+16],fill="white"); dr.text((x+1,r*H),f"{r*15+s}",fill="white",font=F)
    for m in marks:
        if r*15<=m<(r+1)*15:
            x=int((m-r*15)*40); dr.line([x,r*H+16,x,r*H+H],fill=(0,255,0))
canvas.save(out); print(out,canvas.size)
