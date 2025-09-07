import argparse
import json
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
    p.add_argument("--format", choices=["text", "json"], default="text", help="Output format")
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
    )

    result = generate_script(cfg)

    if args.format == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(result["text"])  # type: ignore

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

