#!/usr/bin/env python3
"""Make a contact sheet of frames to eyeball before delivering. Usage: qa_frames.py video.mp4 out.png t1 t2 t3 ..."""
import subprocess,sys,tempfile,os
from PIL import Image
v,out=sys.argv[1:3];ts=sys.argv[3:];d=tempfile.mkdtemp();ims=[]
for t in ts:
    f=os.path.join(d,t+'.png');subprocess.run(['ffmpeg','-v','error','-y','-ss',t,'-i',v,'-frames:v','1','-vf','scale=300:-1',f],check=True);ims.append(Image.open(f))
w,h=ims[0].size;cols=5;rows=(len(ims)+cols-1)//cols;s=Image.new('RGB',(w*cols,h*rows))
for i,im in enumerate(ims):s.paste(im,((i%cols)*w,(i//cols)*h))
s.save(out);print(out)

