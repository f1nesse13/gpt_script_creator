import math
import random
from dataclasses import dataclass, asdict
from typing import List, Literal, Optional, Dict, Any
import re
import sys


ListicleType = Literal["listicle", "meme"]


@dataclass
class GenerationConfig:
    length_seconds: int
    topic: str
    type: ListicleType
    # Optional inputs with sensible defaults
    platform: Literal["tiktok", "youtube", "both"] = "both"
    tone: Literal["educational", "hype", "curious", "playful", "sarcastic"] = "curious"
    audience: Literal["general", "tech", "finance", "health", "gaming", "creator"] = "general"
    language: str = "en"
    include_cta: bool = True
    include_captions: bool = True
    include_broll_prompts: bool = True
    list_count: Optional[int] = None  # 3 or 5 for listicle; auto if None
    seed: Optional[int] = None
    wpm: Optional[int] = None  # words per minute; auto if None
    format: Literal["text", "json", "markdown"] = "text"
    # LLM related
    engine: Literal["heuristic", "llm"] = "heuristic"
    provider: Optional[str] = None  # "openrouter" | "ollama" | custom
    model: Optional[str] = None
    api_base: Optional[str] = None
    api_key: Optional[str] = None
    debug: bool = False


def estimate_wpm(cfg: GenerationConfig) -> int:
    # Typical short-form delivery speed varies by platform and tone
    base = 165
    if cfg.platform == "tiktok":
        base = 170
    elif cfg.platform == "youtube":
        base = 160

    tone_adjust = {
        "educational": -5,
        "hype": +10,
        "curious": 0,
        "playful": +5,
        "sarcastic": -5,
    }.get(cfg.tone, 0)

    # Extra time for on-screen text and beats; keep margin
    safety_margin = -10

    return max(120, min(200, base + tone_adjust + safety_margin))


def target_word_budget(cfg: GenerationConfig) -> int:
    wpm = cfg.wpm or estimate_wpm(cfg)
    words = int(wpm * (cfg.length_seconds / 60.0))
    # Keep 8% margin for editing room
    return max(20, int(words * 0.92))


def pick_list_count(cfg: GenerationConfig) -> int:
    if cfg.list_count in (3, 5):
        return cfg.list_count
    # Auto decide based on length
    if cfg.length_seconds <= 35:
        return 3
    return 5


def rand_choice(rng: random.Random, items: List[str]) -> str:
    return rng.choice(items)


def build_hook_lines(rng: random.Random, topic: str, cfg: GenerationConfig) -> List[str]:
    hooks = [
        f"Nobody is talking about {topic} like this…",
        f"If you care about {topic}, watch this.",
        f"You’re doing {topic} wrong — here’s the fix.",
        f"{topic.title()} in 30 seconds: let’s go.",
        f"Wild {topic} facts you’ll wish you knew sooner.",
        f"Hot take: {topic} is about to change everything.",
        f"3 things about {topic} you’ll use today.",
        f"Stop scrolling. {topic} in plain English.",
    ]
    if cfg.tone == "hype":
        hooks += [f"This will blow your mind: {topic}!", f"Brace yourself — {topic} is WILD."]
    if cfg.tone == "educational":
        hooks += [f"Quick breakdown: {topic}.", f"Understand {topic} in under a minute."]
    return [rand_choice(rng, hooks)]


def build_mini_fact(rng: random.Random, topic: str, audience: str) -> str:
    patterns = [
        f"Most people miss this about {topic}: {{x}}.",
        f"Counter‑intuitive truth about {topic}: {{x}}.",
        f"Here’s the leverage point in {topic}: {{x}}.",
        f"A tiny tweak for {topic} that compounds: {{x}}.",
    ]
    inserts = [
        "focus on first principles, not trends",
        "opt for consistency over intensity",
        "optimize your bottleneck, not the edges",
        "use defaults that make the right thing easy",
        "batch tasks and set hard boundaries",
        "measure once a week, not daily",
    ]
    # Tailor a bit by audience
    if audience == "tech":
        inserts += [
            "automate the boring parts",
            "choose boring tech for reliability",
            "ship small PRs and iterate",
        ]
    if audience == "finance":
        inserts += [
            "fee drag matters more than alpha",
            "risk management beats prediction",
        ]

    template = rand_choice(rng, patterns)
    return template.replace("{x}", rand_choice(rng, inserts))


