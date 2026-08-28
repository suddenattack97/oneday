# -*- coding: utf-8 -*-
"""날짜 정보 + 운세 + 피드 이미지 JSON API (stdin/argv)."""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))

from calendar_kr import describe_day
from fortune import compose_batch
from image_gen import generate_images, WIDTH, HEIGHT

OUT_DIR = ROOT / "output"
GENERATOR = "compositional"
IMAGE_BACKEND = "procedural-poster"
IMAGE_BACKEND_NOTE = (
    "이 머신에는 GPU가 없고(Intel Xeon CPU 8코어, RAM 16GB), "
    "torch/diffusers/FLUX/SD가 설치되어 있지 않아 대화형 확산 모델은 비현실적입니다. "
    "Pillow+NumPy 절차적 포스터 합성으로 1080×1350 피드를 만듭니다. "
    "프롬프트는 날짜 의미로부터 자동 작성되며 이미지 레이아웃·팔레트·모티프에 반영됩니다."
)


def parse_date(s: str) -> date:
    return datetime.strptime(s, "%Y-%m-%d").date()


def probe_llm() -> str:
    """로컬 LLM 경로가 있으면 표시만. 키 요청 없음."""
    try:
        import urllib.request
        req = urllib.request.Request("http://127.0.0.1:11434/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=0.4) as r:
            if r.status == 200:
                return "ollama"
    except Exception:
        pass
    return "none"


def handle(payload: dict) -> dict:
    action = payload.get("action") or payload.get("cmd") or "generate"
    date_s = payload.get("date") or date.today().isoformat()
    count = int(payload.get("count") or 1)
    want_images = payload.get("images", True)
    d = parse_date(date_s)
    day = describe_day(d)

    result = {
        "ok": True,
        "action": action,
        "generator": GENERATOR,
        "llm": probe_llm(),
        "image_backend": IMAGE_BACKEND,
        "image_backend_note": IMAGE_BACKEND_NOTE,
        "image_size": {"width": WIDTH, "height": HEIGHT},
        "day": day,
        "fortunes": [],
        "images": [],
    }

    if action in ("day_info", "info"):
        return result

    if action in ("generate", "fortunes", "all"):
        result["fortunes"] = compose_batch(day, count)

    if action in ("generate", "images", "all") and want_images:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        imgs = generate_images(day, count, str(OUT_DIR))
        result["images"] = imgs

    if action == "fortunes":
        result["images"] = []
    if action == "images":
        result["fortunes"] = result.get("fortunes") or []
        if not result["fortunes"]:
            result["fortunes"] = compose_batch(day, count)

    return result


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="하루의 결 — 날짜 운세·피드 이미지 백엔드")
    p.add_argument("--date", help="YYYY-MM-DD")
    p.add_argument("--count", type=int, default=3)
    p.add_argument("--action", default="generate", help="generate|day_info|fortunes|images")
    p.add_argument("--no-images", action="store_true")
    p.add_argument("--json", action="store_true", help="stdin JSON 요청")
    args = p.parse_args(argv)

    if args.json or (not sys.stdin.isatty() and not args.date):
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
        if args.date:
            payload.setdefault("date", args.date)
        if "count" not in payload:
            payload["count"] = args.count
        payload.setdefault("action", args.action)
        if args.no_images:
            payload["images"] = False
        out = handle(payload)
    else:
        payload = {
            "action": args.action,
            "date": args.date or date.today().isoformat(),
            "count": args.count,
            "images": not args.no_images,
        }
        out = handle(payload)

    json.dump(out, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
    return 0 if out.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
