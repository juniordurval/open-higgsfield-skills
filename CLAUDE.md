# Instrucciones para Claude en este repo

- Responde al usuario en español. El usuario trabaja desde el celular y no tiene GPU local.
- Las skills están en `skills/<nombre>/SKILL.md`. Para cualquier pedido de video, empieza por `skills/video-director/SKILL.md` y sigue sus reglas y puertas de aprobación.
- Destino por defecto: Google Colab en **modo package**. Arma el manifiesto con `video-director`, valídalo (`python3 skills/video-director/scripts/direct.py validate <m.json>`), muestra la estimación (`python3 skills/google-colab-runner/scripts/colab.py estimate <m.json> --gpu L4`) y espera aprobación. Después empaqueta con `direct.py package --target google-colab <m.json> --out dist`.
- Copia solo el `.ipynb` generado a `colab/<nombre>.ipynb` y el manifiesto a `colab/<nombre>.manifest.json`, haz commit y push, y dale al usuario el enlace:
  `https://colab.research.google.com/github/juniordurval/open-higgsfield-skills/blob/main/colab/<nombre>.ipynb`
- Para traer los resultados, el usuario sube el zip de salidas. Únelo con `colab.py ingest` y luego revisa con shot-qc.
- Nunca subas tokens, pesos de modelos ni renders (ver `.gitignore`).
- Las actualizaciones del autor original están en el remoto `upstream` (mojomast/open-higgsfield-skills).
