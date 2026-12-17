#!/usr/bin/env python3
"""Detrás del Uniforme, cap. 1 «5:30 a. m.» — animación ilustrada vertical para la T4 gratuita."""
import base64, copy, io, json, os, re, shutil, sys, zipfile

SRC = sys.argv[1]; OUT = sys.argv[2]
NAME = "cocina-cap1"; BUNDLE = f"{NAME}-google-colab"; B = os.path.join(OUT, BUNDLE)
HERE = os.path.dirname(os.path.abspath(__file__))
shutil.rmtree(B, ignore_errors=True); os.makedirs(f"{B}/workflows/draft")
src_jobs = json.load(open(f"{SRC}/jobs.json"))
wf = lambda n: json.load(open(f"{SRC}/workflows/draft/{n}.api.json"))
save = lambda n, g: json.dump(g, open(f"{B}/workflows/draft/{n}.api.json", "w"), indent=1)

STYLE = ("3D animated feature film style, soft global illumination, warm cinematic colour grade, "
         "stylized friendly characters with large expressive eyes, highly detailed, vertical composition. ")
ROSA = ("Doña Rosa, a cheerful plump Bolivian woman cook in her fifties, round face, warm brown skin, dark hair in a bun "
        "under a white hairnet, forest-green chef jacket with orange trim, white apron")
SHOTS = [  # id, dur, camera, prompt
    ("s01", 6.0, "push-in", "Extreme close-up of a woman's hands lighting a gas stove in a dark industrial kitchen before dawn, "
     "a ring of blue flame glowing, steel pots in soft shadow, a wall clock reading 5:30"),
    ("s02", 7.0, "static", f"Wide shot of a clean stainless-steel hospital kitchen as the ceiling lights switch on, {ROSA} "
     "entering through a swinging door while tying her apron, early blue morning light in the windows"),
    ("s03", 8.0, "push-in", f"Medium portrait of {ROSA}, smiling warmly at the camera, steam rising behind her, big pots on the stove"),
    ("s04", 7.0, "drift", "Close-up of hands chopping fresh carrots, zucchini and potatoes on a white cutting board, "
     "a sharp knife, colourful vegetables, flour dust in warm light"),
    ("s05", 7.0, "static", f"Busy hospital kitchen team of four friendly cooks in green jackets with orange trim stirring huge "
     f"steaming pots, {ROSA} in the centre laughing, golden steam"),
    ("s06", 7.0, "crane up", "Long stainless table with rows of meal trays with covered plates, small coloured diet labels, "
     "bread rolls and fruit, neat and appetising, overhead warm lights"),
    ("s07", 8.0, "drift", "A loaded meal-tray cart rolling down a bright clean hospital corridor at sunrise, "
     "green and orange stripes painted on the walls, long soft shadows, hopeful mood"),
    ("s08", 9.0, "push-in", f"{ROSA} waving goodbye to the camera with a big smile in the hospital kitchen, "
     "a small Christmas garland on the shelf, warm light"),
]
VO = {  # narración en primera persona de Doña Rosa
    "s01": "Son las cinco y media de la mañana. El hospital todavía duerme.",
    "s02": "Pero aquí, en la cocina, el turno ya empezó.",
    "s03": "Me llamo Rosa. Cocinamos para más de doscientas personas cada día.",
    "s04": "Cada paciente tiene su dieta: sin sal, blanda, para diabéticos.",
    "s05": "Somos un equipo. Nadie se recupera con el estómago vacío.",
    "s06": "Lo más difícil es que todo salga a tiempo, y bien hecho.",
    "s07": "Nuestro nombre no sale en ninguna receta. Pero también curamos.",
    "s08": "Gracias por vernos. ¡Buen provecho!",
}
TEXTS = {"s01": "5:30 a. m.", "s03": "Doña Rosa · Cocina", "s04": "15 dietas distintas", "s05": "+200 bandejas al día",
         "s08": "Mañana: la enfermera de Pediatría →"}

jobs, t, plan_shots, voice, texts = [], 0.0, [], [], []
tpl = wf("s01_still")
for i, (sid, dur, cam, prompt) in enumerate(SHOTS):
    g = copy.deepcopy(tpl)
    g["74"]["inputs"]["text"] = STYLE + prompt
    for k in ("62", "66"): g[k]["inputs"].update(width=768, height=1344)
    g["73"]["inputs"]["noise_seed"] = 4100 + i
    g["9"]["inputs"]["filename_prefix"] = f"stills/{sid}"
    n = f"{sid}_still"; save(n, g)
    jobs.append({"id": n, "kind": "still", "shot": sid, "route": "still.flux2_4b", "workflow": f"workflows/draft/{n}.api.json", "files": []})
    plan_shots.append({"id": sid, "still_job": n, "duration_s": dur, "camera": cam})
    voice.append({"job": f"voz_{sid}", "start_s": t + 0.4, "text": VO[sid]})
    if sid in TEXTS: texts.append({"start": t + 0.2, "end": t + dur - 0.3, "text": TEXTS[sid]})
    t += dur
TOTAL = t
texts.insert(0, {"start": 0.2, "end": 3.0, "text": "DETRÁS DEL UNIFORME · Cap. 1"})

