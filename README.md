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
- `--format` markdown|text|json (default: text)
- `--engine` heuristic|llm (default: heuristic unless provider/env is set)
- `--provider` openrouter|ollama (for `--engine llm`)
- `--model` provider-specific model name
- `--api-base` override API base URL
- `--api-key` explicit API key (if needed)
- `--debug` print provider diagnostics (request size and response snippet) to stderr
- `--out <file>` write output to a specific file (extension inferred)
- `--out-dir <dir>` write output into a directory with an auto-named file
  - Auto name format: `{topic}_{type}_{tone}_{model|engine}{ext}`; if a file exists, `_1`, `_2`, … is appended

Examples
- Listicle, 30s TikTok:
  `python3 -m script_creator.cli 30 "productivity hacks" --type listicle --platform tiktok --tone curious --seed 42`

- Meme, 20s YouTube Short:
  `python3 -m script_creator.cli 20 "debugging" --type meme --platform youtube --tone playful --seed 7 --format text`

- Listicle with LLM (OpenRouter free model):
  1) Create an OpenRouter key (some models have a free tier).
  2) Export your key: `export OPENROUTER_API_KEY=sk_...`
  3) Run: `python3 -m script_creator.cli 30 "ai agents" --type listicle --engine llm --provider openrouter --model meta-llama/llama-3.1-8b-instruct:free`

- Listicle with local Ollama (free, no API key):
  1) Install Ollama and pull a model: `ollama pull llama3.1`
  2) Run the CLI: `python3 -m script_creator.cli 30 "home workouts" --engine llm --provider ollama --model llama3.1`

- Save as Markdown into `gen_scripts/`:
  `python3 -m script_creator.cli 30 "ai agents" --type listicle --engine llm --provider openrouter --model meta-llama/llama-3.1-8b-instruct:free --format markdown --out-dir gen_scripts`
  or specify a file: `python3 -m script_creator.cli 30 "ai agents" --type listicle --format markdown --out gen_scripts/ai-agents-1.md`

What it Generates
- Title: concise auto-title including topic and duration
- Alt titles: 3 alternative title suggestions
- Description: a concise summary optimized for Shorts/TikTok
- Keywords: 8–12 discoverability keywords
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

Using an LLM provider
- OpenRouter (some free models): set `OPENROUTER_API_KEY`, then pass `--engine llm --provider openrouter`. Default model: `meta-llama/llama-3.1-8b-instruct:free`.
- Ollama (local, free): ensure Ollama is running (`ollama serve`), then pass `--engine llm --provider ollama --model llama3.1`. Customize base URL with `export OLLAMA_BASE_URL=http://localhost:11434`.

LLM behavior
- The LLM returns JSON `{ title, lines[, image_prompt] }`. The tool post-processes to fit your time budget and adds timestamps.

Troubleshooting
- Show diagnostics: append `--debug` to print request/response snippets.
- OpenRouter: ensure `OPENROUTER_API_KEY` is set. If you see HTTP 401/403/429, check your key or model access.
- Ollama: ensure `ollama serve` is running and the model is pulled (`ollama pull llama3.1`).
