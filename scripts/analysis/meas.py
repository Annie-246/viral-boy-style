# usage: meas.py <video> <out.json>  -> prints hard cuts + flash (luma jump) times
# per-frame stats: luma mean, diff vs prev; prints flash candidates and hard cuts
import sys, subprocess, numpy as np, json
v, out = sys.argv[1], sys.argv[2]
w,h=90,160
r = subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",v],capture_output=True,text=True).stdout.strip()
a,b=r.split("/"); fps=float(a)/float(b)
raw = subprocess.run(["ffmpeg","-v","error","-i",v,"-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True).stdout
F = np.frombuffer(raw,np.uint8).reshape(-1,h,w,3).astype(np.float32)
Y = F.mean(axis=3)
lum = Y.mean(axis=(1,2)); diff = np.r_[0, np.abs(Y[1:]-Y[:-1]).mean(axis=(1,2))]
sat = (F.max(3)-F.min(3)).mean(axis=(1,2))
json.dump({"fps":fps,"lum":lum.round(1).tolist(),"diff":diff.round(1).tolist(),"sat":sat.round(1).tolist()},open(out,"w"))
# cuts: diff > 3x local median and >12
med = np.array([np.median(diff[max(0,i-12):i+12]) for i in range(len(diff))])
cuts = [i for i in range(1,len(diff)) if diff[i]>max(12,3*med[i])]
print("fps",round(fps,3),"frames",len(lum))
print("cuts:", " ".join(f"{i/fps:.2f}" for i in cuts))
fl = [i for i in range(1,len(lum)-1) if lum[i]-lum[i-1]>15]
print("lum jumps(+15):", " ".join(f"{i/fps:.2f}(+{lum[i]-lum[i-1]:.0f})" for i in fl))
