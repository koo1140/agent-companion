#!/usr/bin/env python3
"""Companion — let your agent ask another AI.

Usage (from an agent, as a tool call):
    python main.py "your prompt"
    python main.py "describe this" --attach photo.jpg
    python main.py "a red fox, watercolor" --mode file
    python main.py "translate to French: hello" --model some-model --extra '{"temperature": 0}'

Output contract (designed for agents):
    direct mode : the result text is printed to stdout, nothing else.
    file mode   : the absolute path of the saved file is printed to stdout.
    errors      : a clear message on stderr, exit code 1.
"""

import argparse
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from config import CONFIG  # noqa: E402
import provider as providers  # noqa: E402
from provider import ProviderError, Result  # noqa: E402


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="companion",
        description="Inference any AI model through the provider configured in config.py.",
    )
    p.add_argument("prompt", help="The prompt / instruction to send to the model.")
    p.add_argument("--provider", help="Override config.py provider name.")
    p.add_argument("--model", help="Override config.py model id.")
    p.add_argument("--mode", choices=["direct", "file"],
                   help="direct: print result. file: save result, print its path.")
    p.add_argument("--attach", action="append", default=[], metavar="PATH",
                   help="Attach a local file (image/audio/...); repeatable.")
    p.add_argument("--out", metavar="PATH",
                   help="file mode: exact output path (otherwise auto-named in output_dir).")
    p.add_argument("--extra", metavar="JSON",
                   help='JSON object merged into cfg["extra"], e.g. \'{"size": "1024x1024"}\'.')
    return p.parse_args()


def build_cfg(args: argparse.Namespace) -> dict:
    cfg = dict(CONFIG)
    cfg["extra"] = dict(CONFIG.get("extra", {}))
    if args.provider:
        cfg["provider"] = args.provider
    if args.model:
        cfg["model"] = args.model
    if args.mode:
        cfg["mode"] = args.mode
    if args.extra:
        try:
            overrides = json.loads(args.extra)
        except json.JSONDecodeError as e:
            sys.exit(f"--extra is not valid JSON: {e}")
        if not isinstance(overrides, dict):
            sys.exit("--extra must be a JSON object, e.g. '{\"temperature\": 0.2}'")
        cfg["extra"].update(overrides)
    return cfg


def save_result(result: Result, cfg: dict, prompt: str, out: str | None) -> Path:
    if out:
        path = Path(out)
        if not path.is_absolute():
            path = HERE / path
    else:
        out_dir = Path(cfg.get("output_dir") or "outputs")
        if not out_dir.is_absolute():
            out_dir = HERE / out_dir
        out_dir.mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", prompt[:40]).strip("-").lower() or "result"
        path = out_dir / f"{time.strftime('%Y%m%d-%H%M%S')}-{slug}{result.extension()}"
    path.parent.mkdir(parents=True, exist_ok=True)
    if result.data is not None:
        path.write_bytes(result.data)
    else:
        path.write_text(result.text or "", encoding="utf-8")
    return path


def main() -> None:
    args = parse_args()
    cfg = build_cfg(args)

    for a in args.attach:
        if not Path(a).is_file():
            sys.exit(f"Attachment not found: {a}")

    try:
        fn = providers.get(cfg["provider"])
        result = fn(args.prompt, cfg, args.attach)
    except ProviderError as e:
        sys.exit(f"companion error: {e}")

    if not isinstance(result, Result):
        sys.exit("companion error: provider returned a non-Result value; "
                 "return provider.Result(text=...) or Result(data=..., mime=...).")

    if cfg["mode"] == "direct":
        if result.text is not None:
            print(result.text)
        else:
            sys.exit(
                "companion error: modality mismatch — the provider returned binary "
                f"data ({result.mime or 'unknown type'}) which cannot be printed. "
                "Re-run with --mode file to save it and get the path."
            )
    else:
        path = save_result(result, cfg, args.prompt, args.out)
        print(str(path))


if __name__ == "__main__":
    main()
