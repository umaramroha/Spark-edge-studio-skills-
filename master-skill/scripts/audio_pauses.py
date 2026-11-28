#!/usr/bin/env python3
"""Find real pauses / the speech span in a voiceover.
  audio_pauses.py voice.mp3 [--min 0.10] [--out pauses.json]   -> [[center_sec, length_sec], ...]
Library use: pauses(audio), speech_span(audio) -> (first_voiced_sec, last_voiced_sec)."""
import argparse,json,subprocess,tempfile,wave,os
import numpy as np
def envelope(audio):
    tmp=tempfile.mktemp(suffix='.wav');subprocess.run(['ffmpeg','-v','error','-y','-i',audio,'-ac','1','-ar','8000',tmp],check=True)
    w=wave.open(tmp);x=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float);os.remove(tmp)
    h=80;e=np.array([np.sqrt(np.mean(x[i:i+h]**2)) for i in range(0,len(x)-h,h)])  # 10 ms frames
    e=np.convolve(e,np.ones(3)/3,'same');return e,np.percentile(e,70)*0.18
def pauses(audio,min_len=0.10):
    e,th=envelope(audio);low=e<th;out=[];i=0
    while i<len(low):
        if low[i]:
            j=i
            while j<len(low) and low[j]:j+=1
            if (j-i)/100>=min_len-0.005 and i>5 and j<len(low)-5:out.append([round((i+j)/2/100,2),round((j-i)/100,2)])
            i=j
        else:i+=1
    return out
def speech_span(audio):
    e,th=envelope(audio);v=np.where(e>=th)[0]
    return (float(v[0])/100,float(v[-1])/100) if len(v) else (0.0,len(e)/100)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('audio');a.add_argument('--min',type=float,default=0.10);a.add_argument('--out')
    r=a.parse_args();p=pauses(r.audio,r.min);print(json.dumps(p))
    if r.out:json.dump(p,open(r.out,'w'))

