#!/usr/bin/env python3
"""Render the HTML reel deterministically to MP4 (1080x1920, 30fps) with the voiceover audio.
Usage: render_reel.py page.html voice.mp3 out.mp4   (page.html must NOT embed audio; it must expose draw(t), T, D, cv)
RUN DETACHED:  setsid nohup python3 render_reel.py ... > render.log 2>&1 < /dev/null &   then poll render.log for DONE.
(A plain background job dies when the tool call returns.)"""
import base64,subprocess,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright
page,audio,out=sys.argv[1:4];FPS=30
D=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',audio]))
N=int(D*FPS)+1
ff=subprocess.Popen(['ffmpeg','-y','-v','error','-f','image2pipe','-framerate',str(FPS),'-c:v','mjpeg','-i','-','-i',audio,'-map','0:v','-map','1:a','-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-r',str(FPS),'-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
with sync_playwright() as p:
    b=p.chromium.launch(args=['--no-sandbox']);pg=b.new_page(viewport={'width':600,'height':900})
    pg.on('pageerror',lambda e:print('PAGEERR',e,flush=True))
    pg.goto(Path(page).resolve().as_uri());pg.wait_for_timeout(1500);pg.evaluate("D=%f;playing=false"%D);t0=time.time()
    for n in range(N):
        d=pg.evaluate("(t)=>{T=t;draw(t);return cv.toDataURL('image/jpeg',0.93).split(',')[1]}",n/FPS)
        ff.stdin.write(base64.b64decode(d))
        if n%150==0:print(n,N,round(time.time()-t0),flush=True)
    b.close()
ff.stdin.close();ff.wait();print('DONE',flush=True)