def build_cta_lines(rng: random.Random, cfg: GenerationConfig) -> List[str]:
    if not cfg.include_cta:
        return []
    ctas = [
        "Follow for sharper daily insights.",
        "Like and save if this helped.",
        "Drop a comment with your take.",
        "Subscribe for part 2.",
        "Share this with someone who needs it.",
    ]
    if cfg.platform in ("tiktok", "both"):
        ctas += ["Hit the plus for more."]
    if cfg.platform in ("youtube", "both"):
        ctas += ["Subscribe for more bite‑size breakdowns."]
    return [rand_choice(rng, ctas)]


def build_listicle_points(rng: random.Random, topic: str, cfg: GenerationConfig, n: int) -> List[str]:
    # Style banks
    verbs = [
        "Know",
        "Avoid",
        "Do",
        "Remember",
        "Use",
        "Check",
        "Simplify",
        "Prioritize",
        "Automate",
        "Test",
    ]
    angles = [
        f"the 80/20 of {topic}",
        f"common myths in {topic}",
        f"one setting that changes {topic}",
        f"a 5‑minute rule for {topic}",
        f"what pros do in {topic}",
        f"a trap newbies hit in {topic}",
        f"a cheat code for {topic}",
        f"how to start {topic} today",
        f"a simple metric for {topic}",
    ]
    adders = [
        "in one sentence",
        "no fluff",
        "fast",
        "with receipts",
        "that compounds",
        "you’ll actually use",
    ]

    points = []
    used_angles = set()
    for i in range(1, n + 1):
        angle = rand_choice(rng, [a for a in angles if a not in used_angles] or angles)
        used_angles.add(angle)
        point = f"{i}) {rand_choice(rng, verbs)} {angle}, {rand_choice(rng, adders)}."
        # Optionally append a mini fact or example
        if rng.random() < 0.7:
            point += f" Example: {build_mini_fact(rng, topic, cfg.audience)}"
        points.append(point)
    return points


# ---- Metadata helpers (titles, description, keywords)
def build_alt_titles(rng: random.Random, cfg: GenerationConfig, count: int, n_points: Optional[int] = None) -> List[str]:
    n = n_points if n_points else pick_list_count(cfg)
    t = cfg.topic.title()
    dur = cfg.length_seconds
    variants = [
        f"{n} {t} Tips in {dur}s",
        f"{t}: {n} Fast Wins",
        f"{t} — {n} Things You Need Now",
        f"{t} in {dur}s: {n} Tricks",
        f"{t} Starter Pack ({n} moves)",
        f"{t}: Do These {n} First",
    ] if cfg.type == "listicle" else [
        f"{t} Meme: It Just Works",
        f"When {t} Hits Different",
        f"POV: You Finally Get {t}",
        f"{t} Explained Poorly (Meme)",
    ]
    rng.shuffle(variants)
    out = []
    for v in variants:
        if v not in out:
            out.append(v)
        if len(out) >= count:
            break
    # pad if needed
    while len(out) < count:
        out.append(f"{t} — Quick Take {len(out)+1}")
    return out[:count]


def build_description(rng: random.Random, cfg: GenerationConfig, n_points: Optional[int] = None) -> str:
    t = cfg.topic
    n = n_points if n_points else pick_list_count(cfg)
    if cfg.type == "listicle":
        body = f"A fast {n}-tip breakdown on {t} with practical, no-fluff examples."
    else:
        body = f"An absurd meme take on {t} with a vivid, scroll-stopping visual."
    plat = "TikTok & Shorts" if cfg.platform == "both" else ("TikTok" if cfg.platform == "tiktok" else "YouTube Shorts")
    cta = " Like, save, and share if helpful." if cfg.include_cta else ""
    return f"{body} Made for {plat} viewers in under {cfg.length_seconds}s.{cta}"


def build_keywords(rng: random.Random, cfg: GenerationConfig) -> List[str]:
    t = cfg.topic.lower()
    base = [t, f"{t} tips", f"{t} tricks", f"{t} guide", f"{t} hack", f"{t} basics", f"{t} tutorial"]
    platform_words = []
    if cfg.platform in ("tiktok", "both"):
        platform_words += ["tiktok", "fyp", "tiktok tips"]
    if cfg.platform in ("youtube", "both"):
        platform_words += ["youtube shorts", "shorts", "how to"]
    type_words = ["listicle", "quick tips"] if cfg.type == "listicle" else ["meme", "funny", "absurd"]
    tone_words = {"educational": ["learn", "explain"], "hype": ["viral", "trending"], "curious": ["did you know"], "playful": ["fun"], "sarcastic": ["hot take"]}.get(cfg.tone, [])
    pool = list(dict.fromkeys(base + platform_words + type_words + tone_words))
    rng.shuffle(pool)
    # ensure 8-12 keywords
    need = max(8, min(12, len(pool)))
    return pool[:need]


