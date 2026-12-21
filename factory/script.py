"""Paso 2: analizar a los ganadores y escribir un guion ORIGINAL con un LLM gratuito."""
from __future__ import annotations

import json
import os
import re
import time

import requests

PROVIDERS = {
    # GitHub Models: gratis dentro de GitHub Actions con el GITHUB_TOKEN (permiso models: read)
    "github": ("https://models.github.ai/inference/chat/completions", "GITHUB_TOKEN", "github_model"),
    # Gemini (endpoint compatible con OpenAI). Clave gratis en https://aistudio.google.com
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "GEMINI_API_KEY", "gemini_model"),
    # Groq: clave gratis en https://console.groq.com/keys
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY", "groq_model"),
    # Respaldo gratuito sin clave
    "pollinations": ("https://text.pollinations.ai/openai", None, "pollinations_model"),
}

SYSTEM = """You are the head writer of a faceless YouTube Shorts channel. You study what is
working in the niche right now and write ORIGINAL scripts that use the same winning
patterns (hook style, topic type, pacing) without copying anyone's content.

Hard rules:
- Only state facts that are well established and verifiable. No invented numbers,
  no myths presented as truth. If unsure about a detail, leave it out.
- The first sentence is the hook: max 12 words, creates curiosity or surprise, no greeting.
- Short punchy sentences, spoken-word English, no emojis, no hashtags inside the script.
- End with a line that loops back to the hook or invites a comment (e.g. a question).
- Each scene = 1 or 2 sentences that will be shown over one stock video clip.
- visual_query: 1-3 words naming the concrete SUBJECT to show, as it would be titled on
  Wikipedia/Wikimedia Commons (e.g. "sea otter", "Great Pyramid of Giza", "Saturn", "honey bee").
  No adjectives or camera words (never "cute", "close up", "aerial view", "many").
- emphasis: the 1 most important word of each scene's text (copied exactly), it gets a zoom punch.
- stat: optional big on-screen text for scenes with a striking number or keyword, max 12 chars,
  written with digits (e.g. "8,000°F", "1,000 OTTERS", "200 dB"). Use "" for most scenes (2-3 per video max).
- image_subject: the main subject of the whole video in 1-3 words (e.g. "sea otter").
- LENGTH MATTERS: the narration must reach the requested word count.
Return ONLY valid JSON."""

USER_TMPL = """Niche: {niche}
Audience: {audience}
Target length: about {seconds} seconds of narration. The narration MUST total between {words} and {words_max} words
(8-10 scenes, each scene 1-2 sentences of 10-18 words). Scripts under {words} words are rejected.

Top performing Shorts in the niche right now (ranked by views/hour + engagement):
{winners}

Topics this channel already covered (do NOT repeat them):
{history}

Tasks:
1. Briefly analyze WHY the top videos work (hook patterns, topics, title formulas).
2. Pick ONE fresh topic with high viral potential that fits those patterns.
3. Write the script.

Return JSON with exactly this shape:
{{
  "analysis": "3-5 bullet-like sentences about the winning patterns",
  "inspired_by": ["titles of the 1-3 videos that inspired the pattern"],
  "topic": "short topic label",
  "image_subject": "main subject, 1-3 words",
  "title": "YouTube title, max 70 chars, curiosity driven",
  "thumbnail_text": ["2-3 SHORT UPPERCASE LINES, max 14 chars each", "the last line is the punchline"],
  "scenes": [{{"text": "narration", "visual_query": "subject to show", "emphasis": "word", "stat": ""}}],
  "description": "2-3 sentence YouTube description",
  "hashtags": ["#shorts", "..."],
  "pinned_comment": "a question to spark comments",
  "fact_check_notes": "the key claims and why they are accurate, for human review"
}}"""


def _fmt_winners(top: list[dict]) -> str:
    lines = []
    for i, v in enumerate(top, 1):
        vph = f"{v['views_per_hour']:,} views/h" if v.get("views_per_hour") else f"{v['views']:,} views"
        lines.append(f"{i}. \"{v['title']}\" — {vph}, {v['duration']}s, channel: {v['channel']}")
    return "\n".join(lines) or "(no data today — rely on evergreen patterns of the niche)"


