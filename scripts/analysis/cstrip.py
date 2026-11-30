# usage: cstrip.py video t0 t1 out.jpg x0,y0,x1,y1 [scale] [cols]  (crop in source px, native fps)
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
v,t0,t1,out=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]),sys.argv[4]
x0,y0,x1,y1=map(int,sys.argv[5].split(",")); sc=float(sys.argv[6]) if len(sys.argv)>6 else 0.5
cols=int(sys.argv[7]) if len(sys.argv)>7 else 6
r=subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",v],capture_output=True,text=True).stdout.strip()
a,b=r.split("/"); fps=float(a)/float(b); w,h=x1-x0,y1-y0
raw=subprocess.run(["ffmpeg","-v","error","-ss",f"{t0:.3f}","-i",v,"-t",f"{t1-t0:.3f}","-vf",f"crop={w}:{h}:{x0}:{y0}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
n=len(raw)//(w*h*3); fr=np.frombuffer(raw[:n*w*h*3],np.uint8).reshape(n,h,w,3)
tw,th=int(w*sc),int(h*sc); rows=(n+cols-1)//cols
S=Image.new("RGB",(cols*tw,rows*th)); d=ImageDraw.Draw(S); F=ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",12)
for i,f in enumerate(fr):
    x,y=(i%cols)*tw,(i//cols)*th; S.paste(Image.fromarray(f).resize((tw,th)),(x,y))
    d.rectangle([x,y,x+64,y+14],fill="black"); d.text((x+2,y+1),f"{t0+i/fps:.3f} f{i}",fill="yellow",font=F)
S.save(out,quality=88); print(out,n)