def compress_to_budget(lines: List[str], budget_words: int) -> List[str]:
    # Heuristic: trim lines until total within budget; shorten long lines.
    def count_words(s: str) -> int:
        return max(0, len(s.strip().split()))

    total = sum(count_words(l) for l in lines)
    if total <= budget_words:
        return lines

    # First pass: shorten lines by removing examples
    trimmed = []
    for l in lines:
        if " Example:" in l and total > budget_words:
            before, _ = l.split(" Example:", 1)
            reduction = count_words(l) - count_words(before)
            total -= reduction
            trimmed.append(before)
        else:
            trimmed.append(l)
    lines = trimmed
    if total <= budget_words:
        return lines

    # Second pass: drop the least critical middle points for listicles
    # Keep hook (0) and CTA (last)
    if len(lines) >= 4:
        middle_idx = list(range(1, len(lines) - 1))
        i = 0
        while total > budget_words and i < len(middle_idx):
            idx = middle_idx[i]
            total -= count_words(lines[idx])
            lines[idx] = ""
            i += 1
        lines = [l for l in lines if l]

    # Final pass: hard truncate words in the longest line
    if total > budget_words and lines:
        # find longest line
        longest_i = max(range(len(lines)), key=lambda i: count_words(lines[i]))
        words = lines[longest_i].split()
        keep = max(5, budget_words - (total - len(words)))
        lines[longest_i] = " ".join(words[:keep]) + "…"

    return lines


def compress_preserve_points(lines: List[str], budget_words: int) -> List[str]:
    # Trim while preserving numbered list items like "1) ...".
    def count_words(s: str) -> int:
        return max(0, len(s.strip().split()))

    def is_point(s: str) -> bool:
        return bool(re.match(r"^\s*\d+[\).:-]", s))

    total = sum(count_words(l) for l in lines)
    if total <= budget_words:
        return lines

    # Remove example clauses first
    trimmed = []
    for l in lines:
        if " Example:" in l and total > budget_words:
            before, _ = l.split(" Example:", 1)
            total -= count_words(l) - count_words(before)
            trimmed.append(before)
        else:
            trimmed.append(l)
    lines = trimmed
    if total <= budget_words:
        return lines

    # Drop CTA if present
    if lines and (lines[-1].lower().startswith("cta:") or lines[-1].lower().startswith("follow") or lines[-1].lower().startswith("like ")):
        total -= count_words(lines[-1])
        lines = lines[:-1]
        if total <= budget_words:
            return lines

    # Truncate longest non-numbered lines first
    for _ in range(3):
        if total <= budget_words:
            break
        candidates = [i for i, l in enumerate(lines) if not is_point(l)] or list(range(len(lines)))
        longest_i = max(candidates, key=lambda i: count_words(lines[i]))
        words = lines[longest_i].split()
        if len(words) <= 6:
            continue
        keep = max(6, int(len(words) * 0.75))
        total -= len(words) - keep
        lines[longest_i] = " ".join(words[:keep]) + "…"

    # Final absolute truncate
    if total > budget_words and lines:
        longest_i = max(range(len(lines)), key=lambda i: count_words(lines[i]))
        words = lines[longest_i].split()
        keep = max(5, budget_words - (total - len(words)))
        lines[longest_i] = " ".join(words[:keep]) + "…"

    return lines


def build_broll_prompts(points: List[str], topic: str, cfg: GenerationConfig) -> List[str]:
    if not cfg.include_broll_prompts:
        return []
    prompts = []
    for p in points:
        key = topic.title()
        if "Example:" in p:
            prompts.append(f"B‑roll: close‑ups of {key} with on‑screen captions highlighting key phrase.")
        else:
            prompts.append(f"B‑roll: quick cuts of {key}, bold kinetic text.")
    return prompts