def _extract_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    return json.loads(text[start : end + 1])


def _call(provider: str, cfg: dict, messages: list[dict], validate=None, temperature: float = 0.9) -> dict:
    """Llama a un LLM compatible con OpenAI y devuelve el JSON de su respuesta.

    validate(data) -> None si es válido, o un texto con la corrección que hay que pedirle al modelo.
    """
    sc = cfg["script"]
    url, key_env, model_key = PROVIDERS[provider]
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if key_env:
        key = os.getenv(key_env)
        if not key:
            raise RuntimeError(f"falta {key_env}")
        headers["Authorization"] = f"Bearer {key}"
    if provider == "github":
        headers.update({"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    body = {
        **({"model": sc[model_key]} if sc.get(model_key) else {}),
        "messages": list(messages),
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    backups = list(sc.get(f"{provider}_backup_models", []))
    last = None
    fallback = None  # respuesta válida pero mejorable (p. ej. algo corta): mejor eso que nada
    for attempt in range(6):
        try:
            resp = requests.post(url, json=body, timeout=180, headers=headers, allow_redirects=True)
        except requests.RequestException as exc:
            last = exc
            continue
        raw = resp.text
        try:
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"].get("content") or ""
            data = _extract_json(content)
            fix = validate(data) if validate else None
            if fix:
                fallback = data
            if fix and attempt < 4:
                print(f"[script] corrección pedida al modelo: {fix[:120]}")
                body["messages"] = list(messages) + [{"role": "assistant", "content": content},
                                                     {"role": "user", "content": fix}]
                continue
            return data
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"[script] {provider} intento {attempt + 1}: HTTP {resp.status_code} ({exc}): {raw[:400]!r}")
            body.pop("response_format", None)  # algunos modelos no lo admiten
            suggested = re.search(r"use models/([\w.-]+)", raw)
            if resp.status_code == 404 and suggested:  # modelo retirado: usa el que recomienda el proveedor
                body["model"] = suggested.group(1)
                print(f"[script] cambiando a modelo {body['model']}")
                continue
            if resp.status_code == 400 and "model" in raw.lower():
                body.pop("model", None)  # usa el modelo por defecto del proveedor
            if resp.status_code >= 500 and backups and attempt % 2 == 1:
                body["model"] = backups.pop(0)  # modelo saturado: prueba otro
                print(f"[script] probando modelo {body['model']}")
            time.sleep(50 if resp.status_code in (402, 429) else 15 * (attempt + 1) if resp.status_code >= 500 else 3)
            if attempt >= 2 and resp.status_code < 500 and resp.status_code not in (402, 429):
                break
    if fallback is not None:
        print("[script] uso la última respuesta válida aunque no cumplía todo (el proveedor dejó de responder)")
        return fallback
    raise RuntimeError(str(last))


def _providers(cfg: dict) -> list[str]:
    first = os.getenv("SCRIPT_PROVIDER", cfg["script"]["provider"])
    return [first] + [p for p in ("gemini", "groq", "github", "pollinations") if p != first]


def _first_working(cfg: dict, label: str, fn):
    errors = []
    for provider in _providers(cfg):
        try:
            return fn(provider), provider
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{provider}: {exc}")
            print(f"[{label}] {provider} no disponible: {exc}")
    raise RuntimeError(f"[{label}] ningún proveedor funcionó. " + " | ".join(errors))


def write_script(cfg: dict, research: dict, history: list[dict]) -> dict:
    sc = cfg["script"]
    min_words = int(sc["target_seconds"] * 2.6 * 0.8)
    prompt = USER_TMPL.format(
        niche=cfg["channel"]["niche"], audience=cfg["channel"]["audience"],
        seconds=sc["target_seconds"], words=int(sc["target_seconds"] * 2.6),
        words_max=int(sc["target_seconds"] * 2.6) + 30,
        winners=_fmt_winners(research["top"]),
        history="\n".join(f"- {h['topic']}" for h in history[-120:]) or "(none yet)",
    )

    def validate(data: dict) -> str | None:
        assert data.get("scenes") and all(x.get("text") for x in data["scenes"]), "guion sin escenas"
        n = sum(len(x["text"].split()) for x in data["scenes"])
        if n < min_words:
            return (f"Too short: {n} words. Rewrite the full JSON with at least {min_words + 10} words "
                    f"of narration (add more scenes and details).")
        return None

    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}]
    data, provider = _first_working(cfg, "script", lambda p: _call(p, cfg, messages, validate))
    print(f"[script] '{data['title']}' ({len(data['scenes'])} escenas) vía {provider}")
    return data


