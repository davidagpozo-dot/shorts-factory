# 🎬 Shorts Factory — canal faceless de curiosidades (100% gratis)

Cada día, una GitHub Action:

1. **Investiga** qué Shorts de tu nicho están funcionando ahora mismo (vistas/hora + engagement de los últimos 7 días).
2. **Analiza** por qué funcionan y **escribe un guion original** siguiendo esos patrones (sin repetir temas anteriores).
3. **Genera la voz** en off (Microsoft Edge TTS, gratis).
4. **Busca imágenes**: clips de vídeo verticales de Pexels (gratis, sin atribución obligatoria).
5. **Monta el vídeo** 1080×1920 con ffmpeg: clips, subtítulos animados palabra a palabra, voz y música opcional.
6. **Te lo entrega** como una *Release* de GitHub con el `MP4`, una **miniatura** vertical + título, descripción, hashtags, comentario fijado y checklist de revisión.

Tú solo lo revisas y lo subes a YouTube (≈2 min al día).

| Paso | Herramienta | Coste |
|---|---|---|
| Investigación | YouTube Data API v3 (o yt-dlp sin clave) | Gratis |
| Guion | GitHub Models (con el token de la Action) o Gemini | Gratis |
| Voz | Edge TTS | Gratis |
| Imágenes | Wikimedia Commons (sin clave) y/o Pexels | Gratis |
| Montaje y ejecución | ffmpeg + GitHub Actions | Gratis |

## Puesta en marcha (10 minutos)

1. **Sube esta carpeta a un repo de GitHub** (público = minutos de Actions ilimitados; privado = 2.000 min/mes gratis, de sobra: cada vídeo tarda ~3-5 min).
2. **Consigue 2 claves gratuitas** y añádelas en el repo → *Settings → Secrets and variables → Actions → New repository secret*:
   - `PEXELS_API_KEY` *(opcional)* → https://www.pexels.com/api/. Añade clips de vídeo en movimiento. Sin ella se usan fotos libres de **Wikimedia Commons** (sin clave) con efecto Ken Burns; los créditos obligatorios ya van en la descripción.
   - `YT_API_KEY` → Google Cloud Console → crea un proyecto → habilita *YouTube Data API v3* → *Credenciales → Crear clave de API*. **Recomendada** (sin ella se usa yt-dlp, que a veces YouTube bloquea desde servidores).
   - **Una clave para el guion** (gratis, elige una): `GEMINI_API_KEY` → https://aistudio.google.com/apikey · o `GROQ_API_KEY` → https://console.groq.com/keys
3. **Pruébalo**: pestaña *Actions → Daily Short → Run workflow*. En unos minutos tendrás el vídeo en *Releases*.
4. A partir de ahí se ejecuta solo cada día a las 06:17 UTC (cámbialo en `.github/workflows/daily-short.yml`).

> El guion usa **GitHub Models**, que es gratis con el `GITHUB_TOKEN` de la Action (con límites diarios de sobra para 1 vídeo/día). Si tu cuenta no lo tuviera disponible, usa Gemini (paso 2).

## Personalizar

Todo está en `config.toml`:
- `niche`, `audience`, `queries` → el nicho y las búsquedas para detectar ganadores.
- `voice`, `rate` → voz (lista: `edge-tts --list-voices`).
- `target_seconds` → duración del Short.
- `caption_words` → palabras por subtítulo.
- **Imágenes a medida**: si `metadata.md` trae «🎨 Imágenes que mejorarían el vídeo», crea esas imágenes en la app de Gemini, guárdalas en `redo/` y pon `"image_file": "redo/imagen.jpg"` en la escena del guion.
- **Música**: mete MP3 libres de derechos en `music/` (p. ej. de la Biblioteca de audio de YouTube) y se usará uno al azar, bajito debajo de la voz.

## Probarlo en tu ordenador

```bash
pip install -r requirements.txt      # y tener ffmpeg instalado
python -m factory.main --offline     # prueba del montaje sin red ni claves
export PEXELS_API_KEY=... YT_API_KEY=... GEMINI_API_KEY=...
SCRIPT_PROVIDER=gemini python -m factory.main
```
Resultado en `output/AAAA-MM-DD/`: `short.mp4`, `metadata.md`, `script.json`, `research.json`.

## Revisión automática y cómo rehacer un vídeo

Cada guion pasa por una **segunda revisión de la IA** que busca datos falsos, mitos o exageraciones y los corrige antes de grabar la voz. En `metadata.md` verás qué cambió y por qué. No es infalible: sigue revisándolo tú.

Si aun así encuentras un error:
1. Copia el `script.json` de la Release a `redo/AAAA-MM-DD.json` y corrige la frase (o pídeselo a Claude).
2. *Actions → Daily Short → Run workflow* y en **script_file** escribe `redo/AAAA-MM-DD.json`.
3. Se monta de nuevo con voz, imágenes y miniatura, sin repetir la investigación.

## Antes de publicar (importante)
- **Verifica los datos**: la IA a veces se equivoca. `metadata.md` incluye las notas de verificación.
- YouTube exige marcar **contenido alterado o sintético** cuando es realista; con voz IA y clips de stock normalmente no hace falta, pero revísalo al subir.
- YouTube penaliza el contenido repetitivo o producido en masa sin aportar valor: revisa cada vídeo, cambia el título si se te ocurre uno mejor y varía de vez en cuando la voz y el estilo.

## Estructura
```
factory/research.py   # 1. encuentra los Shorts ganadores
factory/script.py     # 2. análisis + guion original (LLM gratis)
factory/voice.py      # 3. voz + tiempos de cada palabra
factory/visuals.py    # 4. clips/fotos de Pexels
factory/edit.py       # 5. montaje y subtítulos
factory/main.py       # orquestador + metadata.md
data/history.json     # temas ya publicados (para no repetir)
```