def timestamp_beats(lines: List[str], cfg: GenerationConfig) -> List[Dict[str, Any]]:
    # Estimate timestamps by proportional word share within total
    wpm = cfg.wpm or estimate_wpm(cfg)
    total_words = sum(len(l.split()) for l in lines) or 1
    total_time = cfg.length_seconds
    beats = []
    elapsed = 0.0
    for l in lines:
        share = len(l.split()) / total_words
        dur = max(0.6, share * total_time)
        beats.append({
            "start": round(elapsed, 2),
            "end": round(min(cfg.length_seconds, elapsed + dur), 2),
            "line": l,
        })
        elapsed += dur
    # Ensure final end equals length_seconds
    if beats:
        beats[-1]["end"] = cfg.length_seconds
    return beats


def generate_listicle(cfg: GenerationConfig, rng: random.Random) -> Dict[str, Any]:
    n = pick_list_count(cfg)
    hook = build_hook_lines(rng, cfg.topic, cfg)
    points = build_listicle_points(rng, cfg.topic, cfg, n)
    cta = build_cta_lines(rng, cfg)
    lines = hook + points + cta
    budget = target_word_budget(cfg)
    lines = compress_preserve_points(lines, budget)
    broll = build_broll_prompts(points, cfg.topic, cfg)
    beats = timestamp_beats(lines, cfg)
    title = f"{n} {cfg.topic.title()} Tips in {cfg.length_seconds}s"
    meta_rng = random.Random((cfg.seed or 0) + 17)
    return {
        "type": "listicle",
        "title": title,
        "topic": cfg.topic,
        "lines": lines,
        "beats": beats,
        "broll_prompts": broll,
        "cta_included": cfg.include_cta,
        "word_budget": target_word_budget(cfg),
        "alt_titles": build_alt_titles(meta_rng, cfg, 3, n),
        "description": build_description(meta_rng, cfg, n),
        "keywords": build_keywords(meta_rng, cfg),
    }


def generate_absurd_meme(cfg: GenerationConfig, rng: random.Random) -> Dict[str, Any]:
    absurd_pairs = [
        ("a raccoon in a business suit", "closing a startup funding round"),
        ("a cat as a project manager", "scrum standup with pigeons"),
        ("an ancient Roman", "discovering a smartphone and rage‑quitting"),
        ("a wizard", "debugging JavaScript with literal spells"),
        ("a potato", "winning a cooking competition by doing nothing"),
        ("a rubber duck", "giving life advice in a boardroom"),
    ]
    style_mods = [
        "hyper‑realistic, dramatic lighting",
        "MS Paint energy, chaotic",
        "vintage meme style, Impact font",
        "pixel art, 16‑bit",
        "comic panel, bold inks",
    ]
    subject, scenario = rand_choice(rng, absurd_pairs)
    style = rand_choice(rng, style_mods)
    image_prompt = f"{subject} {scenario}, about {cfg.topic}; {style}."

    hook = rand_choice(rng, [
        f"POV: {cfg.topic} finally makes sense.",
        f"When {cfg.topic} hits different…",
        f"Me explaining {cfg.topic} to my friends:",
    ])

    beats_text = [
        hook,
        f"Image: {image_prompt}",
        rand_choice(rng, [
            "Wait for it…",
            "Plot twist incoming.",
            "It gets worse.",
            "Tell me I’m wrong.",
        ]),
    ]

    if cfg.include_cta:
        beats_text.append(rand_choice(rng, [
            "Follow for more cursed truths.",
            "Like if you felt this.",
            "Comment your version of this meme.",
        ]))

    budget = target_word_budget(cfg)
    lines = compress_to_budget(beats_text, budget)
    beats = timestamp_beats(lines, cfg)

    meta_rng = random.Random((cfg.seed or 0) + 23)
    return {
        "type": "meme",
        "title": f"Absurd {cfg.topic.title()} Meme in {cfg.length_seconds}s",
        "topic": cfg.topic,
        "image_prompt": image_prompt,
        "lines": lines,
        "beats": beats,
        "cta_included": cfg.include_cta,
        "word_budget": target_word_budget(cfg),
        "alt_titles": build_alt_titles(meta_rng, cfg, 3),
        "description": build_description(meta_rng, cfg),
        "keywords": build_keywords(meta_rng, cfg),
    }


