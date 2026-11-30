# usage: strip.py video t0 t1 out.jpg [tile_w] [step]
import sys, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFont
v, t0, t1, out = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
tw = int(sys.argv[5]) if len(sys.argv) > 5 else 180
step = int(sys.argv[6]) if len(sys.argv) > 6 else 1
th = tw * 16 // 9
r = subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",v],capture_output=True,text=True).stdout.strip()
a,b = r.split("/"); fps = float(a)/float(b)
raw = subprocess.run(["ffmpeg","-v","error","-ss",f"{t0:.3f}","-i",v,"-t",f"{t1-t0:.3f}","-vf",f"scale={tw}:{th}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
n = len(raw)//(tw*th*3); fr = np.frombuffer(raw[:n*tw*th*3],np.uint8).reshape(n,th,tw,3)[::step]
cols = min(len(fr), 10); rows = (len(fr)+cols-1)//cols
S = Image.new("RGB",(cols*tw,rows*th)); d = ImageDraw.Draw(S); F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf",13)
for i,f in enumerate(fr):
    x,y=(i%cols)*tw,(i//cols)*th; S.paste(Image.fromarray(f),(x,y))
    t = t0 + i*step/fps; d.rectangle([x,y,x+78,y+15],fill="black"); d.text((x+2,y+1),f"{t:.3f} #{round(t*fps)}",fill="yellow",font=F)
S.save(out,quality=85); print(out, n, "frames @", round(fps,3))
