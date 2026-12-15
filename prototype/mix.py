"""Mixes narration clips and the theme music onto the rendered video.
  python3 mix.py metrics.json timings.json clips_dir music.mp3 video.mp4 out.mp4"""
import sys, json, subprocess
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import show

M, timings = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
clips, music, video, out = sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6]
s = show.Show(M, timings)
keys = [k for k, *_ in show.SCENES]
total = sum(s.dur)
narrated = [k for k in keys if k in timings]

inputs, filt, labels = ["-i", video], [], []
for n, k in enumerate(narrated):
    i = keys.index(k)
    inputs += ["-i", f"{clips}/line_{n:02d}.wav"]
    ms = int((s.start[i] + show.LEAD) * 1000)
    filt.append(f"[{n + 1}:a]aresample=48000,aformat=channel_layouts=stereo,adelay={ms}|{ms}[v{n}]")
    labels.append(f"[v{n}]")
filt.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0,apad=whole_dur={total:.2f},loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000[voice]")

intro_end = s.start[1] + show.LEAD                    # first spoken line
close_i = keys.index("close"); close_voice_end = s.start[close_i] + show.LEAD + timings["close"]
m = len(narrated) + 1
inputs += ["-i", music, "-i", music]
# intro: full level under the open, duck as the anchor starts, fade out
filt.append(f"[{m}:a]atrim=0:{intro_end + 5:.2f},aresample=48000,"
            f"volume='if(lt(t,{intro_end - 0.6:.2f}),1,if(lt(t,{intro_end + 0.4:.2f}),1-0.8*(t-{intro_end - 0.6:.2f}),0.2))':eval=frame,"
            f"afade=t=out:st={intro_end + 2.5:.2f}:d=2.5[mi]")
# outro: the track's natural ending, under the close line, then up to full
seg = 12.5; start = total - seg
filt.append(f"[{m + 1}:a]atrim=40:{40 + seg},asetpts=PTS-STARTPTS,aresample=48000,"
            f"volume='if(lt(t,{close_voice_end - start + 0.3:.2f}),0.2,min(1,0.2+0.8*(t-{close_voice_end - start + 0.3:.2f})))':eval=frame,"
            f"afade=t=in:d=1.5,adelay={int(start * 1000)}|{int(start * 1000)}[mo]")
filt.append(f"[voice][mi][mo]amix=inputs=3:normalize=0:duration=first,alimiter=limit=0.95[a]")
cmd = ["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[a]",
       "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-t", f"{total:.2f}", out]
subprocess.run(cmd, check=True)
print("mixed", out, round(total, 1), "s")
