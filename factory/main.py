"""Orquestador diario: investigar → guion → voz → imágenes → montaje → paquete listo para subir.

Uso:
    python -m factory.main            # ejecución real (necesita internet y claves)
    python -m factory.main --offline  # prueba del montaje sin red (guion de ejemplo, voz sintética)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tomllib
from datetime import date
from pathlib import Path

from . import edit

HISTORY = Path("data/history.json")


def load_cfg() -> dict:
    with open("config.toml", "rb") as f:
        return tomllib.load(f)


def _fact_check_md(fc: dict | None) -> str:
    if not fc:
        return "**🔎 Revisión automática:** no realizada."
    if fc.get("verdict") == "unchecked":
        return f"**🔎 Revisión automática:** ⚠️ {fc.get('summary', 'no disponible')} — revisa tú los datos con más cuidado."
    if not fc.get("issues"):
        return f"**🔎 Revisión automática:** ✅ sin errores detectados. {fc.get('summary', '')}"
    rows = "\n".join(f"- Escena {i.get('scene')}: ~~{i.get('original', i.get('claim', ''))}~~ → **{i.get('fix')}**  \n"
                     f"  _Motivo: {i.get('problem', '')}_" for i in fc["issues"])
    return f"**🔎 Revisión automática:** 🛠️ {len(fc['issues'])} corrección(es) aplicadas ya en el vídeo. {fc.get('summary', '')}\n{rows}"


def image_requests_md(script: dict) -> str:
    """Peticiones listas para pegar en la app de Gemini, solo de las escenas sin una foto real que encaje."""
    todo = script.get("image_requests") or []
    if not todo:
        return ""
    md = ("## 🎨 Imágenes que mejorarían el vídeo\nNo hay foto libre que encaje en estas escenas (ahora repiten otra). "
          "Pega cada petición en la app de Gemini y pasa las imágenes a Claude para rehacer el vídeo.\n")
    for n in todo:
        sc = script["scenes"][n - 1]
        what = sc.get("image_prompt") or f"{script.get('image_subject', '')}. Scene to illustrate: {sc['text']}"
        md += (f"\n**Escena {n}:** {sc['text']}\n```\nCreate one photorealistic wildlife photograph, vertical 9:16. {what} "
               "Main subject large and centered in the middle third; keep the top and bottom calm. Anatomically accurate, "
               "natural colors. No text, no logos, no watermark, no borders, no people.\n```\n")
    return md + "\n"


def write_metadata(out_dir: Path, script: dict, research: dict, credits: list[str], total: float,
                   signature: str = "") -> None:
    tags = " ".join(script.get("hashtags", []))
    commons = [c for c in credits if "Wikimedia" in c]
    attribution = ("\n\nImages: " + " | ".join(dict.fromkeys(commons))) if commons else ""
    winners = "\n".join(
        f"| {i} | [{v['title'][:60]}]({v['url']}) | {v['views']:,} | {v.get('views_per_hour') or '-'} |"
        for i, v in enumerate(research["top"][:10], 1))
    narration = "\n".join(f"{i}. {s['text']}  _(visual: {s.get('visual_query','')})_"
                          for i, s in enumerate(script["scenes"], 1))
    md = f"""# {script['title']}

**Duración:** {total:.0f}s · **Tema:** {script.get('topic','')}

## Para copiar en YouTube
**Título:**
```
{script['title']}
```
**Descripción:**
```
{script.get('description','')}

{signature}

{tags}{attribution}
```
**Comentario fijado:**
```
{script.get('pinned_comment','')}
```

## ✅ Revisión antes de publicar
- [ ] Comprobar los datos (notas abajo)
- [ ] Ver el vídeo entero: clips adecuados y subtítulos correctos
- [ ] Al subir: marcar "Contenido alterado o sintético" si YouTube lo pide (voz IA)

{image_requests_md(script)}{_fact_check_md(script.get('fact_check'))}