def to_text(script: Dict[str, Any], cfg: GenerationConfig) -> str:
    out = []
    out.append(f"Title: {script['title']}")
    out.append(f"Topic: {script['topic']}")
    if script.get("type") == "meme" and script.get("image_prompt"):
        out.append(f"Image Prompt: {script['image_prompt']}")
    out.append("")
    if script.get("alt_titles"):
        out.append("Alt Titles:")
        for t in script["alt_titles"]:
            out.append(f"- {t}")
        out.append("")
    if script.get("description"):
        out.append("Description:")
        out.append(script["description"])
        out.append("")
    if script.get("keywords"):
        out.append("Keywords:")
        out.append(", ".join(script["keywords"]))
        out.append("")
    out.append("Script:")
    for b in script.get("beats", []):
        out.append(f"[{b['start']:.2f}-{b['end']:.2f}s] {b['line']}")
    return "\n".join(out)


def to_markdown(script: Dict[str, Any], cfg: GenerationConfig) -> str:
    title = script.get("title", "Short Script")
    topic = script.get("topic", cfg.topic)
    lines = script.get("beats", [])
    parts = [f"# {title}", "", f"Topic: {topic}"]
    if script.get("type") == "meme" and script.get("image_prompt"):
        parts += ["", f"> Image Prompt: {script['image_prompt']}"]
    if script.get("alt_titles"):
        parts += ["", "## Alt Titles"]
        for t in script["alt_titles"]:
            parts.append(f"- {t}")
    if script.get("description"):
        parts += ["", "## Description", script["description"]]
    if script.get("keywords"):
        parts += ["", "## Keywords", ", ".join(script["keywords"])]
    parts += ["", "## Script"]
    for b in lines:
        parts.append(f"- [{b['start']:.2f}–{b['end']:.2f}s] {b['line']}")
    return "\n".join(parts)


def generate_script(cfg: GenerationConfig) -> Dict[str, Any]:
    # If LLM is requested, surface errors instead of falling back
    if cfg.engine == "llm":
        data = generate_with_llm(cfg)
    else:
        rng = random.Random(cfg.seed)
        data = (
            generate_listicle(cfg, rng)
            if cfg.type == "listicle"
            else generate_absurd_meme(cfg, rng)
        )

    if cfg.format == "json":
        return data
    else:
        # Include both text and markdown representations for convenience
        return {**data, "text": to_text(data, cfg), "markdown": to_markdown(data, cfg)}


# =============== LLM backend ===============
import json
import os
import urllib.request
import urllib.error


def _default_provider_from_env() -> Optional[str]:
    # Prefer OpenRouter if key provided; otherwise Ollama if running locally
    if os.environ.get("OPENROUTER_API_KEY"):
        return "openrouter"
    if os.environ.get("OLLAMA_BASE_URL") or True:
        # Assume Ollama might be available locally; user can adjust
        return "ollama"
    return None


def _provider_config(cfg: GenerationConfig) -> Dict[str, Any]:
    provider = cfg.provider or _default_provider_from_env() or "ollama"
    if provider == "openrouter":
        return {
            "name": "openrouter",
            "api_base": cfg.api_base or "https://openrouter.ai/api/v1",
            "model": cfg.model or "meta-llama/llama-3.1-8b-instruct:free",
            "api_key": cfg.api_key or os.environ.get("OPENROUTER_API_KEY"),
        }
    elif provider == "ollama":
        return {
            "name": "ollama",
            "api_base": cfg.api_base or os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            "model": cfg.model or os.environ.get("OLLAMA_MODEL", "llama3.1"),
            "api_key": None,
        }
    else:
        # Custom-compatible OpenAI-style base
        return {
            "name": provider,
            "api_base": cfg.api_base or os.environ.get("API_BASE"),
            "model": cfg.model or os.environ.get("MODEL", "llama3.1"),
            "api_key": cfg.api_key or os.environ.get("API_KEY"),
        }


