#!/usr/bin/env python3
"""Construye el cuaderno gratuito (T4) a partir del bundle generado por google-colab-runner."""
import base64, copy, io, json, os, re, shutil, sys, zipfile

SRC = sys.argv[1]            # dist/lighthouse-short-google-colab
OUT = sys.argv[2]            # carpeta de salida
NAME = "faro-gratis"
BUNDLE = f"{NAME}-google-colab"
B = os.path.join(OUT, BUNDLE)
HERE = os.path.dirname(os.path.abspath(__file__))
shutil.rmtree(B, ignore_errors=True); os.makedirs(f"{B}/workflows/draft")

src_jobs = json.load(open(f"{SRC}/jobs.json"))
manifest = json.load(open(f"{SRC}/manifest.json"))
wf = lambda n: json.load(open(f"{SRC}/workflows/draft/{n}.api.json"))
save = lambda n, g: json.dump(g, open(f"{B}/workflows/draft/{n}.api.json", "w"), indent=1)

jobs = []
# Imágenes: FLUX.2 Klein 4B (cabe en la T4)
for s in manifest["shots"]:
    n = f"{s['id']}_still"; save(n, wf(n))
    jobs.append({"id": n, "kind": "still", "shot": s["id"], "route": "still.flux2_4b",
                 "workflow": f"workflows/draft/{n}.api.json", "files": []})

# Narración en español: una toma de voz por frase, sin voz de referencia
VO = {"s01": "Cada noche, durante once años, Mara mantuvo encendida la luz.",
      "s04": "Dentro había una carta. Llevaba su nombre.",
      "s06": "Alguien, allá afuera, también había estado mirando la luz."}
vo_tpl = wf("voiceover")
voice = []
for sid, text in VO.items():
    g = copy.deepcopy(vo_tpl)
    g.pop("2", None); g["1"]["inputs"].pop("audio_prompt", None)
    g["1"]["inputs"].update(text=text, language="Spanish (es)", seed=7)
    g["3"]["inputs"]["filename_prefix"] = f"audio/voz-{sid}"
    n = f"voz_{sid}"; save(n, g)
    jobs.append({"id": n, "kind": "audio", "shot": sid, "route": "audio.voice",
                 "workflow": f"workflows/draft/{n}.api.json", "files": []})
    start = next(s["start_s"] for s in manifest["shots"] if s["id"] == sid)
    voice.append({"job": n, "start_s": start + 0.4, "text": text})

# Música con Stable Audio Open (en lugar de ACE-Step XL, que no cabe en la T4)
g = wf("sfx1")
g["3"]["inputs"]["text"] = "slow cinematic film score, sparse solo piano and warm cello, 70 bpm, melancholic then hopeful, gentle, no vocals"
g["4"]["inputs"]["text"] = "vocals, speech, singing, drums, distortion, low quality, noise"
g["5"]["inputs"]["seconds"] = 32
g["6"]["inputs"]["seed"] = 11
g["8"]["inputs"]["filename_prefix"] = "audio/musica"
save("musica", g)
jobs.append({"id": "musica", "kind": "audio", "shot": None, "route": "audio.music",
             "workflow": "workflows/draft/musica.api.json", "files": []})
for n in ("sfx1", "sfx2"):
    save(n, wf(n))
    jobs.append({"id": n, "kind": "audio", "shot": None, "route": "audio.sfx",
                 "workflow": f"workflows/draft/{n}.api.json", "files": []})

# Modelos que realmente usan estos grafos
allm = json.load(open(f"{SRC}/models.json"))
text = "".join(open(f"{B}/workflows/draft/{f}").read() for f in os.listdir(f"{B}/workflows/draft"))
need = sorted(k for k in allm["files"] if k in text)
models = dict(allm); models["files"] = {k: allm["files"][k] for k in need}
json.dump(models, open(f"{B}/models.json", "w"), indent=1)
gb = sum(models["files"][k].get("bytes") or 0 for k in need) / 1e9

