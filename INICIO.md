# Cómo empezar (desde el celular)

Copia privada de [mojomast/open-higgsfield-skills](https://github.com/mojomast/open-higgsfield-skills), con licencia MIT. Las skills generan videos en una GPU de Google Colab.

## Antes de la primera vez (unos 10 minutos)

1. **Crea una cuenta en Hugging Face** en https://huggingface.co/join, si todavía no tienes una.
2. **Acepta las licencias** de los dos modelos protegidos. Abre cada enlace con tu sesión iniciada y pulsa *Agree / Access repository*:
   - https://huggingface.co/Lightricks/LTX-2.5
   - https://huggingface.co/black-forest-labs/flux-3-image-klein-comfy
3. **Crea un token de lectura** en https://huggingface.co/settings/tokens/new?tokenType=read y cópialo.

## Versión gratuita (GPU T4) — empieza por aquí

`colab/faro-gratis.ipynb` cabe en la T4 gratuita. Genera las imágenes, la narración en español, la música y los efectos, y monta un video de 30 s con movimiento de cámara y subtítulos. Descarga unos 15 GB y tarda de 30 a 45 min. El resultado queda en **Mi unidad → faro-gratis**.
Súbelo en Colab con *Archivo → Subir cuaderno*, elige la GPU T4, guarda el secreto `HF_TOKEN` y ejecuta todo.
Para regenerarlo: `python3 colab/gratis/build_free.py <bundle de google-colab-runner> <salida>`.

## Generar el video de prueba (versión completa, requiere GPU L4 de pago)

Es un corto de 30 s sobre una farera que encuentra un mensaje en una botella.

1. Abre el cuaderno en Colab:
   https://colab.research.google.com/github/juniordurval/open-higgsfield-skills/blob/main/colab/prueba-faro.ipynb
   Como el repo es privado, Colab te pedirá autorizar GitHub. Acepta la opción de incluir repos privados.
2. **Elige la GPU** en *Entorno de ejecución → Cambiar tipo de entorno de ejecución*. Usa **L4** (calidad estándar) o **A100**. Con la T4 gratis solo sale calidad borrador, y es posible que falle.
3. **Guarda el token**: toca el icono de la llave 🔑 en la barra lateral, crea un secreto llamado `HF_TOKEN`, pega tu token y activa *Acceso del notebook*.
4. Ve a *Entorno de ejecución → Ejecutar todas*. Cuando lo pida, autoriza Google Drive.
5. Espera. La instalación y la descarga de modelos tardan unos 20–30 min y el render otros 30–60 min. El resultado se guarda en tu Google Drive.
6. Cuando termine, **desconecta el entorno**, porque Colab sigue cobrando unidades mientras está conectado. Calcula unas 6 unidades en una L4.

## Hacer tu propio video

Abre una sesión de Claude con este repo y pide, por ejemplo:

> "Usa video-director para hacer un video de 20 s sobre ___ y empaquétalo para Google Colab"

Claude escribe el guion y el plan de tomas, te pide aprobación y deja un cuaderno nuevo en `colab/`. Ese cuaderno se abre igual que el de prueba.

## Avisos

- El proyecto es nuevo. La mayoría de los flujos no se ha probado de principio a fin en una GPU real.
- Los pesos de LTX-2.5 tienen una licencia comunitaria que no es de código abierto. Revísala antes de cualquier uso comercial.
- No subas tokens ni videos a este repo. El `.gitignore` ya los excluye.