# ── Revisión automática de datos ───────────────────────────────────────────
CHECK_SYSTEM = """You are a strict fact-checker for an educational YouTube Shorts channel.
You receive a script split in numbered scenes plus its title, thumbnail text and description.
The title, thumbnail and description must not claim more than the corrected script does.
Check EVERY factual claim. Flag anything false, misleading, exaggerated, outdated, a common myth,
or a technically-wrong simplification (e.g. calling a banana plant "grass").
Do not flag style, opinions, rhetorical questions or harmless hooks that are still true.
For each problem give a corrected replacement sentence that keeps the same tone, length (+/- 3 words)
and flow, so it can be dropped into the narration as-is. Return ONLY valid JSON."""

CHECK_USER = """Title: {title}
Thumbnail text: {thumb}
Description: {description}

Scenes:
{scenes}

Return JSON:
{{
  "verdict": "ok" | "fixed",
  "issues": [{{"scene": <number>, "claim": "...", "problem": "why it is wrong", "fix": "replacement sentence"}}],
  "title_fix": "corrected title or empty string if the title is fine",
  "thumbnail_fix": ["corrected thumbnail lines"] or [],
  "description_fix": "corrected description or empty string if it is fine",
  "summary": "one sentence for the human reviewer"
}}"""


def fact_check(cfg: dict, script: dict) -> dict:
    """Revisa el guion con una segunda llamada al LLM y aplica las correcciones.

    Devuelve un informe que se añade al guion (script["fact_check"]).
    """
    scenes = "\n".join(f"{i}. {s['text']}" for i, s in enumerate(script["scenes"], 1))
    messages = [{"role": "system", "content": CHECK_SYSTEM},
                {"role": "user", "content": CHECK_USER.format(
                    title=script.get("title", ""), description=script.get("description", ""), thumb=" / ".join(script.get("thumbnail_text", [])),
                    scenes=scenes)}]

    def validate(data: dict) -> str | None:
        assert isinstance(data.get("issues", []), list), "formato de revisión inválido"
        return None

    try:
        report, provider = _first_working(cfg, "fact-check",
                                          lambda p: _call(p, cfg, messages, validate, temperature=0.1))
    except Exception as exc:  # noqa: BLE001
        print(f"[fact-check] no se pudo revisar: {exc}")
        return {"verdict": "unchecked", "issues": [], "summary": f"Revisión automática no disponible: {exc}"}

    applied = []
    for issue in report.get("issues", []):
        try:
            idx = int(issue.get("scene", 0)) - 1
        except (TypeError, ValueError):
            continue
        fix = (issue.get("fix") or "").strip()
        if 0 <= idx < len(script["scenes"]) and fix:
            issue["original"] = script["scenes"][idx]["text"]
            script["scenes"][idx]["text"] = fix
            applied.append(issue)
    if (report.get("title_fix") or "").strip():
        script["title"] = report["title_fix"].strip()[:100]
    if (report.get("description_fix") or "").strip():
        script["description"] = report["description_fix"].strip()
    if report.get("thumbnail_fix"):
        script["thumbnail_text"] = report["thumbnail_fix"]
    report["issues"] = applied
    report["provider"] = provider
    print(f"[fact-check] {len(applied)} corrección(es) aplicadas vía {provider}: {report.get('summary', '')}")
    return report
