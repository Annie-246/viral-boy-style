# usage: zoom_drift.py <video> t0 t1  -> cumulative digital-zoom scale inside talking-head shots (noisy with overlays)
# cumulative scale within shots: ECC between frames i and i+step (background mask: top 40% minus center person column), reset at cuts
import sys, subprocess, numpy as np, cv2
v,t0,t1=sys.argv[1],float(sys.argv[2]),float(sys.argv[3]); step=3
w,h=180,320
raw=subprocess.run(["ffmpeg","-v","error","-ss",str(t0),"-i",v,"-t",str(t1-t0),"-vf",f"scale={w}:{h}","-f","rawvideo","-pix_fmt","gray","-"],capture_output=True).stdout
F=np.frombuffer(raw,np.uint8).reshape(-1,h,w).astype(np.float32)
r=subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_entries","stream=r_frame_rate","-of","csv=p=0",v],capture_output=True,text=True).stdout.strip(); a,b=r.split("/"); fps=float(a)/float(b)
mask=np.zeros((h,w),np.uint8); mask[:int(h*.45)]=255; mask[int(h*.72):]=255; mask[:int(h*.45),int(w*.3):int(w*.7)]=0
cum=1.0; line=[]
for i in range(0,len(F)-step,step):
    d=np.abs(F[i+step]-F[i]).mean()
    if d>18: line.append(f"| CUT@{t0+(i+step)/fps:.2f}"); cum=1.0; continue
    M=np.eye(2,3,dtype=np.float32)
    try:
        _,M=cv2.findTransformECC(F[i],F[i+step],M,cv2.MOTION_AFFINE,(3,50,1e-5),mask,3)
        s=float(np.sqrt(abs(np.linalg.det(M[:,:2])))); cum*=s
    except cv2.error: pass
    if (i//step)%4==3: line.append(f"{t0+(i+step)/fps:.1f}:{cum:.3f}")
print(" ".join(line))
