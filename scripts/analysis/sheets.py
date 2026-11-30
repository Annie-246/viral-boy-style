# usage: sheets.py <video_dir> <out_dir> <id>  -> 4fps frames + 2fps contact sheets (12 tiles = 6 s) for <id>.mp4
import sys, os, glob, subprocess
from PIL import Image, ImageDraw, ImageFont
VID, OUT, i = sys.argv[1], sys.argv[2], sys.argv[3]
FONT = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 18)
d = f"{OUT}/v{i}/frames"; os.makedirs(d, exist_ok=True)
if not glob.glob(f"{d}/f_*.jpg"):
    subprocess.run(["ffmpeg","-v","error","-i",f"{VID}/{i}.mp4","-vf","fps=4,scale=360:640","-q:v","4",f"{d}/f_%05d.jpg"])
files = sorted(glob.glob(f"{d}/f_*.jpg")); pick = files[::2]; tw, th = 240, 427
for s in range(0, len(pick), 12):
    sheet = Image.new("RGB", (4*tw, 3*th)); dr = ImageDraw.Draw(sheet)
    for k, f in enumerate(pick[s:s+12]):
        t = files.index(f)/4; x, y = (k%4)*tw, (k//4)*th
        sheet.paste(Image.open(f).resize((tw, th)), (x, y))
        dr.rectangle([x, y, x+70, y+24], fill="black"); dr.text((x+4, y+2), f"{t:5.2f}", fill="yellow", font=FONT)
    sheet.save(f"{OUT}/v{i}/sheet_{s//12:02d}.jpg", quality=82)
print(i, len(files))