plan = {"v": 1, "manifest_id": NAME, "manifest_tier": "draft", "max_session_minutes": 80, "missing_assets": [],
        "gpu_tiers": src_jobs["gpu_tiers"],
        "tiers": {"draft": {"min_vram_gb": 12, "jobs": jobs, "models": need,
                            "notes": ["versión gratuita: imágenes + voz + música + efectos; el video se monta con ffmpeg"],
                            "estimate": {"download_gb": round(gb, 1)}}}}
json.dump(plan, open(f"{B}/jobs.json", "w"), indent=1)

lock = json.load(open(f"{SRC}/nodes.lock.json"))
lock["packs"] = {u: c for u, c in lock["packs"].items() if "ChatterBox" in u}
json.dump(lock, open(f"{B}/nodes.lock.json", "w"), indent=1)

asm = {"total_s": 30.0, "final_name": "faro-gratis.mp4", "music_job": "musica", "music_volume": 0.28,
       "shots": [{"id": s["id"], "still_job": f"{s['id']}_still", "duration_s": s["duration_s"], "camera": s["camera"]}
                 for s in manifest["shots"]],
       "voice": voice,
       "sfx": [{"job": "sfx1", "start_s": 10.5, "volume": 0.5}, {"job": "sfx2", "start_s": 25.5, "volume": 0.45}]}
json.dump(asm, open(f"{B}/assembly_plan.json", "w"), indent=1, ensure_ascii=False)
for f in ("runner.py", "comfy_client.py"): shutil.copy2(f"{SRC}/{f}", B)
shutil.copy2(f"{HERE}/assemble_free.py", B)
json.dump(manifest, open(f"{B}/manifest.json", "w"), indent=1, ensure_ascii=False)

# Cuaderno: se parte del generado y se cambian portada, ajustes, payload y celdas finales
nb = json.load(open(f"{SRC}/lighthouse-short.ipynb"))
buf = io.BytesIO()
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for root, _, files in os.walk(B):
        for f in files:
            p = os.path.join(root, f); z.write(p, os.path.relpath(p, B))
payload = base64.b64encode(buf.getvalue()).decode()
src = lambda c: "".join(c["source"])
setsrc = lambda c, s: c.__setitem__("source", s.splitlines(keepends=True))
cells = nb["cells"]

