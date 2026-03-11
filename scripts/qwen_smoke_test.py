#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


def mask_secret(secret: str, keep: int = 4) -> str:
    if not secret:
        return "<empty>"
    if len(secret) <= keep * 2:
        return "*" * len(secret)
    return f"{secret[:keep]}...{secret[-keep:]}"


def load_env(env_file: Path | None) -> None:
    if env_file:
        load_dotenv(env_file)
    else:
        load_dotenv()


def resolve_config(model_override: str | None) -> tuple[str, str, str]:
    api_key = (os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "ollama").strip()
    base_url = (os.getenv("LLM_BASE_URL") or os.getenv("OPENAI_BASE_URL") or "http://localhost:11434/v1").strip()
    model = (model_override or os.getenv("LLM_MODEL_ID") or os.getenv("OPENAI_MODEL") or "qwen3-coder-next:latest").strip()
    return api_key, base_url, model


def call_qwen(api_key: str, base_url: str, model: str, timeout: float) -> dict:
    kwargs: dict[str, object] = {
        "api_key": api_key,
        "timeout": timeout,
        "max_retries": 0,
    }
    if base_url:
        kwargs["base_url"] = base_url

    client = OpenAI(**kwargs)
    messages = [
        {
            "role": "system",
            "content": "You are a strict JSON assistant. Always return JSON.",
        },
        {
            "role": "user",
            "content": "Return JSON with keys: status, provider, timestamp.",
        },
    ]

    started = time.perf_counter()
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0,
            response_format={"type": "json_object"},
        )
    except Exception:
        resp = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0,
        )
    elapsed = time.perf_counter() - started

    content = (resp.choices[0].message.content or "").strip()
    return {
        "elapsed_seconds": round(elapsed, 3),
        "raw_content": content,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Ollama/OpenAI-compatible API smoke test")
    parser.add_argument("--env-file", type=Path, default=Path(".env"), help="Path to env file (default: .env)")
    parser.add_argument("--model", default=None, help="Optional model override")
    parser.add_argument("--timeout", type=float, default=30.0, help="API timeout seconds")
    args = parser.parse_args()

    env_file = args.env_file if args.env_file and args.env_file.exists() else None
    load_env(env_file)
    api_key, base_url, model = resolve_config(args.model)

    print("[CONFIG]")
    print(f"  env_file={env_file if env_file else '<dotenv default or none>'}")
    print(f"  model={model}")
    print(f"  base_url={base_url or '<default>'}")
    print(f"  api_key={mask_secret(api_key)}")

    if not api_key:
        print("[ERROR] Missing API key: set LLM_API_KEY or OPENAI_API_KEY", file=sys.stderr)
        return 2

    try:
        result = call_qwen(api_key=api_key, base_url=base_url, model=model, timeout=args.timeout)
    except Exception as exc:
        print("[ERROR] Request failed", file=sys.stderr)
        print(f"  type={type(exc).__name__}", file=sys.stderr)
        print(f"  detail={exc}", file=sys.stderr)
        return 1

    content = result["raw_content"]
    print("[SUCCESS]")
    print(f"  elapsed_seconds={result['elapsed_seconds']}")
    print(f"  raw_content={content}")

    try:
        parsed = json.loads(content)
        print("  parsed_json=true")
        print(f"  keys={sorted(parsed.keys())}")
    except Exception:
        print("  parsed_json=false")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
