import argparse
import json
import sys
from .generator import GenerationConfig, generate_script


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="script-creator",
        description="Generate short-form video scripts for TikTok/YouTube Shorts",
    )
    p.add_argument("length", type=int, help="Video length in seconds")
    p.add_argument("topic", type=str, help="Topic of the video")
    p.add_argument(
        "--type",
        choices=["listicle", "meme"],
        default="listicle",
        help="Script type",
    )
    p.add_argument(
        "--platform",
        choices=["tiktok", "youtube", "both"],
        default="both",
        help="Target platform",
    )
    p.add_argument(
        "--tone",
        choices=["educational", "hype", "curious", "playful", "sarcastic"],
        default="curious",
        help="Voice/tone",
    )
    p.add_argument(
        "--audience",
        choices=["general", "tech", "finance", "health", "gaming", "creator"],
        default="general",
        help="Audience niche for subtle tailoring",
    )
    p.add_argument("--list-count", type=int, choices=[3, 5], help="Number of list items (listicle)")
    p.add_argument("--no-cta", action="store_true", help="Exclude call-to-action")
    p.add_argument("--no-captions", action="store_true", help="Exclude caption suggestions")
    p.add_argument("--no-broll", action="store_true", help="Exclude B-roll prompts")
    p.add_argument("--seed", type=int, help="Random seed for reproducibility")
    p.add_argument("--wpm", type=int, help="Words per minute delivery speed")
    p.add_argument("--format", choices=["text", "json", "markdown"], default="text", help="Output format")
    # Engine + provider options
    p.add_argument("--engine", choices=["heuristic", "llm"], help="Use local heuristics or an LLM")
    p.add_argument("--provider", choices=["openrouter", "ollama"], help="LLM provider (if --engine llm)")
    p.add_argument("--model", help="Model name (provider specific)")
    p.add_argument("--api-base", dest="api_base", help="Override API base URL")
    p.add_argument("--api-key", dest="api_key", help="Explicit API key (if required)")
    p.add_argument("--debug", action="store_true", help="Print provider request/response diagnostics to stderr")
    # File output
    p.add_argument("--out", help="Write output to this file path (inferred extension if missing)")
    p.add_argument("--out-dir", dest="out_dir", help="Write output to this directory with an auto-named file")
    return p


def main(argv=None) -> int:
    p = build_parser()
    args = p.parse_args(argv)

    cfg = GenerationConfig(
        length_seconds=args.length,
        topic=args.topic,
        type=args.type,  # type: ignore
        platform=args.platform,  # type: ignore
        tone=args.tone,  # type: ignore
        audience=args.audience,  # type: ignore
        include_cta=not args.no_cta,
        include_captions=not args.no_captions,
        include_broll_prompts=not args.no_broll,
        list_count=args.list_count,
        seed=args.seed,
        wpm=args.wpm,
        format=args.format,  # type: ignore
        engine=args.engine or ("llm" if (args.provider or args.api_key or args.api_base) else "heuristic"),
        provider=args.provider,
        model=args.model,
        api_base=args.api_base,
        api_key=args.api_key,
        debug=bool(args.debug),
    )

    try:
        result = generate_script(cfg)
    except Exception as e:
        provider = args.provider or "auto"
        model = args.model or "default"
        msg = (
            f"LLM error: {e}\n"
            f"Provider: {provider}, Model: {model}.\n"
            "Hints: For OpenRouter, ensure OPENROUTER_API_KEY is set. For Ollama, run 'ollama serve' and pull the model."
        )
        print(msg, file=sys.stderr)
        return 2

    # Decide content by format
    if args.format == "json":
        content = json.dumps(result, ensure_ascii=False, indent=2)
        ext = ".json"
    elif args.format == "markdown":
        content = result["markdown"]  # type: ignore
        ext = ".md"
    else:
        content = result["text"]  # type: ignore
        ext = ".md"

    # Write to file if requested
    out_path = None
    if args.out:
        import os
        out_path = args.out
        # If path looks like a directory, create a filename
        if os.path.isdir(out_path):
            out_path = os.path.join(out_path, _auto_filename(cfg, ext, result, out_path))
        # Add extension if not present
        if not os.path.splitext(out_path)[1]:
            out_path = out_path + ext
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)
    elif args.out_dir:
        import os
        os.makedirs(args.out_dir, exist_ok=True)
        out_path = os.path.join(args.out_dir, _auto_filename(cfg, ext, result, args.out_dir))
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(content)

    # Print to stdout as well
    print(content)
    if out_path:
        import sys
        print(f"Wrote: {out_path}", file=sys.stderr)

    return 0


def _auto_filename(cfg: GenerationConfig, ext: str, result: dict, directory: str) -> str:
    import os, re

    def slugify(s: str) -> str:
        s = s.lower().strip()
        s = re.sub(r"\s+", "-", s)
        s = re.sub(r"[^a-z0-9\-]", "", s)
        return s or "x"

    topic_slug = slugify(cfg.topic)
    model_or_engine = (result.get("model") if isinstance(result, dict) else None) or cfg.model or cfg.engine or "heuristic"
    tone_slug = slugify(str(cfg.tone))
    model_slug = slugify(str(model_or_engine))
    base = f"{topic_slug}_{cfg.type}_{tone_slug}_{model_slug}"
    # ensure uniqueness by appending _{counter} if exists
    filename = f"{base}{ext}"
    counter = 1
    while os.path.exists(os.path.join(directory, filename)):
        filename = f"{base}_{counter}{ext}"
        counter += 1
    return filename


if __name__ == "__main__":
    raise SystemExit(main())