setsrc(cells[0], f"""# Faro — versión gratuita (GPU T4)

Corto de 30 s: una farera encuentra un mensaje en una botella. Hecho con **open-higgsfield-skills**.

Esta versión cabe en la **T4 gratuita** de Colab. Genera 6 imágenes (FLUX.2 Klein 4B), la narración en español
(Chatterbox), la música y los efectos de sonido (Stable Audio Open). Después las monta en un video con
movimiento de cámara, fundidos y subtítulos usando ffmpeg. No genera video con IA (LTX-2.5 no cabe en la T4).

**Cómo usarlo**
1. *Entorno de ejecución → Cambiar tipo de entorno de ejecución → T4 GPU*.
2. Guarda tu token de Hugging Face como secreto `HF_TOKEN` (icono 🔑, activa *Acceso del notebook*).
3. *Entorno de ejecución → Ejecutar todas* y autoriza Google Drive.
4. Espera unos 30–45 min con la pestaña abierta. El video aparece en **Mi unidad → faro-gratis**.

Descarga de modelos: unos {gb:.0f} GB más la voz de Chatterbox. Revisa las licencias de cada modelo en `models.json`
(Stable Audio Open usa la Stability AI Community License).
""")
c1 = src(cells[1]).replace('BUNDLE = "lighthouse-short-google-colab"', f'BUNDLE = "{BUNDLE}"')
c1 = re.sub(r'TIER = "auto".*\n', 'TIER = "draft"\n', c1)
c1 = re.sub(r"MAX_SESSION_MINUTES = \d+", "MAX_SESSION_MINUTES = 150", c1)
c1 = re.sub(r"IDLE_MINUTES = \d+", "IDLE_MINUTES = 60", c1)
c1 = c1.replace('OUTPUT = "drive"', 'OUTPUT = "zip"')
c1 = c1.replace('MODE = "package"  #@param ["package", "orchestrate"]', 'MODE = "package"')
c1 = re.sub(r'TUNNEL = .*\n', 'TUNNEL = "none"\n', c1)
c1 = re.sub(r"#@markdown `package`.*\n", "", c1)
setsrc(cells[1], c1)
c2 = re.sub(r'PAYLOAD = "[^"]+"', f'PAYLOAD = "{payload}"', src(cells[2]))
c2 = c2.replace("lighthouse-short-google-colab-assets.zip", f"{BUNDLE}-assets.zip")
setsrc(cells[2], c2)
assert payload in c2
# celda 8 (túnel) ya no hace falta
cells.pop(8)
setsrc(cells[8], f"""#@title 8. Generar imágenes, voz, música y efectos; luego montar el video
RUNNER_ACTIVE = True
try:
    rc = subprocess.run(["python", f"{{ROOT}}/{{BUNDLE}}/runner.py", "--tier", "draft", "--out", f"{{ROOT}}/{{BUNDLE}}/outputs",
                         "--max-minutes", str(max(1, MAX_SESSION_MINUTES - (time.time() - SESSION_T0) / 60 - 8))]).returncode
    print("runner exit", rc, "(0 = todo listo, 4 = algún trabajo falló; el montaje sigue con lo que haya)")
    FINAL = f"{{ROOT}}/{{BUNDLE}}/outputs/final"
    ra = subprocess.run(["python", f"{{ROOT}}/{{BUNDLE}}/assemble_free.py", "--out", f"{{ROOT}}/{{BUNDLE}}/outputs", "--final", FINAL]).returncode
    print("montaje exit", ra)
    if os.path.isdir("/content/drive/MyDrive"):
        dst = "/content/drive/MyDrive/faro-gratis"; os.makedirs(dst, exist_ok=True)
        for f in ["faro-gratis.mp4", "subtitulos.srt"]:
            if os.path.isfile(f"{{FINAL}}/{{f}}"): shutil.copy2(f"{{FINAL}}/{{f}}", dst); print("en Drive:", f"Mi unidad/faro-gratis/{{f}}")
        out = f"{{ROOT}}/{{BUNDLE}}/outputs"
        for jid, js in json.load(open(f"{{out}}/state.json"))["jobs"].items():
            for f in js.get("files", []):
                if f.lower().endswith((".png", ".jpg")): shutil.copy2(f"{{out}}/{{f}}", f"{{dst}}/{{jid}}.png")
finally:
    RUNNER_ACTIVE = False
if os.path.isfile(f"{{ROOT}}/{{BUNDLE}}/outputs/final/faro-gratis.mp4"):
    from IPython.display import Video, display
    display(Video(f"{{ROOT}}/{{BUNDLE}}/outputs/final/faro-gratis.mp4", embed=True, width=640))
""")
setsrc(cells[9], """#@title 9. Guardar todo en un zip (Drive o descarga)
z = collect()
if z and OUTPUT == "zip":
    from google.colab import files; files.download(z)
print("salidas:", z)
""")
setsrc(cells[10], """#@title 10. Apagar el entorno (libera la GPU)
#@markdown No se apaga sola: así el video no se pierde si la página se desconecta.
#@markdown Cuando lo tengas descargado, cambia APAGAR a True y ejecuta esta celda.
APAGAR = False  #@param {type:"boolean"}
if APAGAR:
    from google.colab import runtime; runtime.unassign()
else:
    print("Entorno activo; el vigilante lo libera tras 60 min sin uso.")
""")
for c in cells[1:10]:
    c.setdefault("metadata", {})
nb.setdefault("metadata", {}).setdefault("colab", {})["name"] = f"{NAME}.ipynb"
nb["metadata"].setdefault("accelerator", "GPU")
nb["metadata"]["colab"]["gpuType"] = "T4"
json.dump(nb, open(os.path.join(OUT, f"{NAME}.ipynb"), "w"), indent=1, ensure_ascii=False)
print("ok", len(jobs), "jobs,", f"{gb:.1f} GB modelos:", need)
