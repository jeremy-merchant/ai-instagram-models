#!/usr/bin/env python3
"""Defreeze + RIFE 2x for short phone-style clips (method from @aiastraxx post: RIFE v4.6 + FFmpeg, replace only stalled frames, keep colors)."""
import subprocess, sys, os, statistics, shutil, glob
RIFE = os.path.expanduser("~/tools/rife/rife-ncnn-vulkan-20221029-macos")
BIN = os.path.join(RIFE, "rife-ncnn-vulkan"); MODEL = os.path.join(RIFE, "rife-v4.6")

def run(cmd): subprocess.run(cmd, check=True, capture_output=True)

def diffs_of(frames):
    from PIL import Image
    prev=None; ds=[]
    for f in frames:
        im = Image.open(f).convert("L").resize((180,320))
        px = im.tobytes()
        if prev is not None: ds.append(sum(abs(a-b) for a,b in zip(px[::5],prev[::5]))/len(px[::5]))
        prev=px
    return ds

def main(src, dst, work):
    shutil.rmtree(work, ignore_errors=True); os.makedirs(f"{work}/in"); os.makedirs(f"{work}/x2")
    run(["ffmpeg","-v","error","-i",src,"-fps_mode","passthrough",f"{work}/in/%05d.png"])
    frames = sorted(glob.glob(f"{work}/in/*.png")); n=len(frames)
    ds = diffs_of(frames); med = statistics.median(ds)
    stalled = [i+1 for i,d in enumerate(ds) if d < 0.35*med]   # frame index i+1 repeats frame i
    # group interior runs (skip first 8 and last 6 frames: natural holds)
    runs=[]; 
    for k in stalled:
        if k < 8 or k > n-7: continue
        if runs and k == runs[-1][-1]+1: runs[-1].append(k)
        else: runs.append([k])
    fixed=0
    for r in runs:
        a = r[0]-1; b = r[-1]+1          # good anchors
        span = b - a
        for k in r:
            t = (k - a)/span
            tmp = f"{work}/tmp.png"
            run([BIN,"-0",frames[a],"-1",frames[b],"-o",tmp,"-m",MODEL,"-s",f"{t:.4f}"])
            shutil.move(tmp, frames[k]); fixed+=1
    run([BIN,"-i",f"{work}/in","-o",f"{work}/x2","-m",MODEL,"-n",str(n*2)])
    run(["ffmpeg","-v","error","-y","-framerate","48","-i",f"{work}/x2/%08d.png","-i",src,"-map","0:v","-map","1:a?","-c:v","libx264","-preset","slow","-crf","17","-pix_fmt","yuv420p","-c:a","copy","-shortest","-movflags","+faststart",dst])
    print(f"{os.path.basename(src)}: frames={n} median_diff={med:.2f} stalled_runs={[ (r[0],r[-1]) for r in runs]} replaced={fixed} -> {dst}")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])

