import math
import random
from dataclasses import dataclass, asdict
from typing import List, Literal, Optional, Dict, Any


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
    format: Literal["text", "json"] = "text"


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
    lines = compress_to_budget(lines, budget)
    broll = build_broll_prompts(points, cfg.topic, cfg)
    beats = timestamp_beats(lines, cfg)
    title = f"{n} {cfg.topic.title()} Tips in {cfg.length_seconds}s"
    return {
        "type": "listicle",
        "title": title,
        "topic": cfg.topic,
        "lines": lines,
        "beats": beats,
        "broll_prompts": broll,
        "cta_included": cfg.include_cta,
        "word_budget": target_word_budget(cfg),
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

    return {
        "type": "meme",
        "title": f"Absurd {cfg.topic.title()} Meme in {cfg.length_seconds}s",
        "topic": cfg.topic,
        "image_prompt": image_prompt,
        "lines": lines,
        "beats": beats,
        "cta_included": cfg.include_cta,
        "word_budget": target_word_budget(cfg),
    }


def to_text(script: Dict[str, Any], cfg: GenerationConfig) -> str:
    out = []
    out.append(f"Title: {script['title']}")
    out.append(f"Topic: {script['topic']}")
    if script.get("type") == "meme" and script.get("image_prompt"):
        out.append(f"Image Prompt: {script['image_prompt']}")
    out.append("")
    out.append("Script:")
    for b in script.get("beats", []):
        out.append(f"[{b['start']:.2f}-{b['end']:.2f}s] {b['line']}")
    return "\n".join(out)


def generate_script(cfg: GenerationConfig) -> Dict[str, Any]:
    rng = random.Random(cfg.seed)
    if cfg.type == "listicle":
        data = generate_listicle(cfg, rng)
    else:
        data = generate_absurd_meme(cfg, rng)

    if cfg.format == "json":
        return data
    else:
        # Also include text for convenience
        return {**data, "text": to_text(data, cfg)}