vo_tpl = wf("voiceover")
for v in voice:
    g = copy.deepcopy(vo_tpl); g.pop("2", None); g["1"]["inputs"].pop("audio_prompt", None)
    g["1"]["inputs"].update(text=v["text"], language="Spanish (es)", seed=21, exaggeration=0.45)
    g["3"]["inputs"]["filename_prefix"] = f"audio/{v['job']}"
    save(v["job"], g)
    jobs.append({"id": v["job"], "kind": "audio", "shot": None, "route": "audio.voice", "workflow": f"workflows/draft/{v['job']}.api.json", "files": []})

g = wf("sfx1")
g["3"]["inputs"]["text"] = "warm gentle solo piano with soft strings, slow 72 bpm, hopeful and tender, documentary underscore, no vocals"
g["4"]["inputs"]["text"] = "vocals, speech, drums, distortion, low quality, noise"
g["5"]["inputs"]["seconds"] = 47; g["6"]["inputs"]["seed"] = 33; g["8"]["inputs"]["filename_prefix"] = "audio/musica"
save("musica", g)
g = wf("sfx1")
g["3"]["inputs"]["text"] = "commercial kitchen ambience, gas burner ignition and soft flame, sizzling pan, distant clatter of pots"
g["4"]["inputs"]["text"] = "music, speech, low quality"
g["5"]["inputs"]["seconds"] = 10; g["6"]["inputs"]["seed"] = 34; g["8"]["inputs"]["filename_prefix"] = "audio/sfx_cocina"
save("sfx_cocina", g)
for n, r in (("musica", "audio.music"), ("sfx_cocina", "audio.sfx")):
    jobs.append({"id": n, "kind": "audio", "shot": None, "route": r, "workflow": f"workflows/draft/{n}.api.json", "files": []})

allm = json.load(open(f"{SRC}/models.json"))
text = "".join(open(f"{B}/workflows/draft/{f}").read() for f in os.listdir(f"{B}/workflows/draft"))
need = sorted(k for k in allm["files"] if k in text)
models = dict(allm); models["files"] = {k: allm["files"][k] for k in need}
for k, v in models["files"].items():
    if k == "t5-base.safetensors": v.update(repo="ComfyUI-Wiki/t5-base", url="https://huggingface.co/ComfyUI-Wiki/t5-base/resolve/main/t5-base.safetensors")
json.dump(models, open(f"{B}/models.json", "w"), indent=1)
gb = sum(models["files"][k].get("bytes") or 0 for k in need) / 1e9
json.dump({"v": 1, "manifest_id": NAME, "manifest_tier": "draft", "max_session_minutes": 80, "missing_assets": [],
           "gpu_tiers": src_jobs["gpu_tiers"],
           "tiers": {"draft": {"min_vram_gb": 12, "jobs": jobs, "models": need, "notes": ["animación ilustrada vertical"],
                               "estimate": {"download_gb": round(gb, 1)}}}}, open(f"{B}/jobs.json", "w"), indent=1)
lock = json.load(open(f"{SRC}/nodes.lock.json")); lock["packs"] = {u: c for u, c in lock["packs"].items() if "ChatterBox" in u}
json.dump(lock, open(f"{B}/nodes.lock.json", "w"), indent=1)
json.dump({"w": 1080, "h": 1920, "total_s": TOTAL, "final_name": f"{NAME}.mp4", "music_job": "musica", "music_volume": 0.22,
           "shots": plan_shots, "voice": voice, "texts": texts,
           "sub_style": "FontName=Montserrat,Bold=1,FontSize=13,PrimaryColour=&H00FFFFFF,OutlineColour=&H00006B00,Outline=2.5,Shadow=0,MarginV=70,MarginL=20,MarginR=20",
           "sfx": [{"job": "sfx_cocina", "start_s": 0.0, "volume": 0.5}]},
          open(f"{B}/assembly_plan.json", "w"), indent=1, ensure_ascii=False)
for f in ("runner.py", "comfy_client.py"): shutil.copy2(f"{SRC}/{f}", B)
shutil.copy2(f"{HERE}/assemble_free.py", B)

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

setsrc(cells[0], f"""# Detrás del Uniforme · Cap. 1 «5:30 a. m.» (GPU T4 gratuita)

Animación ilustrada vertical (1080×1920, 30 fps, ~{TOTAL:.0f} s): 8 escenas FLUX.2 Klein, narración en español (Chatterbox),
música y ambiente (Stable Audio Open), montaje con ffmpeg. *Entorno → T4 GPU*, secreto `HF_TOKEN`, *Ejecutar todas*.
El video se descarga solo al terminar. Modelos: ~{gb:.0f} GB.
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
        dst = "/content/drive/MyDrive/{NAME}"; os.makedirs(dst, exist_ok=True)
        for f in ["{NAME}.mp4", "subtitulos.srt"]:
            if os.path.isfile(f"{{FINAL}}/{{f}}"): shutil.copy2(f"{{FINAL}}/{{f}}", dst); print("en Drive:", f"Mi unidad/{NAME}/{{f}}")
        out = f"{{ROOT}}/{{BUNDLE}}/outputs"
        for jid, js in json.load(open(f"{{out}}/state.json"))["jobs"].items():
            for f in js.get("files", []):
                if f.lower().endswith((".png", ".jpg")): shutil.copy2(f"{{out}}/{{f}}", f"{{dst}}/{{jid}}.png")
finally:
    RUNNER_ACTIVE = False
if os.path.isfile(f"{{ROOT}}/{{BUNDLE}}/outputs/final/{NAME}.mp4"):
    from google.colab import files
    files.download(f"{{ROOT}}/{{BUNDLE}}/outputs/final/{NAME}.mp4")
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