**Notas de verificación del guionista IA:** {script.get('fact_check_notes','')}

## Guion
{narration}

## Por qué este vídeo (análisis de hoy)
{script.get('analysis','')}

Inspirado en el patrón de: {', '.join(script.get('inspired_by', []))}

### Shorts que mejor funcionan hoy en el nicho ({research['source']}, {research['analyzed']} analizados)
| # | Vídeo | Vistas | Vistas/hora |
|---|---|---|---|
{winners}

## Créditos de imágenes (Pexels / Wikimedia Commons)
{chr(10).join('- ' + c for c in credits if c) or '- Fondos generados'}
"""
    (out_dir / "metadata.md").write_text(md, encoding="utf-8")


def offline_fixtures(cfg: dict, work: Path):
    """Simula research/guion/voz para probar el montaje sin conexión."""
    research = {"source": "offline", "analyzed": 0, "top": []}
    script = {
        "topic": "octopus hearts", "title": "Octopuses Have THREE Hearts (and blue blood)",
        "thumbnail_text": ["OCTOPUSES HAVE", "3 HEARTS"],
        "scenes": [{"text": t, "visual_query": "octopus", "emphasis": e, "stat": st} for t, e, st in zip([
            "An octopus has three hearts.", "Two pump blood to the gills.",
            "The third pumps it to the rest of the body.", "And their blood is blue, not red.",
            "Would you rather have three hearts or blue blood?"],
            ["three", "gills", "body", "blue", "three"], ["", "2 HEARTS", "", "BLUE BLOOD", ""])],
        "description": "Test video", "hashtags": ["#shorts", "#facts"], "pinned_comment": "?",
        "analysis": "offline", "inspired_by": [], "fact_check_notes": "offline",
    }
    words, durs, t, parts = [], [], 0.0, []
    for i, s in enumerate(script["scenes"]):
        ws = s["text"].split()
        d = 0.32 * len(ws) + 0.3
        for j, w in enumerate(ws):
            words.append({"word": w, "start": t + j * 0.32, "end": t + (j + 1) * 0.32})
        p = work / f"vo_{i:02d}.m4a"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"sine=frequency={300 + 60 * i}:duration={d}", "-c:a", "aac", str(p)], check=True)
        parts.append(p); durs.append(d); t += d
    from .voice import concat_audio
    voice = work / "voice.m4a"
    concat_audio(parts, 0.0, voice)
    return research, script, voice, words, durs


def add_outro(script: dict, cfg: dict) -> None:
    """Cierre fijo del canal: voz pidiendo que te sigan + imagen de outro (sin duplicarlo al rehacer un vídeo)."""
    o = cfg.get("outro", {})
    if o.get("enabled") and not any(s.get("outro") for s in script["scenes"]):
        script["scenes"].append({"text": o["text"], "emphasis": o.get("emphasis", ""), "visual_query": "outro",
                                 "pause": o.get("hold", 0),
                                 "outro": True})


def _offline_visual(i: int) -> dict:
    """En modo offline usa fotos de OFFLINE_IMAGES (si existe) para probar el montaje."""
    import os
    imgs = sorted(Path(os.getenv("OFFLINE_IMAGES", "/nonexistent")).glob("*.[jp][pn]g"))
    if imgs:
        return {"type": "photo", "path": imgs[i % len(imgs)], "credit": ""}
    return {"type": "none", "path": None, "credit": ""}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--date", default=date.today().isoformat())
    ap.add_argument("--script", help="rehacer un vídeo a partir de un guion JSON corregido (salta la investigación)")
    ap.add_argument("--no-check", action="store_true", help="no hacer la revisión automática de datos")
    args = ap.parse_args()

    cfg = load_cfg()
    out_dir = Path("output") / args.date
    work = out_dir / "work"
    work.mkdir(parents=True, exist_ok=True)
    history = json.loads(HISTORY.read_text()) if HISTORY.exists() else []

    if args.offline:
        research, script, voice, words, durs = offline_fixtures(cfg, work)
    else:
        from .script import fact_check, write_script
        from .voice import narrate
        if args.script:
            script = json.loads(Path(args.script).read_text(encoding="utf-8"))
            research = script.pop("_research", None) or {"source": "guion corregido", "analyzed": 0, "top": []}
            print(f"[script] rehaciendo con guion corregido: '{script['title']}'")
        else:
            from .research import find_winners
            research = find_winners(cfg)
            script = write_script(cfg, research, history)
        if not args.no_check and not script.get("fact_check"):  # un guion ya verificado no se reescribe
            script["fact_check"] = fact_check(cfg, script)
            if script["fact_check"].get("wrong_answers") and not args.script:
                # una respuesta "correcta" falsa no se arregla cambiando una frase: otra historia y, si no, clásico
                for fmt in ("story", "facts"):
                    print(f"[fact-check] una decisión A/B no es fiable; escribo otro guion ({fmt})")
                    cfg["script"]["format"] = fmt
                    history = history + [{"topic": script.get("topic", "")}]
                    script = write_script(cfg, research, history)
                    script["fact_check"] = fact_check(cfg, script)
                    if not script["fact_check"].get("wrong_answers"):
                        break
        add_outro(script, cfg)
        voice, words, durs = narrate(script["scenes"], work, cfg)
    (out_dir / "research.json").write_text(json.dumps(research, indent=2, ensure_ascii=False))
    (out_dir / "script.json").write_text(json.dumps(script, indent=2, ensure_ascii=False))

    from .visuals import fetch_visual
    used, visuals, credits, clips = set(), [], [], []
    for i, (scene, d) in enumerate(zip(script["scenes"], durs)):
        outro_img = Path(cfg.get("outro", {}).get("image", ""))
        if scene.get("outro") and outro_img.is_file():
            visuals.append({"type": "photo", "path": outro_img, "credit": "", "flat": True})
            credits.append("")
            continue
        if scene.get("anim"):  # escena animada por código (factory/anims)
            visuals.append({"type": "anim", "name": scene["anim"], "path": None, "credit": ""})
            credits.append("")
            continue
        own = Path(scene["image_file"]) if scene.get("image_file") else None
        if own and own.is_file():  # imagen elegida a mano (p. ej. hecha en la app de Gemini)
            visuals.append({"type": "photo", "path": own, "credit": scene.get("image_credit", ""), "ok": True})
            credits.append(scene.get("image_credit", ""))
            continue
        vis = _offline_visual(i) if args.offline else \
            fetch_visual(scene.get("visual_query", ""), d, work, i, used,
                         subject=script.get("image_subject") or script.get("topic", ""),
                         exact=scene.get("visual_queries"))
        visuals.append(vis)
        credits.append(vis["credit"])
    # Gemini mira las fotos: las que no encajan se cambian por otra candidata y se vuelven a mirar
    if not args.offline:
        from .script import check_images
        subject = script.get("image_subject") or script.get("topic", "")
        for round_ in range(3):
            items = [(i + 1, script["scenes"][i]["text"], str(v["path"])) for i, v in enumerate(visuals)
                     if v["type"] == "photo" and not v.get("flat") and not v.get("ok")]
            bad = check_images(cfg, items, subject) if items else {}
            if bad is None:
                script["photo_check"] = "no disponible"
                break
            for n, _, _ in items:
                i = n - 1
                if n not in bad:
                    visuals[i]["ok"] = True
                    continue
                print(f"[fotos] escena {n} descartada: {bad[n][:120]}")
                scene = script["scenes"][i]
                # 2ª vuelta: otra foto de la misma búsqueda; 3ª: el protagonista; si no, la de la escena vecina
                visuals[i] = {"type": "none", "path": None, "credit": ""} if round_ == 2 else fetch_visual(
                    scene.get("visual_query", "") if round_ == 0 else subject, durs[i], work, i, used, subject=subject,
                    exact=scene.get("visual_queries") if round_ == 0 else None)
                credits[i] = visuals[i]["credit"]
            if not bad:
                break
    script["image_requests"] = [i + 1 for i, v in enumerate(visuals) if v["type"] == "none"]
    # mejor repetir una imagen del tema (con otro movimiento) que dejar un fondo vacío
    found = [v for v in visuals if v["type"] != "none" and not v.get("flat")]
    plan = edit.plan_effects(script["scenes"], words, durs)
    o = cfg.get("outro", {})
    if script["scenes"][-1].get("outro") and o.get("music") and Path(o["music"]).is_file():
        plan["outro_music"] = {"path": Path(o["music"]), "scene_start": plan["starts"][-1], "voice_end": words[-1]["end"],
                               "drop": o.get("music_drop", 0), "volume": o.get("music_volume", 0.45)}
    last = len(durs) - 1
    anims = [v.get("name") for v in visuals]
    if any(anims):
        import os
        import subprocess
        import sys
        from concurrent.futures import ThreadPoolExecutor

        from .anims import sounds
        plan["extra_sfx"] = sounds.events(anims, plan["starts"], durs, work)

        def draw(i: int) -> None:  # cada escena en su propio proceso, tantas a la vez como núcleos
            out = work / f"scene_{i:02d}.mp4"
            subprocess.run([sys.executable, "-m", "factory.anims.engine", anims[i],
                            f"{durs[i] + (edit.TRANS_DUR if i < last else 0):.4f}", str(out), str(cfg["video"]["fps"])], check=True)
            visuals[i]["path"] = out

        with ThreadPoolExecutor(os.cpu_count() or 2) as pool:
            list(pool.map(draw, [i for i, a in enumerate(anims) if a]))
    for i, (scene, d, vis) in enumerate(zip(script["scenes"], durs, visuals)):
        if vis["type"] == "none" and found:
            # la imagen de la escena más cercana: en una historia es la que mejor encaja
            vis = visuals[min((j for j, v in enumerate(visuals) if v in found), key=lambda j: abs(j - i))]
        if vis["type"] == "anim":
            clips.append(vis["path"])
            print(f"[visuals] escena {i+1}: animación {vis['name']}")
            continue
        clip_len = d + (edit.TRANS_DUR if i < last else 0)  # solapamiento para la transición
        clips.append(edit.render_scene(vis, clip_len, work / f"scene_{i:02d}.mp4", cfg, idx=i + len(args.date),
                                       punches=plan["punches"][i]))
        print(f"[visuals] escena {i+1}: {vis.get('fx') or vis['type']} · '{scene.get('visual_query','')}'"
              f"{' · golpes ' + str(len(plan['punches'][i])) if plan['punches'][i] else ''}")

    total = sum(durs)
    hook = [str(x) for x in script.get("thumbnail_text") or []]
    edit.assemble(clips, voice, words, durs, work, out_dir / "short.mp4", cfg, plan=plan, hook=hook, seed=args.date)
    write_metadata(out_dir, script, research, credits, total, cfg["channel"].get("signature", ""))
    from .thumbnail import frame_from_video, make_thumbnail
    lines = [str(x).upper() for x in script.get("thumbnail_text") or []][:4] or script["title"].upper().split(" ", 2)
    chosen = Path(script.get("thumbnail_image") or "")  # opcional: imagen elegida a mano en el guion
    bg = chosen if chosen.is_file() else frame_from_video(clips[0], work / "thumb_bg.png")
    make_thumbnail(bg, lines, out_dir / "thumbnail.jpg")
    print(f"[thumbnail] {' / '.join(lines)}")

    if not args.offline and not args.script:
        history.append({"date": args.date, "topic": script.get("topic", ""), "title": script["title"]})
        HISTORY.write_text(json.dumps(history, indent=2, ensure_ascii=False))
    print(f"✅ Listo: {out_dir}/short.mp4, thumbnail.jpg y metadata.md")


if __name__ == "__main__":
    main()
