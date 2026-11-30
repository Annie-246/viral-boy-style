# usage: audio_stats.py <demucs_dir_with_vocals.wav+no_vocals.wav>  -> bed level vs voice, tempo, per-second level, strong SFX onsets
import sys, numpy as np, librosa, warnings; warnings.filterwarnings("ignore")
d=sys.argv[1]
nv,sr=librosa.load(f"{d}/no_vocals.wav",sr=22050,mono=True); vo,_=librosa.load(f"{d}/vocals.wav",sr=22050,mono=True)
hop=512
def db(x): return 20*np.log10(np.maximum(x,1e-6))
rn=librosa.feature.rms(y=nv,hop_length=hop)[0]; rv=librosa.feature.rms(y=vo,hop_length=hop)[0]
t=librosa.frames_to_time(np.arange(len(rn)),sr=sr,hop_length=hop)
sp=rv>np.percentile(rv,60)
print("voice median dB %.1f | non-vocal median dB %.1f (during speech) -> bed is %.1f dB under voice"%(np.median(db(rv[sp])),np.median(db(rn[sp])),np.median(db(rv[sp]))-np.median(db(rn[sp]))))
tempo,beats=librosa.beat.beat_track(y=nv,sr=sr,hop_length=hop); print("tempo est",np.round(tempo,1),"beats",len(beats))
# per-second non-vocal level
sec=[np.mean(db(rn[(t>=s)&(t<s+1)])) for s in range(int(t[-1])+1)]
print("nonvocal dB per s:"," ".join(f"{x:.0f}" for x in sec))
# onsets on non-vocal
oenv=librosa.onset.onset_strength(y=nv,sr=sr,hop_length=hop)
on=librosa.onset.onset_detect(onset_envelope=oenv,sr=sr,hop_length=hop,backtrack=False,delta=0.25)
cent=librosa.feature.spectral_centroid(y=nv,sr=sr,hop_length=hop)[0]
thr=np.percentile(oenv,97)
ev=[]
for o in on:
    if oenv[o]<thr: continue
    # loudness jump relative to 0.3 s before
    pre=db(rn[max(0,o-14):max(1,o-2)]).mean(); peak=db(rn[o:o+6]).max()
    # duration: frames until level falls back within 3 dB of pre
    k=o
    while k<len(rn)-1 and db(rn[k])>pre+3 and k-o<120: k+=1
    ev.append((t[o],oenv[o],peak-pre,cent[o:o+4].mean(),(k-o)*hop/sr))
print("strong non-vocal onsets: time | jump dB | centroid Hz | dur s")
for e in ev: print(f"{e[0]:6.2f} | {e[2]:5.1f} | {e[3]:6.0f} | {e[4]:.2f}")
