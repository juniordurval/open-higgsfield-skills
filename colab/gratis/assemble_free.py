#!/usr/bin/env python3
"""Monta el corto final sin GPU: imágenes con movimiento de cámara (Ken Burns), fundidos,
narración, música, efectos de sonido y subtítulos. Solo usa la biblioteca estándar y ffmpeg.

  python assemble_free.py --out outputs --final outputs/final
"""
import argparse, json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 24
XF = 0.5  # duración de cada fundido


def run(cmd):
    print("$", " ".join(cmd[:6]), "..." if len(cmd) > 6 else "", flush=True)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:]); raise RuntimeError(f"ffmpeg falló (código {r.returncode})")


def dur(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", f],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def motion(camera, frames):
    n = max(frames - 1, 1)
    cx, cy = "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    c = (camera or "").lower()
    if "push" in c:
        return f"1+0.15*on/{n}", cx, cy
    if "drift" in c or "handheld" in c:
        return "1.12", f"{cx}+iw*0.015*sin(on/11)", f"{cy}+ih*0.012*sin(on/17+1)"
    if "crane" in c or "up" in c:
        return "1.15", cx, f"(ih-ih/zoom)*(1-on/{n})"
    return f"1+0.05*on/{n}", cx, cy  # fijo: acercamiento muy lento


def srt_time(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--out", required=True, help="carpeta outputs del runner (con state.json)")
    p.add_argument("--final", required=True)
    a = p.parse_args()
    plan = json.load(open(os.path.join(HERE, "assembly_plan.json")))
    global W, H
    W, H = plan.get("w", 1920), plan.get("h", 1080)
    state = json.load(open(os.path.join(a.out, "state.json")))
    os.makedirs(a.final, exist_ok=True)

    def file_of(job, exts):
        js = state["jobs"].get(job) or {}
        if js.get("status") != "done":
            return None
        for f in js.get("files", []):
            if f.lower().endswith(exts):
                return os.path.join(a.out, f)
        return None

    shots = plan["shots"]
    total = plan["total_s"]
    # 1) un clip por toma
    clips, last_still = [], None
    for i, s in enumerate(shots):
        still = file_of(s["still_job"], (".png", ".jpg", ".jpeg", ".webp")) or last_still
        if not still:
            print(f"aviso: {s['id']} no tiene imagen; se usa negro")
        last_still = still or last_still
        length = s["duration_s"] + (XF if i < len(shots) - 1 else 0)
        frames = round(length * FPS)
        z, x, y = motion(s["camera"], frames)
        out = os.path.join(a.final, f"{s['id']}.mp4")
        if still:
            vf = (f"scale={W*4//3}:{H*4//3}:flags=lanczos,zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS},"
                  f"format=yuv420p")
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", still, "-vf", vf, "-frames:v", str(frames),
                 "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", out])
        else:
            run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}",
                 "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", out])
        clips.append((out, length))

    # 2) subtítulos a partir de la narración real
    cues, voice = [], []
    for v in plan["voice"]:
        f = file_of(v["job"], (".mp3", ".wav", ".flac", ".ogg"))
        if not f:
            print(f"aviso: falta la voz {v['job']}"); continue
        d = dur(f); start = v["start_s"]
        nxt = [w["start_s"] for w in plan["voice"] if w["start_s"] > start]
        limit = (min(nxt) - 0.15 if nxt else total) - start  # una frase no pisa a la siguiente
        d = min(d, limit)
        voice.append((f, start, d)); cues.append((start, min(start + d + 0.2, start + limit, total), v["text"]))
    for c in plan.get("texts", []):
        cues.append((c["start"], c["end"], "{\\an8}" + c["text"]))
    cues.sort()
    srt = os.path.join(a.final, "subtitulos.srt")
    with open(srt, "w", encoding="utf-8") as fh:
        for k, (t0, t1, txt) in enumerate(cues, 1):
            fh.write(f"{k}\n{srt_time(t0)} --> {srt_time(t1)}\n{txt}\n\n")

    # 3) video: fundidos encadenados + subtítulos quemados
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for c, _ in clips:
        cmd += ["-i", c]
    fc, prev, off = [], "[0:v]", 0.0
    for i in range(1, len(clips)):
        off += clips[i - 1][1] - XF
        lab = f"[v{i}]"
        fc.append(f"{prev}[{i}:v]xfade=transition=fade:duration={XF}:offset={off:.3f}{lab}")
        prev = lab
    style = plan.get("sub_style", "FontName=DejaVu Sans,FontSize=20,Outline=2,Shadow=0,MarginV=40")
    fc.append(f"{prev}subtitles={srt}:force_style='{style}',fade=t=in:st=0:d=0.8,fade=t=out:st={total - 1.2}:d=1.2[vout]"
              if cues else f"{prev}fade=t=in:st=0:d=0.8,fade=t=out:st={total - 1.2}:d=1.2[vout]")
    silent = os.path.join(a.final, "video_sin_audio.mp4")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "[vout]", "-t", str(total), "-c:v", "libx264",
               "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", silent])

    # 4) audio: música de fondo + voz + efectos, todo alineado a la línea de tiempo
    tracks = []  # (archivo, inicio, volumen, fade-out, duración máxima)
    m = file_of(plan["music_job"], (".mp3", ".wav", ".flac", ".ogg"))
    if m: tracks.append((m, 0.0, plan.get("music_volume", 0.28), True, total))
    for f, start, d in voice: tracks.append((f, start, 1.0, False, d))
    for s in plan["sfx"]:
        f = file_of(s["job"], (".mp3", ".wav", ".flac", ".ogg"))
        if f: tracks.append((f, s["start_s"], s.get("volume", 0.5), False, min(6.0, total - s["start_s"])))
    final = os.path.join(a.final, plan["final_name"])
    if not tracks:
        os.replace(silent, final); print("aviso: sin audio"); return 0
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", silent]
    for f, *_ in tracks:
        cmd += ["-i", f]
    fc = []
    for k, (f, start, vol, fade, maxd) in enumerate(tracks, 1):
        ms = int(start * 1000)
        chain = f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{min(maxd, total - start):.3f},"
        if fade: chain += f"afade=t=out:st={total - 2.5:.3f}:d=2.5,"
        chain += f"volume={vol},adelay={ms}|{ms},apad=whole_dur={total}[a{k}]"
        fc.append(chain)
    n = len(tracks)
    fc.append("".join(f"[a{k}]" for k in range(1, n + 1)) + f"amix=inputs={n}:duration=longest:dropout_transition=0,"
              f"volume={n},alimiter=limit=0.95,atrim=0:{total}[aout]")
    run(cmd + ["-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", "-c:a", "aac",
               "-b:a", "192k", "-shortest", "-movflags", "+faststart", final])
    print("VIDEO LISTO:", final, f"({dur(final):.1f} s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