def _llm_chat(provider: Dict[str, Any], messages: List[Dict[str, str]], debug: bool = False) -> str:
    name = provider["name"]
    base = provider["api_base"]
    model = provider["model"]

    if name == "openrouter":
        if not provider.get("api_key"):
            raise RuntimeError("OPENROUTER_API_KEY is missing. Set it via env or --api-key.")
        url = f"{base}/chat/completions"
        payload = {
            "model": model,
            "messages": messages,
            "temperature": 0.8,
        }
        req = urllib.request.Request(url, method="POST")
        req.add_header("Content-Type", "application/json")
        req.add_header("Authorization", f"Bearer {provider['api_key']}")
        req.add_header("HTTP-Referer", "https://local-script-creator")
        req.add_header("X-Title", "Script Creator")
        data = json.dumps(payload).encode("utf-8")
        try:
            with urllib.request.urlopen(req, data=data, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
                if debug:
                    print(f"[DEBUG] OpenRouter request -> {url}\nModel: {model}\nPayload chars: {len(data)}", file=sys.stderr)
                    print(f"[DEBUG] OpenRouter response (first 800 chars):\n{raw[:800]}", file=sys.stderr)
                body = json.loads(raw)
        except urllib.error.HTTPError as he:
            msg = he.read().decode("utf-8", errors="ignore") if hasattr(he, "read") else str(he)
            raise RuntimeError(f"OpenRouter HTTP {he.code}: {msg}")
        except urllib.error.URLError as ue:
            raise RuntimeError(f"Network error contacting OpenRouter: {ue.reason}")
        return body["choices"][0]["message"]["content"]

    if name == "ollama":
        url = f"{base.rstrip('/')}/api/chat"
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.7},
        }
        req = urllib.request.Request(url, method="POST")
        req.add_header("Content-Type", "application/json")
        data = json.dumps(payload).encode("utf-8")
        try:
            with urllib.request.urlopen(req, data=data, timeout=120) as resp:
                raw = resp.read().decode("utf-8")
                if debug:
                    print(f"[DEBUG] Ollama request -> {url}\nModel: {model}\nPayload chars: {len(data)}", file=sys.stderr)
                    print(f"[DEBUG] Ollama response (first 800 chars):\n{raw[:800]}", file=sys.stderr)
                body = json.loads(raw)
        except urllib.error.URLError as ue:
            raise RuntimeError(
                "Could not reach Ollama at "
                + base
                + ". Ensure 'ollama serve' is running and the model is pulled (e.g., 'ollama pull "
                + model
                + "')."
            )
        return body.get("message", {}).get("content", "")

    # Fallback: OpenAI-compatible
    url = f"{base}/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "temperature": 0.8,
    }
    req = urllib.request.Request(url, method="POST")
    req.add_header("Content-Type", "application/json")
    if provider.get("api_key"):
        req.add_header("Authorization", f"Bearer {provider['api_key']}")
    data = json.dumps(payload).encode("utf-8")
    try:
        with urllib.request.urlopen(req, data=data, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            if debug:
                print(f"[DEBUG] Provider request -> {url}\nModel: {model}\nPayload chars: {len(data)}", file=sys.stderr)
                print(f"[DEBUG] Provider response (first 800 chars):\n{raw[:800]}", file=sys.stderr)
            body = json.loads(raw)
    except urllib.error.HTTPError as he:
        msg = he.read().decode("utf-8", errors="ignore") if hasattr(he, "read") else str(he)
        raise RuntimeError(f"Provider HTTP {he.code}: {msg}")
    except urllib.error.URLError as ue:
        raise RuntimeError(f"Network error contacting provider at {base}: {ue.reason}")
    return body["choices"][0]["message"]["content"]


def _build_llm_messages(cfg: GenerationConfig) -> List[Dict[str, str]]:
    list_count = pick_list_count(cfg)
    system = (
        "You are a top-tier short-form video scriptwriter for TikTok and YouTube Shorts. "
        "You optimize hooks, clarity, retention, and concise language. "
        "Always return STRICT JSON ONLY with keys: title (string), lines (array of strings), alt_titles (array of 3 strings), description (string), keywords (array of 8-12 strings)"
        + (", image_prompt (string)" if cfg.type == "meme" else "")
        + ". Do not include timestamps or explanations. No markdown, no code fences."
    )

    style = f"platform={cfg.platform}; tone={cfg.tone}; audience={cfg.audience}; language={cfg.language}"
    if cfg.type == "listicle":
        user = (
            f"Create a {list_count}-point listicle script about '{cfg.topic}'. Duration target: {cfg.length_seconds}s. "
            f"Return JSON with 'title' and 'lines'. 'lines' MUST be exactly {list_count + 1} or {list_count + 2} items in this order: "
            f"1) A hook line starting with 'HOOK:'. 2) Exactly {list_count} numbered items labeled '1) ...' through '{list_count}) ...'. "
            f"3) Optionally one CTA line starting with 'CTA:' as the last line. Each line is ONE sentence, ≤ 16 words, no emojis, no hashtags. "
            f"Also include: 'alt_titles' (3 strong alternatives), a concise 'description', and 8–12 'keywords' aiding discoverability. Style: {style}."
        )
    else:
        user = (
            f"Create an absurd meme script about '{cfg.topic}' with a vivid image description. "
            f"Duration target: {cfg.length_seconds}s. Use 3–5 short beats. Include an 'image_prompt' field describing the meme image. "
            f"Keep it funny and a bit surreal; avoid being mean. Also include 'alt_titles' (3), 'description', and 8–12 'keywords'. Style: {style}."
        )
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


def _extract_json(s: str) -> Dict[str, Any]:
    s = s.strip()
    # Strip fences if present
    if s.startswith("```"):
        s = s.split("```", 2)[1]
    # Find first { and last }
    start = s.find("{")
    end = s.rfind("}")
    if start != -1 and end != -1 and end > start:
        s = s[start : end + 1]
    try:
        return json.loads(s)
    except Exception:
        # Try to coerce simple arrays
        return {"title": "", "lines": [s]}


def generate_with_llm(cfg: GenerationConfig) -> Dict[str, Any]:
    provider = _provider_config(cfg)
    messages = _build_llm_messages(cfg)
    raw = _llm_chat(provider, messages, debug=cfg.debug)
    data = _extract_json(raw)

    title = data.get("title") or (
        f"{pick_list_count(cfg)} {cfg.topic.title()} Tips" if cfg.type == "listicle" else f"{cfg.topic.title()} Meme"
    )
    lines = [str(x).strip() for x in data.get("lines", []) if str(x).strip()]
    
    if cfg.type == "listicle":
        rng = random.Random(cfg.seed)
        lines = _shape_listicle_lines_llm(lines, pick_list_count(cfg), cfg, rng)
    if not lines:
        # fallback minimal lines
        lines = [f"{cfg.topic.title()} in {cfg.length_seconds}s", build_mini_fact(random.Random(cfg.seed or 0), cfg.topic, cfg.audience)]

    # Fit to budget and timestamp
    budget = target_word_budget(cfg)
    if cfg.type == "listicle":
        lines = compress_preserve_points(lines, budget)
    else:
        lines = compress_to_budget(lines, budget)
    beats = timestamp_beats(lines, cfg)

    # Metadata fallbacks if missing
    meta_rng = random.Random((cfg.seed or 0) + 31)
    alt_titles = data.get("alt_titles") or build_alt_titles(meta_rng, cfg, 3)
    description = data.get("description") or build_description(meta_rng, cfg)
    keywords = data.get("keywords") or build_keywords(meta_rng, cfg)

    payload: Dict[str, Any] = {
        "type": cfg.type,
        "title": title,
        "topic": cfg.topic,
        "lines": lines,
        "beats": beats,
        "cta_included": cfg.include_cta,
        "word_budget": budget,
        "provider": provider["name"],
        "model": provider.get("model"),
        "alt_titles": alt_titles,
        "description": description,
        "keywords": keywords,
    }

    if cfg.type == "meme":
        if data.get("image_prompt"):
            payload["image_prompt"] = str(data["image_prompt"])[:400]

    return payload


def _shape_listicle_lines_llm(raw_lines: List[str], n: int, cfg: GenerationConfig, rng: random.Random) -> List[str]:
    hook = None
    points: Dict[int, str] = {}
    cta = None

    for l in raw_lines:
        s = l.strip()
        if s.lower().startswith("hook:") and not hook:
            hook = s
            continue
        if s.lower().startswith("cta:"):
            cta = s
            continue
        m = re.match(r"^\s*(\d+)[\).:-]\s*(.+)$", s)
        if m:
            idx = int(m.group(1))
            text = m.group(2).strip()
            if 1 <= idx <= n and idx not in points and text:
                points[idx] = f"{idx}) {text}"

    if not hook:
        hook = f"HOOK: {build_hook_lines(rng, cfg.topic, cfg)[0]}"

    ordered = []
    for i in range(1, n + 1):
        if i in points:
            ordered.append(points[i])
        else:
            filler = build_listicle_points(rng, cfg.topic, cfg, 1)[0]
            filler = re.sub(r"^\s*\d+[\).:-]\s*", "", filler)
            ordered.append(f"{i}) {filler}")

    if cfg.include_cta and not cta:
        cta = f"CTA: {build_cta_lines(rng, cfg)[0]}"

    return [hook] + ordered + ([cta] if cta else [])
