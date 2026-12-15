"""Lays narration and theme music under the rendered OpsCast food briefing.
  python3 mix.py metrics.json timings.json clips_dir music.mp3 video.mp4 out.mp4"""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import show

M, tm = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
clips, music, video, out = sys.argv[3:7]
s = show.Show(M, tm); keys = [k for k, *_ in show.SCENES]; total = sum(s.dur)
narrated = [k for k in keys if k in tm]
inputs, filt, labels = ["-i", video], [], []
for n, k in enumerate(narrated):
    ms = int((s.start[keys.index(k)] + show.LEAD) * 1000)
    inputs += ["-i", f"{clips}/line_{n:02d}.wav"]
    filt.append(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{n}]"); labels.append(f"[v{n}]")
filt.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total:.2f},loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[voice]")
first = s.start[1] + show.LEAD
ci = keys.index("close"); close_end = s.start[ci] + show.LEAD + tm["close"]
m = len(narrated) + 1
inputs += ["-i", music, "-i", music]
filt.append(f"[{m}:a]atrim=0:{first + 5:.2f},aresample=48000,"
            f"volume='if(lt(t,{first - 0.6:.2f}),1,if(lt(t,{first + 0.4:.2f}),1-0.8*(t-{first - 0.6:.2f}),0.2))':eval=frame,afade=t=out:st={first + 2.5:.2f}:d=2.5[mi]")
seg = 12.5; start = total - seg
filt.append(f"[{m + 1}:a]atrim=40:{40 + seg},asetpts=PTS-STARTPTS,aresample=48000,"
            f"volume='if(lt(t,{close_end - start + 0.3:.2f}),0.2,min(1,0.2+0.8*(t-{close_end - start + 0.3:.2f})))':eval=frame,"
            f"afade=t=in:d=1.5,adelay={int(start * 1000)}|{int(start * 1000)}[mo]")
filt.append("[voice][mi][mo]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95[a]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[a]", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.2f}", out], check=True)
print("mixed", out, round(total, 1), "s")
