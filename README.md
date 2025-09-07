Script Creator — Shorts Script Generator

Generate tight, platform-aware scripts for TikTok and YouTube Shorts without external APIs. It fits content to your target video length and includes hooks, listicle beats, meme image prompts, and optional CTAs.

Quickstart
- Python 3.9+
- Run: `python -m script_creator.cli 30 "morning routines" --type listicle --platform tiktok --tone hype`

CLI Usage
- `length` (int): video length in seconds
- `topic` (str): the topic
- `--type` listicle|meme (default: listicle)
- `--platform` tiktok|youtube|both (default: both)
- `--tone` educational|hype|curious|playful|sarcastic (default: curious)
- `--audience` general|tech|finance|health|gaming|creator (default: general)
- `--list-count` 3|5: override for listicle count
- `--no-cta`: omit call to action
- `--no-captions`: omit caption suggestions (reserved)
- `--no-broll`: omit B‑roll prompts in JSON
- `--seed <int>`: deterministic output
- `--wpm <int>`: speaking speed override
- `--format` text|json (default: text)

Examples
- Listicle, 30s TikTok:
  `python -m script_creator.cli 30 "productivity hacks" --type listicle --platform tiktok --tone curious --seed 42`

- Meme, 20s YouTube Short:
  `python -m script_creator.cli 20 "debugging" --type meme --platform youtube --tone playful --seed 7 --format text`

What it Generates
- Title: concise auto-title including topic and duration
- Script: timestamped lines fitted to your word budget
- Listicle: 3–5 punchy points with optional mini-examples
- Meme: absurd image prompt + short beat script
- Optional CTA tuned to platform
- Optional B‑roll prompt suggestions (in JSON)

How Timing Fits Length
- The tool estimates a delivery speed (WPM) from platform + tone, reserves margin, and compresses lines if needed (drops examples, trims points, or truncates the longest line) to fit the word budget.

Programmatic Use
You can import the generator directly:

```python
from script_creator import generate_script, GenerationConfig

cfg = GenerationConfig(length_seconds=30, topic="ai prompts", type="listicle", platform="tiktok", tone="hype", seed=1, format="json")
data = generate_script(cfg)
```

Notes
- No network calls; deterministic with `--seed`.
- You can tune `--wpm` if you speak faster/slower.
- Output aims to be short-form-native with hooks, fast beats, and platform-savvy CTAs.

