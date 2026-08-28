# -*- coding: utf-8 -*-
"""날짜 의미 기반 자동 프롬프트 + 1080×1350 로컬 절차적 밈 포스터."""
from __future__ import annotations

import hashlib
import json
import math
import os
import uuid
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

WIDTH, HEIGHT = 1080, 1350

FONT_SANS_B = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 1)
FONT_SANS_R = ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 1)
FONT_SERIF_B = ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 1)
FONT_SERIF_R = ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 1)

PALETTES = {
    "설날": [(196, 30, 30), (250, 230, 180), (20, 18, 16), (212, 160, 40), (250, 248, 242)],
    "설날 연휴": [(196, 30, 30), (250, 230, 180), (20, 18, 16), (212, 160, 40), (250, 248, 242)],
    "추석": [(40, 28, 18), (232, 196, 110), (248, 236, 210), (140, 80, 30), (90, 110, 70)],
    "추석 연휴": [(40, 28, 18), (232, 196, 110), (248, 236, 210), (140, 80, 30), (90, 110, 70)],
    "성탄절": [(20, 70, 40), (180, 30, 36), (245, 240, 230), (200, 160, 70), (30, 30, 30)],
    "광복절": [(20, 40, 120), (180, 30, 40), (250, 250, 250), (20, 20, 20), (230, 200, 80)],
    "삼일절": [(25, 45, 110), (190, 40, 45), (245, 245, 242), (30, 30, 32), (210, 180, 90)],
    "개천절": [(30, 50, 90), (200, 160, 60), (245, 240, 230), (80, 30, 30), (20, 20, 20)],
    "한글날": [(28, 26, 24), (244, 236, 220), (160, 40, 40), (70, 90, 80), (40, 40, 38)],
    "어린이날": [(250, 90, 80), (80, 170, 230), (255, 210, 70), (80, 200, 140), (30, 30, 40)],
    "현충일": [(20, 35, 55), (230, 230, 228), (90, 90, 95), (40, 55, 70), (180, 180, 175)],
    "부처님오신날": [(250, 120, 40), (255, 220, 140), (90, 30, 20), (40, 80, 60), (250, 245, 235)],
    "밸런타인데이": [(140, 20, 50), (245, 160, 180), (255, 245, 247), (90, 20, 40), (220, 80, 100)],
    "화이트데이": [(250, 250, 252), (200, 220, 235), (90, 110, 130), (230, 180, 200), (40, 40, 50)],
    "빼빼로데이": [(70, 40, 30), (220, 170, 120), (40, 25, 20), (250, 230, 210), (150, 80, 50)],
    "근로자의 날": [(30, 70, 90), (230, 90, 50), (245, 240, 230), (20, 30, 40), (200, 160, 60)],
    "정월대보름": [(30, 24, 18), (240, 210, 120), (180, 40, 30), (80, 90, 50), (250, 240, 210)],
    "단오": [(40, 90, 55), (240, 230, 160), (180, 50, 40), (20, 40, 28), (250, 245, 220)],
    "칠석": [(20, 24, 70), (240, 200, 90), (180, 80, 160), (10, 12, 40), (250, 240, 230)],
    "만우절": [(250, 210, 40), (40, 40, 45), (240, 70, 80), (30, 140, 160), (255, 255, 245)],
    "default_spring": [(70, 140, 110), (250, 230, 200), (220, 90, 80), (30, 50, 45), (245, 245, 240)],
    "default_summer": [(20, 90, 140), (250, 210, 70), (240, 80, 70), (15, 40, 60), (230, 245, 250)],
    "default_autumn": [(140, 60, 30), (230, 170, 80), (40, 30, 24), (90, 110, 60), (250, 240, 220)],
    "default_winter": [(30, 50, 80), (220, 230, 240), (180, 70, 70), (20, 22, 28), (245, 248, 250)],
}

WEEKDAY_PALETTES = {
    "월요일": [(40, 50, 70), (220, 225, 230), (180, 70, 60), (20, 22, 28), (240, 240, 238)],
    "화요일": [(50, 80, 120), (240, 200, 90), (30, 40, 55), (200, 90, 70), (245, 240, 230)],
    "수요일": [(70, 90, 80), (240, 220, 180), (160, 50, 50), (30, 40, 38), (250, 248, 240)],
    "목요일": [(90, 60, 110), (230, 210, 160), (30, 28, 40), (200, 100, 80), (245, 240, 250)],
    "금요일": [(36, 48, 64), (176, 192, 208), (88, 108, 128), (18, 22, 30), (230, 236, 240)],
    "토요일": [(250, 120, 80), (40, 30, 50), (255, 220, 90), (80, 180, 200), (20, 20, 28)],
    "일요일": [(250, 240, 220), (180, 80, 70), (90, 120, 90), (40, 35, 32), (230, 200, 160)],
}

STYLES = [
    "editorial magazine cover",
    "bold instagram card news poster",
    "korean dancheong geometric collage",
    "swiss typography with hanji texture",
    "high-end meme, sticker and tape collage",
    "risograph overprint, grainy ink",
    "cinematic still, oversized type",
    "folk-modern 한복 silhouette abstract",
    "moonlit 보름달 poster",
    "stamp and seal 도장 composition",
    "impact-font meme bars, luxury print",
    "comic sunburst and sticker bomb",
    "xerox punk poster, neon friday",
]

MEME_LAYOUTS = [
    "impact-bars",
    "sticker-bomb",
    "card-news",
    "xerox-poster",
    "neon-night",
    "comic-burst",
    "magazine-cover",
    "moon-disk",
]

FRIDAY_PALETTES = [
    {
        "name": "neon-bulgeum",
        "mood": "hot",
        "colors": [(18, 12, 48), (255, 45, 120), (255, 210, 40), (8, 8, 22), (90, 230, 255)],
    },
    {
        "name": "slate-evening",
        "mood": "cool",
        "colors": [(36, 48, 64), (176, 192, 208), (88, 108, 128), (18, 22, 30), (230, 236, 240)],
    },
    {
        "name": "hanji-dusk",
        "mood": "quiet",
        "colors": [(48, 42, 36), (236, 220, 192), (150, 96, 70), (26, 22, 18), (246, 240, 228)],
    },
    {
        "name": "late-gold",
        "mood": "quiet",
        "colors": [(42, 36, 26), (206, 168, 92), (96, 72, 46), (22, 18, 14), (244, 234, 210)],
    },
    {
        "name": "blue-hour",
        "mood": "cool",
        "colors": [(22, 36, 58), (132, 164, 196), (68, 92, 122), (12, 18, 32), (218, 228, 236)],
    },
    {
        "name": "ink-paper",
        "mood": "quiet",
        "colors": [(38, 36, 34), (242, 234, 218), (120, 70, 58), (22, 20, 18), (210, 198, 178)],
    },
]

WEEKDAY_EN = {
    "월요일": "Monday", "화요일": "Tuesday", "수요일": "Wednesday",
    "목요일": "Thursday", "금요일": "Friday", "토요일": "Saturday", "일요일": "Sunday",
}

WEEKDAY_VIBE = {
    "월요일": "blue-monday fluorescent office, stubborn start, coffee steam",
    "화요일": "speed picking up, inbox geometry, mid-tempo navy",
    "수요일": "hump-day fulcrum, split screen, half-done week",
    "목요일": "promises overlapping, dusk purple, almost-friday itch",
    "금요일": [
        "late-week gold light, open office window, cicada dusk",
        "quiet last-weekday desk, folded calendar page",
        "city evening bus stop, takeout bag, not-yet-weekend",
        "불금 neon night, payday-eve gold streak, weekend gate",
        "rooftop sunset over empty chairs",
        "hanji texture with a single neon stripe",
    ],
    "토요일": "calendar-off time, saturated leisure, late brunch light",
    "일요일": "soft reset, warm paper, tomorrow waiting quietly",
}

MONTH_VIBE = {
    1: "empty white paper, cold sun, new-year breath",
    2: "late frost, seollal-adjacent red-gold if holiday else grey thaw",
    3: "soil waking, yellow forsythia, windy light",
    4: "leaves before flowers, spring dust, pale green",
    5: "green flooding the window, children's day balloons if tagged",
    6: "humid light before monsoon, heavy air",
    7: "seeking shade, long noon, ice and fan",
    8: "late summer after 처서, heat haze, cicada, sunset, melting ice",
    9: "grain and moon ripening, first cool night",
    10: "high sky, hangul strokes, dry wind in alleys",
    11: "collar up, persimmon, early dusk",
    12: "indoor steam and lights, long night",
}


def _font(spec, size: int) -> ImageFont.FreeTypeFont:
    path, index = spec
    return ImageFont.truetype(path, size=size, index=index)


def _rng(seed_text: str):
    import random
    h = hashlib.sha256(seed_text.encode()).hexdigest()
    return random.Random(int(h[:16], 16)), h, uuid.uuid4().hex


def _season_key(month: int) -> str:
    if month in (3, 4, 5):
        return "default_spring"
    if month in (6, 7, 8):
        return "default_summer"
    if month in (9, 10, 11):
        return "default_autumn"
    return "default_winter"


def _palette_for(day_info: dict[str, Any], rng, pal_spec: dict | None = None) -> list[tuple[int, int, int]]:
    names = [t["name"] for t in day_info.get("tags", [])]
    key = None
    for n in names:
        if n in PALETTES:
            key = n
            break
    keep_order = False
    if pal_spec and pal_spec.get("colors"):
        base = list(pal_spec["colors"])
        keep_order = pal_spec.get("mood") in ("cool", "quiet", "hot")
    elif key is None:
        season = PALETTES[_season_key(day_info["month"])]
        if day_info["weekday"] == "금요일":
            spec = pal_spec or rng.choice(FRIDAY_PALETTES)
            base = list(spec["colors"])
            keep_order = True
        else:
            week = WEEKDAY_PALETTES.get(day_info["weekday"], season)
            base = [week[0], week[1], season[1], week[2], week[3]]
    else:
        base = list(PALETTES[key])
    out = []
    jitter = 10 if keep_order else 16
    for r, g, b in base:
        j = rng.randint(-jitter, jitter)
        out.append((
            max(0, min(255, r + j)),
            max(0, min(255, g + j)),
            max(0, min(255, b + j)),
        ))
    if not keep_order:
        rng.shuffle(out)
    return out



FRIDAY_SLOGANS = [
    "금요", "금빛", "OFF", "주말전", "한주끝", "금요밤", "불금", "금요일", "금",
    "평일끝", "LAST", "창가", "접힘", "막날", "DUSK", "한주",
]
QUIET_FRIDAY_SLOGANS = [s for s in FRIDAY_SLOGANS if "금" not in s]
QUIET_SEAL_TEXTS = ["한", "休", "紙", "平", "끝", "夕"]
FRIDAY_MOTIFS = [
    "neon 불금 arrow",
    "office clock at 18:00",
    "gold weekend gate over hanji",
    "city night bus stop",
    "empty office chair at dusk",
    "rooftop sunset over desks",
    "folded calendar page and cicada",
    "streetlight and takeout bag",
    "cassette and magenta stripe",
    "desk lamp and late-summer window",
    "subway strap and dusk gold",
    "open window and weekend wind",
]

# Quiet palettes must not carry these — they read as 불금 even on hanji/ink.
HOT_FRIDAY_MOTIFS = frozenset({"neon 불금 arrow", "office clock at 18:00"})
HOT_FRIDAY_SLOGANS = frozenset({"금요밤", "불금"})
HOT_FRIDAY_STICKERS = frozenset({"불금", "금요밤", "퇴근", "18시"})
# Mild Friday 금-family still shouts "Friday stamp" on quiet hanji/ink.
GEUM_FAMILY = ("금빛", "금요", "금요리듬", "금요일", "금요밤", "불금")

_RECENT_MOTIFS: deque[str] = deque(maxlen=18)
_RECENT_SLOGANS: deque[str] = deque(maxlen=18)
_MOTIF_MEM_NAME = ".recent_motifs.json"


def _motif_mem_path(out_dir: str | None = None) -> Path:
    base = Path(out_dir) if out_dir else Path(__file__).resolve().parent.parent / "output"
    return base / _MOTIF_MEM_NAME


def _load_recent_motifs(out_dir: str | None = None) -> None:
    path = _motif_mem_path(out_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            motifs, slogans = data, []
        else:
            motifs = data.get("motifs", [])
            slogans = data.get("slogans", [])
        _RECENT_MOTIFS.clear()
        _RECENT_SLOGANS.clear()
        for m in motifs[-18:]:
            if isinstance(m, str) and m:
                _RECENT_MOTIFS.append(m)
        for s in slogans[-18:]:
            if isinstance(s, str) and s:
                _RECENT_SLOGANS.append(s)
    except Exception:
        pass


def _save_recent_motifs(out_dir: str | None = None) -> None:
    path = _motif_mem_path(out_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "motifs": list(_RECENT_MOTIFS),
            "slogans": list(_RECENT_SLOGANS),
        }
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _remember_motif(motif: str) -> None:
    if motif:
        _RECENT_MOTIFS.append(motif)


def _remember_slogan(slogan: str) -> None:
    if slogan:
        _RECENT_SLOGANS.append(slogan)


def _take_fresh(pool: list[str], n: int, rng, recent: deque | None = None,
                avoid_last: int | None = None) -> list[str]:
    """Unique picks that skip recent memory; fall back to oldest, not the last batch."""
    pool = list(dict.fromkeys(pool))
    n = max(0, min(n, len(pool)))
    recent_list = list(recent if recent is not None else _RECENT_MOTIFS)
    recent_set = set(recent_list)
    avoid = max(int(avoid_last if avoid_last is not None else min(n, 3)), 1)
    last_n = set(recent_list[-avoid:]) if recent_list else set()
    fresh = [m for m in pool if m not in recent_set]
    rng.shuffle(fresh)
    older = []
    for m in recent_list:
        if m in pool and m not in last_n and m not in fresh and m not in older:
            older.append(m)
    leftover = [m for m in pool if m not in fresh and m not in older]
    last_items = [m for m in leftover if m in last_n]
    mid = [m for m in leftover if m not in last_n]
    return (fresh + older + mid + last_items)[:n]


def _hot_friday_sticker(word: str) -> bool:
    w = word or ""
    return any(tok in w for tok in HOT_FRIDAY_STICKERS)


def _contains_geum(word: str) -> bool:
    """True for 금 / 금빛 / 금요 / 금요리듬 / 금요일 / 불금 family."""
    w = word or ""
    if not w:
        return False
    if w == "금" or w.startswith("금"):
        return True
    return any(tok in w for tok in GEUM_FAMILY) or "금" in w


def _quiet_blocked_sticker(word: str) -> bool:
    return _hot_friday_sticker(word) or _contains_geum(word)


def _assign_friday_pair(count: int, pals: list[dict], rng) -> tuple[list[str], list[str]]:
    """Motif + slogan unique in-batch, skipping recent memory; quiet pals never get hot 불금 cues (motifs, slogans, and sticker words)."""
    extra = min(len(FRIDAY_MOTIFS), count + 4)
    motifs_pool = _take_fresh(list(FRIDAY_MOTIFS), extra, rng, avoid_last=count)
    slogans_pool = _take_fresh(list(FRIDAY_SLOGANS), min(len(FRIDAY_SLOGANS), count + 4), rng, recent=_RECENT_SLOGANS, avoid_last=count)
    motifs = motifs_pool[:count]
    slogans = slogans_pool[:count]
    m_swap = motifs_pool[count:]
    s_swap = slogans_pool[count:]
    quiet_m = [m for m in FRIDAY_MOTIFS if m not in HOT_FRIDAY_MOTIFS]
    quiet_s = [s for s in FRIDAY_SLOGANS if not _contains_geum(s)]
    pal_list = list(pals) if pals else [{}] * count
    while len(pal_list) < count:
        pal_list.append({})
    for i in range(count):
        mood = (pal_list[i] or {}).get("mood")
        if mood != "quiet":
            continue
        if motifs[i] in HOT_FRIDAY_MOTIFS:
            swapped = False
            for j, m in enumerate(m_swap):
                if m not in HOT_FRIDAY_MOTIFS:
                    motifs[i], m_swap[j] = m_swap[j], motifs[i]
                    swapped = True
                    break
            if not swapped:
                for j in range(count):
                    if j == i:
                        continue
                    if (pal_list[j] or {}).get("mood") != "quiet" and motifs[j] not in HOT_FRIDAY_MOTIFS:
                        motifs[i], motifs[j] = motifs[j], motifs[i]
                        swapped = True
                        break
            if not swapped:
                alt = [m for m in quiet_m if m not in motifs]
                motifs[i] = rng.choice(alt or quiet_m)
        if _contains_geum(slogans[i]) or slogans[i] in HOT_FRIDAY_SLOGANS:
            swapped = False
            for j, s in enumerate(s_swap):
                if not _contains_geum(s) and s not in HOT_FRIDAY_SLOGANS:
                    slogans[i], s_swap[j] = s_swap[j], slogans[i]
                    swapped = True
                    break
            if not swapped:
                for j in range(count):
                    if j == i:
                        continue
                    if (pal_list[j] or {}).get("mood") != "quiet" and not _contains_geum(slogans[j]):
                        slogans[i], slogans[j] = slogans[j], slogans[i]
                        swapped = True
                        break
            if not swapped:
                alt = [s for s in quiet_s if s not in slogans]
                slogans[i] = rng.choice(alt or quiet_s)
    return motifs, slogans


def _day_shouted(day_info: dict[str, Any], layout: str, slogan: str | None, giant: str | None) -> bool:
    wd = day_info.get("weekday") or ""
    marks = [wd, wd[:2] if len(wd) >= 2 else wd]
    text = f"{slogan or ''} {giant or ''}"
    if layout in ("neon-night", "comic-burst", "sticker-bomb", "impact-bars"):
        return True
    return any(m and m in text for m in marks)


EN_FOOTERS = frozenset(WEEKDAY_EN.values()) | {"LAST WEEKDAY"}


def _footer_options(day_info: dict[str, Any], layout: str, slogan: str | None, giant: str | None,
                    palette_mood: str | None = None) -> list[str]:
    wd = day_info["weekday"]
    kind = day_info["kind_label"]
    date_s = f"{day_info['month']}.{day_info['day']:02d}"
    shouted = _day_shouted(day_info, layout, slogan, giant)
    if wd == "금요일":
        opts = [
            "",
            date_s,
            "한 주의 끝",
            "평일의 마지막",
            "금요 오후",
            kind,
            f"{day_info['month']}월의 금",
        ]
        if not shouted:
            opts.append(f"{wd} · {kind}")
        if palette_mood == "quiet":
            opts = [o for o in opts if not _contains_geum(o)]
    else:
        opts = [f"{wd} · {kind}", date_s, kind, ""]
    return [o for o in opts if o not in EN_FOOTERS]


def _pick_footer(rng, options: list[str], used: set | None = None) -> str:
    fresh = [o for o in options if used is None or o not in used]
    if not fresh:
        fresh = list(options) or [""]
    choice = rng.choice(fresh)
    if used is not None:
        used.add(choice)
    return choice


def _day_slogan(day_info: dict[str, Any], rng=None, used: set | None = None) -> str:
    names = [t["name"] for t in day_info.get("tags", [])]
    wd = day_info["weekday"]
    if "설날" in names:
        return "새해 복"
    if "추석" in names:
        return "한가위"
    if "성탄절" in names:
        return "MERRY"
    if "광복절" in names or "삼일절" in names:
        return "독립"
    if "어린이날" in names:
        return "오늘만"
    if "한글날" in names:
        return "가나다"
    if "밸런타인데이" in names or "화이트데이" in names:
        return "♥ DAY"
    if wd == "금요일":
        pool = [s for s in FRIDAY_SLOGANS if not used or s not in used]
        if not pool:
            pool = list(FRIDAY_SLOGANS)
        if rng is not None:
            choice = rng.choice(pool)
        else:
            choice = pool[0]
        if used is not None:
            used.add(choice)
        return choice
    if wd == "월요일":
        return "월요"
    if wd == "토요일":
        return "토요"
    if wd == "일요일":
        return "일요"
    return day_info["headline"][:4]


def write_image_prompt(
    day_info: dict[str, Any],
    seed_text: str,
    layout: str | None = None,
    slogan: str | None = None,
    motif: str | None = None,
) -> str:
    rng, _, _ = _rng(seed_text + ":prompt")
    tags = day_info.get("tags") or []
    names = ", ".join(t["name"] for t in tags) if tags else day_info["weekday"]
    notes = " / ".join(t.get("note", "") for t in tags[:2] if t.get("note"))
    style = rng.choice(STYLES)
    layout = layout or rng.choice(MEME_LAYOUTS)
    extra = rng.choice([
        "film grain, rich shadow, 4:5 portrait poster",
        "tactile paper, ink stamp, gold foil accent",
        "hard light, bold negative space, meme caption area kept empty at center-lower third",
        "overprinted shapes, neon sticker stars, washi tape",
        "fog and moonlight, oversized serif date",
        "confetti geometry, playful but luxury",
        "minimal temple roof line, modern sans date",
        "halftone dots, xerox poster, premium print",
        "impact meme bars, thick korean type, sticker burst",
        "comic radial burst, speech-bubble stickers, high contrast",
    ])
    motif_pool = [
        "taegeuk swirl abstracted",
        "full moon disk",
        "hanok lattice window",
        "crane silhouette",
        "lotus and lantern",
        "magpie and persimmon",
        "ribbon and wax seal",
        "mountain ridge 산수",
        "rain and umbrella",
        "books and hangul strokes",
        "hearts as geometric tiles",
        "fireworks as dots",
        "rice cake steam",
        "soldier's white flower 흰 국화",
        "children's balloons",
        "type as architecture",
        "neon 불금 arrow",
        "melting ice and sun disk",
        "cicada and sunset stripe",
        "office clock at 18:00",
    ]
    wd = day_info["weekday"]
    month = day_info["month"]
    tagset = {t["name"] for t in tags}
    if motif is None:
        biased = []
        if wd == "금요일":
            biased += list(FRIDAY_MOTIFS)
        if month in (7, 8):
            biased += ["melting ice and sun disk", "cicada and sunset stripe"]
        if month in (9, 10) or "추석" in tagset:
            biased += ["full moon disk", "rice cake steam"]
        if {"광복절", "삼일절", "개천절"} & tagset:
            biased += ["taegeuk swirl abstracted"]
        if "설날" in tagset or "설날 연휴" in tagset:
            biased += ["ribbon and wax seal", "magpie and persimmon"]
        if "어린이날" in tagset:
            biased += ["children's balloons"]
        if "한글날" in tagset:
            biased += ["books and hangul strokes"]
        if "성탄절" in tagset:
            biased += ["fireworks as dots"]
        if "밸런타인데이" in tagset or "화이트데이" in tagset:
            biased += ["hearts as geometric tiles"]
        pool = biased or motif_pool
        blocked = set(_RECENT_MOTIFS)
        fresh = [m for m in pool if m not in blocked]
        motif = rng.choice(fresh or pool)
    weekday_en = WEEKDAY_EN[wd]
    if slogan is None:
        slogan = _day_slogan(day_info, rng)
    vibe_src = WEEKDAY_VIBE.get(wd, "")
    vibe = rng.choice(vibe_src) if isinstance(vibe_src, list) else vibe_src
    mvibe = MONTH_VIBE.get(month, "")
    prompt = (
        f"High-end 4:5 Instagram MEME poster, 1080x1350, about WHAT DAY IT IS: "
        f"{day_info['year']}-{day_info['month']:02d}-{day_info['day']:02d}, "
        f"{day_info['weekday']} ({weekday_en}), 의미: {names}. {notes} "
        f"Day vibe: {vibe}. Season: {mvibe}. Graphic slogan: {slogan}. "
        f"Visual style: {style}. Motif: {motif}. Layout: {layout}. {extra}. "
        f"Korean editorial meme design, no logos of real brands, leave a clean lower-center area "
        f"for later text overlay. Cinematic color grade, sharp graphic shapes, "
        f"luxury meme energy, not clip-art. Background art only, do not bake the final caption."
    )
    return prompt


def _parse_layout(prompt: str, rng) -> str:
    for lay in MEME_LAYOUTS:
        if f"Layout: {lay}" in prompt:
            return lay
    p = prompt.lower()
    if "impact" in p:
        return "impact-bars"
    if "sticker" in p:
        return "sticker-bomb"
    if "card news" in p or "instagram card" in p:
        return "card-news"
    if "xerox" in p or "risograph" in p:
        return "xerox-poster"
    if "neon" in p or "불금" in prompt:
        return "neon-night"
    if "comic" in p or "sunburst" in p:
        return "comic-burst"
    if "moon" in p or "보름달" in prompt:
        return "moon-disk"
    return rng.choice(MEME_LAYOUTS)


def _slogan_from_prompt(prompt: str, day_info: dict[str, Any], rng) -> str:
    marker = "Graphic slogan: "
    if marker in prompt:
        rest = prompt.split(marker, 1)[1]
        return rest.split(".", 1)[0].strip() or _day_slogan(day_info, rng)
    return _day_slogan(day_info, rng)


def _motif_from_prompt(prompt: str) -> str:
    marker = "Motif: "
    if marker in prompt:
        rest = prompt.split(marker, 1)[1]
        return rest.split(".", 1)[0].strip()
    return ""


def _gradient(w, h, c1, c2, axis="v"):
    img = np.zeros((h, w, 3), dtype=np.float32)
    if axis == "v":
        t = np.linspace(0, 1, h)[:, None]
        for i in range(3):
            img[:, :, i] = c1[i] * (1 - t) + c2[i] * t
    elif axis == "h":
        t = np.linspace(0, 1, w)[None, :]
        for i in range(3):
            img[:, :, i] = c1[i] * (1 - t) + c2[i] * t
    else:
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy = w / 2, h / 2
        r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
        t = np.clip(r / (0.75 * max(w, h)), 0, 1)
        for i in range(3):
            img[:, :, i] = c1[i] * (1 - t) + c2[i] * t
    return img


def _mesh(w, h, colors, rng):
    img = np.zeros((h, w, 3), dtype=np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    acc = np.zeros((h, w), dtype=np.float32)
    for c in colors:
        cx = rng.uniform(0, w)
        cy = rng.uniform(0, h)
        s = rng.uniform(280, 900)
        wgt = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * s * s))
        for i in range(3):
            img[:, :, i] += wgt * c[i]
        acc += wgt
    acc = np.maximum(acc, 1e-6)
    img /= acc[:, :, None]
    return img


def _sunburst(w, h, c1, c2, rays=18, rot=0.0):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    ang = np.arctan2(yy - h * 0.42, xx - w * 0.5) + rot
    stripe = (np.sin(ang * rays) > 0).astype(np.float32)
    img = np.zeros((h, w, 3), dtype=np.float32)
    for i in range(3):
        img[:, :, i] = c1[i] * (1 - stripe) + c2[i] * stripe
    return img


def _grain(img: np.ndarray, rng, amount=12):
    noise = rng.normal(0, amount, img.shape[:2])
    for i in range(3):
        img[:, :, i] = np.clip(img[:, :, i] + noise, 0, 255)
    return img


def _halftone(img: np.ndarray, scale=7):
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    lum = img.mean(axis=2) / 255.0
    rad = (1.0 - lum) * (scale * 0.48)
    dx = (xx % scale) - scale / 2.0
    dy = (yy % scale) - scale / 2.0
    dots = (dx * dx + dy * dy) < (rad * rad)
    out = img.copy()
    out[dots] = out[dots] * 0.35
    return out


def _pil(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def _draw_taegeuk(draw: ImageDraw.ImageDraw, cx, cy, r, red, blue):
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=red)
    draw.pieslice([cx - r, cy - r, cx + r, cy + r], 0, 180, fill=blue)
    draw.ellipse([cx - r // 2, cy - r, cx + r // 2, cy], fill=red)
    draw.ellipse([cx - r // 2, cy, cx + r // 2, cy + r], fill=blue)
    rr = max(8, r // 6)
    draw.ellipse([cx - rr, cy - r // 2 - rr, cx + rr, cy - r // 2 + rr], fill=blue)
    draw.ellipse([cx - rr, cy + r // 2 - rr, cx + rr, cy + r // 2 + rr], fill=red)



def _text_size(draw, text, font):
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def _has_cjk(text: str) -> bool:
    return any("\uac00" <= ch <= "\ud7a3" or "\u4e00" <= ch <= "\u9fff" for ch in (text or ""))


def _text_box(x, y, text, font, pad=44, stroke_width=0):
    """Glyph occupancy box. stroke_width is included so stars/seals miss outlines."""
    tmp = Image.new("RGB", (8, 8))
    d = ImageDraw.Draw(tmp)
    sw = int(stroke_width or 0)
    x0, y0, x1, y1 = d.textbbox((x, y), text, font=font, stroke_width=sw)
    extra = 22 if _has_cjk(text) else 0
    pad = pad + sw + extra
    return (x0 - pad, y0 - pad, x1 + pad, y1 + pad)


def _inflate(box, pad):
    return (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)


def _overlap(a, b) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _sun_box(cx, cy, r):
    ext = r + 40 + int(r * 0.2) + 18
    return (cx - ext, cy - ext, cx + ext, cy + ext)


def _moon_box(cx, cy, r):
    return (cx - r - 18, cy - r - 18, cx + r + 18, cy + r + 18)


def _place_circle(rng, occupied, r, y_max=760, allow_fail=False):
    """Find a seal center whose disk stays off occupied glyph/shape boxes."""
    margin = 22
    spots = [
        (960, 170), (900, 250), (980, 340), (840, 640),
        (140, 170), (110, 360), (180, 640), (980, 640),
        (540, 110), (700, 690), (400, 690), (90, 500),
        (990, 500), (80, 250), (1000, 220), (240, 130),
        (820, 130), (640, 200), (1000, 160), (160, 720),
        (920, 720), (500, 720), (80, 720), (1000, 600),
        (70, 90), (1010, 90), (70, 680), (1010, 680),
        (300, 100), (780, 100), (200, 700), (880, 700),
    ]
    rng.shuffle(spots)
    extras = [(rng.randint(70, 1010), rng.randint(90, max(120, y_max - r))) for _ in range(96)]
    grid = [(x, y) for y in range(90, max(120, y_max - r), 28) for x in range(60, 1020, 36)]
    rng.shuffle(grid)
    for try_r in (r, int(r * 0.82), max(52, int(r * 0.68)), 44, 36):
        m = 12 if try_r < 50 else margin
        for cx, cy in spots + extras + grid:
            box = (cx - try_r - m, cy - try_r - m, cx + try_r + m, cy + try_r + m)
            if box[0] < 8 or box[1] < 8 or box[2] > WIDTH - 8 or box[3] > y_max:
                continue
            if any(_overlap(box, o) for o in occupied):
                continue
            return int(cx), int(cy), int(try_r)
    if allow_fail:
        return None
    return WIDTH - 90 - 40, min(y_max - 64, 700), 36


def _umbrella_box(cx, cy, s):
    return (cx - s - 10, cy - s - 10, cx + s + 36, cy + s + 20)


def _luma(c) -> float:
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _contrast_ink(pal, bg):
    """Fully opaque fill + stroke that stays readable on bg."""
    ink = max(pal, key=lambda c: abs(_luma(c) - _luma(bg)))
    if abs(_luma(ink) - _luma(bg)) < 48:
        ink = (250, 248, 240) if _luma(bg) < 128 else (18, 16, 14)
    stroke = (16, 14, 12) if _luma(ink) > 140 else (248, 246, 240)
    return ink, stroke


STICKER_SLOTS = [
    (900, 180), (980, 640), (120, 640), (700, 140), (60, 420),
    (1000, 300), (80, 300), (960, 720), (80, 720), (820, 680),
    (200, 700), (880, 80), (160, 80), (500, 700),
    (240, 520), (840, 520), (540, 80), (100, 200),
]


def _reserve_sticker_slots(rng, occupied, n: int) -> list[tuple[float, float, float, float]]:
    """Hold empty rectangles so scatter cannot starve sticker-bomb."""
    reserved: list[tuple[float, float, float, float]] = []
    slots = list(STICKER_SLOTS)
    rng.shuffle(slots)
    extras = [(rng.randint(90, 990), rng.randint(90, 700)) for _ in range(80)]
    half_w, half_h = 108, 72
    for cx, cy in slots + extras:
        if len(reserved) >= n:
            break
        box = (cx - half_w, cy - half_h, cx + half_w, cy + half_h)
        if box[1] > 760 or box[3] > 800 or box[0] < 8 or box[2] > WIDTH - 8:
            continue
        if any(_overlap(box, o) for o in occupied) or any(_overlap(box, r) for r in reserved):
            continue
        reserved.append(box)
    return reserved


STICKER_BANK = [
    "TODAY", "NOW", "GO", "YES", "HIT", "NEW", "OK", "LUCK",
    "FRESH", "BOLD", "OPEN", "STAY", "NOTE", "KEY", "RISE",
    "KEEP", "SPOT", "MEMO", "PLUS", "ZERO", "WOW", "HEY",
    "오늘", "지금", "바로", "특급", "한정", "필수", "출발",
    "도착", "힌트", "열쇠", "부적", "결심", "한줄", "핵심",
    "실화", "주목", "포착", "기록", "온기", "여백", "신호",
    "결의", "숨결", "한숨", "한잔", "한컷", "포스터", "각인",
    "도장", "찍힘", "열림", "닫힘", "통과", "대기", "출발선",
]

WEEKDAY_STICKERS = {
    "월요일": ["월요", "시작", "커피", "알람", "첫잔"],
    "화요일": ["가속", "화요", "템포", "제목줄"],
    "수요일": ["분수령", "정오", "허들", "수요일"],
    "목요일": ["목요", "거의", "예고", "이글"],
    "금요일": ["금요", "OFF", "금빛", "주말전", "한주끝", "금요밤", "불금", "퇴근",
               "TGIF", "페이데이", "주말문", "데스크", "금요리듬", "마지막평일",
               "창가", "접힘", "평일끝", "한주", "막날", "석양"],
    "토요일": ["토요", "휴일", "브런치", "오프"],
    "일요일": ["일요", "리셋", "내일", "충전"],
}

MONTH_STICKERS = {
    1: ["신년", "흰종이", "첫장"],
    2: ["잔설", "해동", "입춘"],
    3: ["개나리", "바람", "흙"],
    4: ["연초록", "꽃가루", "봄비"],
    5: ["초록", "창가", "단오"],
    6: ["습한빛", "장마앞", "초여름"],
    7: ["한여름", "그늘", "얼음"],
    8: ["늦여름", "처서", "매미", "노을"],
    9: ["결실", "보름", "선선"],
    10: ["높은하늘", "한글", "낙엽"],
    11: ["외투", "감", "초저녁"],
    12: ["실내김", "불빛", "긴밤"],
}


def _sticker_pool(day_info: dict, layout: str, names: list[str], slogan: str | None = None,
                  palette_mood: str | None = None) -> list[str]:
    words: list[str] = []
    def add(w):
        if w and w not in words:
            words.append(str(w))
    quiet = palette_mood == "quiet"
    for w in STICKER_BANK:
        add(w)
    for w in WEEKDAY_STICKERS.get(day_info["weekday"], []):
        if day_info.get("weekday") == "금요일":
            if quiet and _quiet_blocked_sticker(w):
                continue
            if (
                slogan
                and w in ("불금", "금요밤", "퇴근", "페이데이", "TGIF", "18시")
                and not any(tok in slogan for tok in ("불금", "금요밤", "퇴근", "TGIF", "18시"))
            ):
                continue
        add(w)
    for w in MONTH_STICKERS.get(day_info["month"], []):
        add(w)
    add(day_info.get("kind_label"))
    add(f"{day_info['month']}.{day_info['day']:02d}")
    cand_slogan = slogan or _day_slogan(day_info)
    if not (quiet and _quiet_blocked_sticker(cand_slogan)):
        add(cand_slogan)
    short = day_info.get("weekday_short")
    if not (quiet and _quiet_blocked_sticker(short or "")):
        add(short)
    if names:
        add(names[0][:4])
    if layout == "neon-night":
        add("NEON")
        add("불빛")
    elif layout == "comic-burst":
        add("BANG")
        add("펑")
    elif layout == "xerox-poster":
        add("COPY")
        add("인쇄")
    elif layout == "moon-disk":
        add("달")
        add("보름")
    elif layout == "sticker-bomb":
        add("스티커")
        add("부착")
    if day_info["month"] in (6, 7, 8):
        add("HOT")
        add("여름")
    elif day_info["month"] in (12, 1, 2):
        add("COOL")
        add("겨울")
    else:
        add("SEASON")
    if quiet:
        words = [w for w in words if not _quiet_blocked_sticker(w)]
    return words

def _star_pts(cx, cy, r_out, r_in, n=5, rot=-math.pi / 2):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = rot + i * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _paste_rot(base: Image.Image, sticker: Image.Image, cx: int, cy: int, angle: float):
    rot = sticker.rotate(angle, expand=True, resample=Image.BICUBIC)
    x = int(cx - rot.width / 2)
    y = int(cy - rot.height / 2)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(rot, (x, y), rot)
    base.alpha_composite(layer)


def _make_sticker(text: str, fill, ink, font, pad=18, radius=18):
    tmp = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    tw, th = _text_size(td, text, font)
    w, h = tw + pad * 2, th + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=fill)
    d.text((pad, pad - 4), text, font=font, fill=ink)
    return im


def _speech_bubble(text: str, fill, ink, font):
    tmp = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    tw, th = _text_size(td, text, font)
    w, h = tw + 48, th + 56
    im = Image.new("RGBA", (w, h + 28), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=28, fill=fill)
    d.polygon([(36, h - 8), (70, h - 8), (28, h + 26)], fill=fill)
    d.text((24, 16), text, font=font, fill=ink)
    return im


def _draw_sun(d, cx, cy, r, col, rays=12):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    for i in range(rays):
        a = i * (2 * math.pi / rays)
        x1 = cx + math.cos(a) * (r + 8)
        y1 = cy + math.sin(a) * (r + 8)
        x2 = cx + math.cos(a) * (r + 40 + r * 0.2)
        y2 = cy + math.sin(a) * (r + 40 + r * 0.2)
        d.line([(x1, y1), (x2, y2)], fill=col, width=max(6, r // 10))


def _draw_moon(d, cx, cy, r, col, shadow):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    d.ellipse([cx - r + int(r * 0.35), cy - r + int(r * 0.12), cx + r, cy + r - 8], fill=shadow)


def _draw_heart(d, cx, cy, s, col):
    # two circles + triangle
    r = s // 3
    d.ellipse([cx - s // 2, cy - r, cx, cy + r], fill=col)
    d.ellipse([cx, cy - r, cx + s // 2, cy + r], fill=col)
    d.polygon([(cx - s // 2, cy), (cx + s // 2, cy), (cx, cy + s // 2 + 8)], fill=col)


def _draw_umbrella(d, cx, cy, s, col):
    d.pieslice([cx - s, cy - s, cx + s, cy + s // 4], 180, 360, fill=col)
    d.line([(cx, cy), (cx, cy + s)], fill=col, width=6)
    d.arc([cx, cy + s - 18, cx + 28, cy + s + 10], 0, 180, fill=col, width=5)


def _scatter_box(kind: str, x, y, w, h):
    if kind == "star":
        cx, cy = x + w / 2, y + h / 2
        r = min(w, h) / 2
        return (cx - r, cy - r, cx + r, cy + r)
    return (x, y, x + w, y + h)


def render_poster(
    day_info: dict[str, Any],
    prompt: str,
    seed_text: str,
    out_path: str,
    used_stickers: set | None = None,
    palette_spec: dict | None = None,
    used_footers: set | None = None,
) -> dict[str, Any]:
    rng, digest, uid = _rng(seed_text + ":img")
    if palette_spec is None and day_info.get("weekday") == "금요일":
        palette_spec = rng.choice(FRIDAY_PALETTES)
    pal_mood = (palette_spec or {}).get("mood") if isinstance(palette_spec, dict) else None
    pal = _palette_for(day_info, rng, pal_spec=palette_spec)
    c0, c1, c2, c3, c4 = (pal + pal)[:5]
    layout = _parse_layout(prompt, rng)
    names = [t["name"] for t in day_info.get("tags", [])]
    slogan = _slogan_from_prompt(prompt, day_info, rng)
    if pal_mood == "quiet" and _contains_geum(slogan):
        slogan = rng.choice(QUIET_FRIDAY_SLOGANS or ["OFF"])
    motif = _motif_from_prompt(prompt)
    p_low = prompt.lower()
    shape_boxes: list[tuple[float, float, float, float]] = []
    if used_stickers is None:
        used_stickers = set()
    occupied: list[tuple[float, float, float, float]] = []
    glyph_boxes: list[tuple[float, float, float, float]] = []

    if layout == "comic-burst":
        arr = _sunburst(WIDTH, HEIGHT, c0, c1, rays=rng.randint(14, 24), rot=rng.uniform(0, 1))
    elif layout in ("neon-night", "xerox-poster"):
        arr = _gradient(WIDTH, HEIGHT, c0, c3, "v")
    elif layout == "moon-disk":
        arr = _gradient(WIDTH, HEIGHT, c0, c1, "r")
    elif layout == "card-news":
        arr = _gradient(WIDTH, HEIGHT, c4, c0, "v")
    elif layout == "impact-bars":
        arr = _mesh(WIDTH, HEIGHT, pal[:4], rng)
    else:
        arr = _mesh(WIDTH, HEIGHT, pal, rng)
        if rng.random() < 0.5:
            g = _gradient(WIDTH, HEIGHT, c0, c1, rng.choice(["v", "h", "r"]))
            t = rng.uniform(0.25, 0.55)
            arr = arr * (1 - t) + g * t

    if "halftone" in p_low or layout == "xerox-poster":
        arr = _halftone(arr, scale=rng.choice([6, 7, 8, 9]))
    arr = _grain(arr, np.random.default_rng(rng.randint(0, 10**9)), amount=rng.uniform(7, 18))
    im = _pil(arr)
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay, "RGBA")

    # meme chrome / large shapes (keep lower-center  ~ y 780–1100 relatively open)
    if layout == "impact-bars":
        # one heavy meme bar + a thin opposite accent — matching top/bottom reads as a form
        bar_h = rng.randint(112, 150)
        thin_h = rng.randint(26, 40)
        heavy_top = rng.random() < 0.55
        f_bar = _font(FONT_SANS_B, 84 if bar_h < 130 else 92)
        f_thin = _font(FONT_SANS_B, 36)
        if day_info["weekday"] == "금요일":
            opts = [o for o in _footer_options(day_info, layout, slogan, slogan, pal_mood) if o]
            bot = _pick_footer(rng, opts or [slogan or "금요일"], used_footers)
        else:
            bot = f"{day_info['weekday']} · {day_info['kind_label']}"
            if used_footers is not None:
                used_footers.add(bot)
        date_sl = f"{day_info['month']:02d}.{day_info['day']:02d}  {slogan}"
        if heavy_top:
            d.rectangle([0, 0, WIDTH, bar_h], fill=(8, 8, 10, 210))
            d.rectangle([0, HEIGHT - thin_h, WIDTH, HEIGHT], fill=(8, 8, 10, 150))
            occupied.append((-8, -8, WIDTH + 8, bar_h + 24))
            occupied.append((-8, HEIGHT - thin_h - 10, WIDTH + 8, HEIGHT + 8))
            tw, th = _text_size(d, date_sl, f_bar)
            top_xy = ((WIDTH - tw) / 2, (bar_h - th) / 2 - 8)
            d.text(top_xy, date_sl, font=f_bar, fill=(255, 255, 255, 250))
            tbox = _text_box(top_xy[0], top_xy[1], date_sl, f_bar, pad=40)
            occupied.append(tbox)
            glyph_boxes.append(tbox)
            if bot:
                tw, th = _text_size(d, bot, f_thin)
                bot_xy = ((WIDTH - tw) / 2, HEIGHT - thin_h + (thin_h - th) / 2 - 4)
                d.text(bot_xy, bot, font=f_thin, fill=(255, 240, 80, 220))
                tbox = _text_box(bot_xy[0], bot_xy[1], bot, f_thin, pad=20)
                occupied.append(tbox)
                glyph_boxes.append(tbox)
        else:
            d.rectangle([0, 0, WIDTH, thin_h], fill=(8, 8, 10, 150))
            d.rectangle([0, HEIGHT - bar_h, WIDTH, HEIGHT], fill=(8, 8, 10, 210))
            occupied.append((-8, -8, WIDTH + 8, thin_h + 10))
            occupied.append((-8, HEIGHT - bar_h - 24, WIDTH + 8, HEIGHT + 8))
            tw, th = _text_size(d, date_sl, f_thin)
            top_xy = ((WIDTH - tw) / 2, (thin_h - th) / 2 - 2)
            d.text(top_xy, date_sl, font=f_thin, fill=(255, 255, 255, 230))
            tbox = _text_box(top_xy[0], top_xy[1], date_sl, f_thin, pad=20)
            occupied.append(tbox)
            glyph_boxes.append(tbox)
            tw, th = _text_size(d, bot, f_bar)
            bot_xy = ((WIDTH - tw) / 2, HEIGHT - bar_h + (bar_h - th) / 2 - 8)
            d.text(bot_xy, bot, font=f_bar, fill=(255, 240, 80, 250))
            tbox = _text_box(bot_xy[0], bot_xy[1], bot, f_bar, pad=40)
            occupied.append(tbox)
            glyph_boxes.append(tbox)
        # photo-area motif so the meme has a "picture"
        if day_info["month"] in (7, 8):
            _draw_sun(d, WIDTH // 2, 560, 140, c1 + (220,))
            box = _sun_box(WIDTH // 2, 560, 140)
            occupied.append(box)
            shape_boxes.append(box)
        elif "moon" in p_low:
            _draw_moon(d, WIDTH // 2, 540, 160, (250, 230, 170, 230), c0 + (0,))
            box = _moon_box(WIDTH // 2, 540, 160)
            occupied.append(box)
            shape_boxes.append(box)
        else:
            d.ellipse([WIDTH // 2 - 160, 400, WIDTH // 2 + 160, 720], fill=c2 + (180,))
            box = (WIDTH // 2 - 176, 384, WIDTH // 2 + 176, 736)
            occupied.append(box)
            shape_boxes.append(box)
    elif layout == "card-news":
        # editorial slab, not stacked form-fields
        d.rectangle([0, 0, 22, HEIGHT], fill=c2 + (235,))
        f_ed = _font(FONT_SERIF_B, 64)
        head = day_info["headline"]
        d.text((72, 86), head, font=f_ed, fill=c0 + (255,))
        tbox = _text_box(72, 86, head, f_ed, pad=36)
        occupied.append(tbox)
        glyph_boxes.append(tbox)
        f_sub = _font(FONT_SANS_R, 40)
        sub = f"{day_info['month']}월 {day_info['day']}일"
        d.text((72, 168), sub, font=f_sub, fill=c1 + (230,))
        tbox = _text_box(72, 168, sub, f_sub, pad=24)
        occupied.append(tbox)
        glyph_boxes.append(tbox)
        d.rounded_rectangle([56, 250, WIDTH - 56, 560], radius=6, fill=(255, 255, 255, 22))
        f_sl = _font(FONT_SANS_B, 108)
        d.text((80, 310), slogan, font=f_sl, fill=c0 + (255,),
               stroke_width=4, stroke_fill=(255, 255, 255, 80))
        tbox = _text_box(80, 310, slogan, f_sl, pad=48, stroke_width=4)
        occupied.append(tbox)
        glyph_boxes.append(tbox)
    elif layout == "neon-night":
        for i in range(8):
            y = 80 + i * 70
            col = (c1 if i % 2 == 0 else c2) + (40,)
            d.rectangle([0, y, WIDTH, y + 18], fill=col)
        f_n = _font(FONT_SANS_B, 180)
        d.text((40, 220), slogan, font=f_n, fill=c1 + (30,))
        d.text((34, 214), slogan, font=f_n, fill=c1 + (248,))
        d.text((40, 218), slogan, font=f_n, fill=(255, 255, 255, 110))
        tbox = _text_box(34, 214, slogan, f_n, pad=56)
        occupied.append(tbox)
        glyph_boxes.append(tbox)
    elif layout == "xerox-poster":
        d.rectangle([40, 40, WIDTH - 40, HEIGHT - 40], outline=(255, 255, 255, 220), width=14)
        d.rectangle([70, 70, WIDTH - 70, HEIGHT - 70], outline=c1 + (180,), width=4)

    # plan giant type first so scatter cannot sit on (or show through) letters
    giant = slogan if layout in ("neon-night", "comic-burst", "sticker-bomb") else day_info["headline"]
    if pal_mood == "quiet" and _contains_geum(giant or ""):
        giant = slogan if slogan and not _contains_geum(slogan) else rng.choice(QUIET_FRIDAY_SLOGANS or ["OFF"])
    try:
        f_giant = _font(FONT_SERIF_B if layout != "impact-bars" else FONT_SANS_B,
                        rng.choice([140, 180, 220, 260]))
    except Exception:
        f_giant = ImageFont.load_default()
    gx = rng.randint(-30, 90)
    gy = rng.randint(200, 520) if layout != "impact-bars" else rng.randint(260, 520)
    giant_box = None
    giant_stroke = 10
    # impact-bars already shouts on the black bars; moon-disk's hero is the moon — skip giant punch
    draw_giant = layout not in ("card-news", "neon-night", "impact-bars", "moon-disk")
    if draw_giant:
        giant_box = _text_box(gx, gy, giant, f_giant, pad=52, stroke_width=giant_stroke)
        # drop-shadow at +5,+7
        giant_box = (giant_box[0], giant_box[1], giant_box[2] + 5, giant_box[3] + 7)
        occupied.append(giant_box)
        glyph_boxes.append(giant_box)

    # date planned early so scatter/motifs/stickers stay off it
    date_s = f"{day_info['month']:02d}.{day_info['day']:02d}"
    f_date = _font(FONT_SANS_B, rng.choice([88, 104, 128, 148]))
    date_box = None
    if layout not in ("impact-bars", "card-news"):
        date_box = _text_box(56, 70, date_s, f_date, pad=40, stroke_width=3)
        occupied.append(date_box)
        glyph_boxes.append(date_box)

    # moon-disk hero: park a large moon NOW so scatter cannot starve it under type
    hero_moon_bbox = None
    if layout == "moon-disk":
        r = rng.randint(160, 240)
        moon_blockers = [_inflate(b, 28) for b in occupied]
        placed = _place_circle(rng, moon_blockers, r, y_max=720, allow_fail=True)
        if not placed:
            placed = _place_circle(rng, moon_blockers, max(110, int(r * 0.7)), y_max=720, allow_fail=True)
        if placed:
            cx, cy, r = placed
        else:
            cx, cy, r = rng.randint(660, 900), rng.randint(360, 560), 140
            box_try = _moon_box(cx, cy, r)
            if any(_overlap(box_try, o) for o in moon_blockers):
                cx, cy, r = 840, 500, 120
        _draw_moon(d, cx, cy, r, (250, 230, 170, 220), c0 + (0,))
        box = _moon_box(cx, cy, r)
        occupied.append(box)
        shape_boxes.append(box)
        hero_moon_bbox = box

    n_stick = 2 if layout == "card-news" else (6 if layout in ("sticker-bomb", "comic-burst") else 3)
    min_stick = 3 if layout == "sticker-bomb" else (1 if n_stick else 0)
    reserved_stickers = _reserve_sticker_slots(rng, occupied, max(n_stick, min_stick)) if n_stick else []
    scatter_blockers = occupied + reserved_stickers
    star_guard = [_inflate(b, 32) for b in glyph_boxes]

    # generic geometric scatter, avoid type, reserved sticker slots, lower-center
    scatter_boxes: list[tuple[float, float, float, float]] = []
    star_boxes: list[tuple[float, float, float, float]] = []
    if layout == "sticker-bomb":
        scatter_n = rng.randint(1, 3)
        scatter_w_max, scatter_h_max = 200, 110
    elif layout == "card-news":
        scatter_n = rng.randint(0, 2)
        scatter_w_max, scatter_h_max = 180, 90
    elif layout == "moon-disk":
        scatter_n = rng.randint(1, 3)
        scatter_w_max, scatter_h_max = 180, 100
    else:
        scatter_n = rng.randint(3, 7)
        scatter_w_max, scatter_h_max = 360, 200
    for _ in range(scatter_n):
        placed_s = False
        for _try in range(14):
            x = rng.randint(-80, WIDTH)
            y = rng.randint(-80, 760)
            w = rng.randint(70, scatter_w_max)
            h = rng.randint(40, scatter_h_max)
            kind = rng.choice(["rect", "ellipse", "tri", "ring", "star"])
            box = _inflate(_scatter_box(kind, x, y, w, h), 10)
            if any(_overlap(box, o) for o in scatter_blockers):
                continue
            if kind == "star" and any(_overlap(box, g) for g in star_guard):
                continue
            col = pal[rng.randrange(len(pal))] + (rng.randint(50, 150),)
            if kind == "rect":
                d.rounded_rectangle([x, y, x + w, y + h], radius=rng.randint(0, 60), fill=col)
            elif kind == "ellipse":
                d.ellipse([x, y, x + w, y + h], fill=col)
            elif kind == "ring":
                d.ellipse([x, y, x + w, y + h], outline=col, width=rng.randint(8, 26))
            elif kind == "star":
                d.polygon(_star_pts(x + w / 2, y + h / 2, min(w, h) / 2, min(w, h) / 5), fill=col)
            else:
                d.polygon([(x, y + h), (x + w // 2, y), (x + w, y + h)], fill=col)
            occupied.append(box)
            scatter_blockers.append(box)
            scatter_boxes.append(box)
            shape_boxes.append(box)
            if kind == "star":
                star_boxes.append(box)
            placed_s = True
            break
        if not placed_s:
            continue

    # prompt + day motifs — stay off planned type and reserved sticker slots
    motif_blockers = occupied + reserved_stickers
    if any(n in names for n in ("광복절", "삼일절", "개천절", "설날", "설날 연휴")) or "taegeuk" in p_low:
        placed_tg = _place_circle(rng, motif_blockers, rng.randint(90, 170), y_max=700, allow_fail=True)
        if placed_tg:
            tcx, tcy, tr = placed_tg
            _draw_taegeuk(d, tcx, tcy, tr, (200, 40, 45, 190), (25, 50, 140, 190))
            box = (tcx - tr - 8, tcy - tr - 8, tcx + tr + 8, tcy + tr + 8)
            occupied.append(box)
            shape_boxes.append(box)
            motif_blockers.append(box)
    if any(n.startswith("설날") for n in names):
        # 복주머니
        for _try in range(16):
            px, py = rng.randint(120, 400), rng.randint(180, 420)
            pbox = (px - 80, py - 120, px + 80, py + 100)
            if any(_overlap(pbox, o) for o in motif_blockers):
                continue
            d.polygon([(px, py - 80), (px + 70, py), (px, py + 90), (px - 70, py)], fill=(200, 40, 40, 210))
            d.ellipse([px - 22, py - 110, px + 22, py - 70], fill=(212, 160, 40, 230))
            occupied.append(pbox)
            shape_boxes.append(pbox)
            motif_blockers.append(pbox)
            break
    if any(n in names for n in ("추석", "정월대보름", "동지")) or layout == "moon-disk" or "moon" in p_low:
        if layout == "moon-disk" and hero_moon_bbox:
            motif_blockers.append(hero_moon_bbox)
        elif layout == "moon-disk":
            r = rng.randint(150, 240)
            placed = _place_circle(rng, motif_blockers, min(r, 200), y_max=720, allow_fail=True)
            if placed:
                cx, cy, r = placed
                _draw_moon(d, cx, cy, r, (250, 230, 170, 220), c0 + (0,))
                box = _moon_box(cx, cy, r)
                occupied.append(box)
                shape_boxes.append(box)
                motif_blockers.append(box)
                hero_moon_bbox = box
        else:
            r = rng.randint(150, 280)
            placed = _place_circle(rng, motif_blockers, min(r, 160), y_max=700, allow_fail=True)
            if placed:
                cx, cy, r = placed
                _draw_moon(d, cx, cy, r, (250, 230, 170, 220), c0 + (0,))
                box = _moon_box(cx, cy, r)
                occupied.append(box)
                shape_boxes.append(box)
                motif_blockers.append(box)
                hero_moon_bbox = box
    if "어린이날" in names or "balloon" in p_low:
        for _ in range(9):
            for _try in range(8):
                bx = rng.randint(40, 1000)
                by = rng.randint(40, 480)
                br = rng.randint(22, 58)
                bbox = (bx - br - 6, by - br - 6, bx + br + 6, by + br + 80)
                if any(_overlap(bbox, o) for o in motif_blockers):
                    continue
                col = pal[rng.randrange(len(pal))] + (200,)
                d.ellipse([bx - br, by - br, bx + br, by + br], fill=col)
                d.line([(bx, by + br), (bx, by + br + rng.randint(40, 90))], fill=col, width=3)
                occupied.append(bbox)
                motif_blockers.append(bbox)
                break
    if "sun disk" in p_low or (day_info["month"] in (7, 8) and layout in ("comic-burst", "magazine-cover")):
        placed = _place_circle(rng, motif_blockers, rng.randint(70, 120), y_max=700, allow_fail=True)
        if placed:
            sx0, sy0, sr0 = placed
            _draw_sun(d, sx0, sy0, sr0, c1 + (210,))
            box = _sun_box(sx0, sy0, sr0)
            occupied.append(box)
            shape_boxes.append(box)
            motif_blockers.append(box)
    if "heart" in p_low or any(n in names for n in ("밸런타인데이", "화이트데이")):
        for _ in range(5):
            for _try in range(8):
                hx, hy, hs = rng.randint(80, 980), rng.randint(80, 600), rng.randint(50, 110)
                hbox = (hx - hs, hy - hs // 2, hx + hs, hy + hs // 2 + 16)
                if any(_overlap(hbox, o) for o in motif_blockers):
                    continue
                _draw_heart(d, hx, hy, hs, pal[rng.randrange(len(pal))] + (180,))
                occupied.append(hbox)
                motif_blockers.append(hbox)
                break
    if "umbrella" in p_low or "rain" in p_low:
        for _try in range(24):
            s = rng.randint(70, 120)
            cx, cy = rng.randint(160, 900), rng.randint(180, 500)
            box = _umbrella_box(cx, cy, s)
            if any(_overlap(box, o) for o in motif_blockers):
                continue
            _draw_umbrella(d, cx, cy, s, c2 + (200,))
            occupied.append(box)
            shape_boxes.append(box)
            motif_blockers.append(box)
            break
    if "빼빼로데이" in names:
        for i in range(5):
            x = 180 + i * 150
            d.rounded_rectangle([x, 200, x + 36, 720], radius=12, fill=(120, 70, 40, 220))
            d.rounded_rectangle([x - 6, 200, x + 42, 310], radius=8, fill=(240, 80, 100, 230))

    # lattice sometimes
    if layout in ("magazine-cover",) or rng.random() < 0.25:
        gap = rng.randint(52, 92)
        col = pal[0] + (28,)
        for x in range(0, WIDTH, gap):
            d.line([(x, 0), (x, 780)], fill=col, width=1)

    # giant day type as graphic — fully opaque punch so motifs never show through letters
    foot = ""
    if draw_giant:
        ink, stroke = _contrast_ink(pal, c0)
        d.text((gx + 5, gy + 7), giant, font=f_giant, fill=(0, 0, 0, 90))
        d.text(
            (gx, gy), giant, font=f_giant,
            fill=ink + (255,),
            stroke_width=giant_stroke,
            stroke_fill=stroke + (255,),
        )

    if layout not in ("impact-bars", "card-news"):
        d.text((56, 70), date_s, font=f_date, fill=(255, 255, 255, 230),
               stroke_width=3, stroke_fill=(0, 0, 0, 80))
        f_wd = _font(FONT_SANS_R, 36)
        foot = _pick_footer(
            rng,
            _footer_options(day_info, layout, slogan, giant if draw_giant else slogan, pal_mood),
            used_footers,
        )
        if foot:
            d.text((60, HEIGHT - 150), foot, font=f_wd,
                   fill=(255, 255, 255, 120))
            tbox = _text_box(60, HEIGHT - 150, foot, f_wd, pad=32)
            occupied.append(tbox)
            glyph_boxes.append(tbox)
    elif layout == "impact-bars":
        foot = bot

    # frame
    m = rng.randint(22, 44)
    d.rectangle([m, m, WIDTH - m, HEIGHT - m], outline=pal[rng.randrange(len(pal))] + (210,), width=rng.randint(6, 12))

    # extra air around glyphs so stickers/seals/stars miss CJK corners
    occupied = [_inflate(b, 22) for b in occupied]
    reserved_stickers = [_inflate(b, 12) for b in reserved_stickers]
    type_boxes = [_inflate(b, 22) for b in glyph_boxes]
    type_clear = [_inflate(b, 20) for b in type_boxes]
    star_clear = [_inflate(b, 36) for b in type_boxes]

    # stickers / speech / tape — words unique across a same-date batch
    f_st = _font(FONT_SANS_B, 36)
    f_st_sm = _font(FONT_SANS_B, 26)
    pool = [w for w in _sticker_pool(day_info, layout, names, slogan=slogan, palette_mood=pal_mood) if w not in used_stickers]
    if len(pool) < 8:
        pool = _sticker_pool(day_info, layout, names, slogan=slogan, palette_mood=pal_mood)
    rng.shuffle(pool)
    if pal_mood == "quiet":
        pool = [w for w in pool if not _quiet_blocked_sticker(w)]
    n_stick = min(max(n_stick, min_stick), len(pool))
    sticker_words = pool[:max(n_stick, min_stick)] if pool else []
    reserved_centers = [((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) for b in reserved_stickers]
    slots = list(STICKER_SLOTS)
    rng.shuffle(slots)
    centers = reserved_centers + slots
    placed_words = []
    sticker_boxes: list[tuple[float, float, float, float]] = []
    slot_i = 0

    def _try_one_sticker(word, fonts, strict: bool) -> bool:
        nonlocal slot_i
        fill = pal[rng.randrange(len(pal))] + (235,)
        ink = (255, 255, 255, 255) if sum(fill[:3]) < 420 else (20, 18, 16, 255)
        variants = []
        for font in fonts:
            if rng.random() < 0.35:
                variants.append(_speech_bubble(word, fill, ink, font))
            variants.append(_make_sticker(word, fill, ink, font, pad=12 if font is f_st_sm else 18,
                                          radius=rng.choice([8, 14, 28])))
        for st in variants:
            half_w, half_h = st.width / 2 + (10 if not strict else 18), st.height / 2 + (10 if not strict else 18)
            for k in range(len(centers) + 48):
                if k < len(centers):
                    cx, cy = centers[(slot_i + k) % len(centers)]
                    at_reserved = k < len(reserved_centers)
                    if not at_reserved:
                        cx += rng.randint(-24, 24)
                        cy += rng.randint(-16, 16)
                else:
                    at_reserved = False
                    cx, cy = rng.randint(70, 1010), rng.randint(80, 720)
                box = (cx - half_w, cy - half_h, cx + half_w, cy + half_h)
                if box[1] > 770 or box[3] > 810 or box[0] < 6 or box[2] > WIDTH - 6:
                    continue
                if any(_overlap(box, t) for t in type_clear):
                    continue
                if any(_overlap(box, s) for s in sticker_boxes):
                    continue
                if strict and not at_reserved:
                    if any(_overlap(box, o) for o in occupied):
                        continue
                _paste_rot(overlay, st, int(cx), int(cy), rng.uniform(-24, 24))
                occupied.append(box)
                sticker_boxes.append(box)
                placed_words.append(word)
                used_stickers.add(word)
                slot_i += k + 1
                return True
        return False

    for word in sticker_words:
        if _try_one_sticker(word, [f_st], strict=True):
            continue
        _try_one_sticker(word, [f_st_sm, f_st], strict=True)
    # do not starve sticker-bomb below 3, or other layouts below 1, if words exist
    leftover = [w for w in pool if w not in placed_words]
    need = min_stick if pool else 0
    for word in leftover:
        if len(placed_words) >= need:
            break
        if _try_one_sticker(word, [f_st_sm], strict=False):
            continue
    sticker_words = placed_words
    # washi tape strips — keep off headline glyphs
    for _ in range(rng.randint(2, 4)):
        tw, th = rng.randint(140, 280), rng.randint(28, 48)
        tape = Image.new("RGBA", (tw, th), pal[rng.randrange(len(pal))] + (140,))
        for _try in range(10):
            tx, ty = rng.randint(120, 960), rng.randint(80, 640)
            tbox = (tx - tw / 2, ty - th / 2, tx + tw / 2, ty + th / 2)
            if any(_overlap(tbox, o) for o in occupied) or any(_overlap(tbox, t) for t in type_clear):
                continue
            _paste_rot(overlay, tape, tx, ty, rng.uniform(-40, 40))
            occupied.append(tbox)
            break

    # stars — occupy space; never sit on type (scatter stars already live in star_boxes)
    for _ in range(rng.randint(3, 8)):
        for _try in range(22):
            sx = rng.randint(40, 1040)
            sy = rng.randint(40, 720)
            rr = rng.randint(16, 42)
            sbox = _inflate((sx - rr, sy - rr, sx + rr, sy + rr), 6)
            if any(_overlap(sbox, o) for o in occupied) or any(_overlap(sbox, t) for t in star_clear):
                continue
            d.polygon(_star_pts(sx, sy, rr, rr * 0.4), fill=(255, 220, 80, rng.randint(160, 230)))
            occupied.append(sbox)
            star_boxes.append(sbox)
            shape_boxes.append(sbox)
            break

    # 도장 seal — stay off headline glyphs even on dense layouts
    seal_r = rng.randint(64, 100)
    blockers = occupied + shape_boxes
    placed_seal = _place_circle(rng, blockers, seal_r, y_max=760, allow_fail=True)
    if not placed_seal:
        placed_seal = _place_circle(rng, blockers, 40, y_max=800, allow_fail=True)
    if not placed_seal:
        for cx, cy, rr in (
            (80, 80, 28), (1000, 80, 28), (80, 740, 28), (1000, 740, 28),
            (540, 80, 28), (80, 500, 28), (1000, 500, 28),
        ):
            box = (cx - rr, cy - rr, cx + rr, cy + rr)
            if any(_overlap(box, o) for o in blockers):
                continue
            if box[0] < 4 or box[1] < 4 or box[2] > WIDTH - 4:
                continue
            placed_seal = (cx, cy, rr)
            break
    seal_txt = ""
    seal_style = "none"
    if placed_seal:
        sx, sy, seal_r = placed_seal
        quiet_seal = pal_mood == "quiet"
        if quiet_seal:
            ink = c3 if _luma(c3) < 140 else c0
            outline = ink + (200,)
            fill_t = ink + (220,)
            seal_txt = rng.choice(QUIET_SEAL_TEXTS)
            seal_style = "quiet"
            width = 5
        else:
            outline = (200, 40, 40, 230)
            fill_t = (200, 40, 40, 240)
            seal_txt = day_info["weekday_short"]
            seal_style = "vermillion"
            width = 7
        d.ellipse([sx - seal_r, sy - seal_r, sx + seal_r, sy + seal_r], outline=outline, width=width)
        f_seal = _font(FONT_SERIF_B, 30)
        tw, th = _text_size(d, seal_txt, f_seal)
        d.text((sx - tw / 2, sy - th / 2 - 8), seal_txt, font=f_seal, fill=fill_t)
        seal_bbox = (sx - seal_r, sy - seal_r, sx + seal_r, sy + seal_r)
    else:
        seal_bbox = (2, 2, 3, 3)

    # full-bleed: do not bake a bottom-third caption well. Overlay mode adds a Fabric well
    # only when the editor needs a readable seat. Lower-center stays empty of scatter.
    overlay_well = False

    base = im.convert("RGBA")
    composed = Image.alpha_composite(base, overlay)

    vig = Image.new("L", (WIDTH, HEIGHT), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-80, -80, WIDTH + 80, HEIGHT + 80], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(80))
    dark = Image.new("RGB", (WIDTH, HEIGHT), pal[0])
    composed_rgb = composed.convert("RGB")
    composed_rgb = Image.composite(composed_rgb, Image.blend(composed_rgb, dark, 0.32), vig)

    punch = 1.18 if layout in ("impact-bars", "xerox-poster", "neon-night", "comic-burst") else 1.10
    composed_rgb = ImageEnhance.Contrast(composed_rgb).enhance(rng.uniform(punch, punch + 0.12))
    composed_rgb = ImageEnhance.Color(composed_rgb).enhance(rng.uniform(1.02, 1.28))
    composed_rgb = composed_rgb.filter(ImageFilter.UnsharpMask(radius=1.2, percent=80, threshold=3))

    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    composed_rgb.save(out_path, "PNG", optimize=True)
    return {
        "id": uid,
        "seed": seed_text,
        "digest": digest,
        "path": out_path,
        "width": WIDTH,
        "height": HEIGHT,
        "layout": layout,
        "prompt": prompt,
        "sticker_words": sticker_words,
        "sticker_boxes": [[round(v, 1) for v in b] for b in sticker_boxes],
        "seal_bbox": [round(x, 1) for x in seal_bbox],
        "seal_text": seal_txt,
        "seal_style": seal_style,
        "type_boxes": [[round(v, 1) for v in b] for b in type_boxes],
        "shape_boxes": [[round(v, 1) for v in b] for b in shape_boxes],
        "scatter_boxes": [[round(v, 1) for v in b] for b in scatter_boxes],
        "star_boxes": [[round(v, 1) for v in b] for b in star_boxes],
        "slogan": slogan,
        "motif": motif,
        "footer": foot,
        "palette_name": (palette_spec or {}).get("name") if isinstance(palette_spec, dict) else None,
        "palette_mood": (palette_spec or {}).get("mood") if isinstance(palette_spec, dict) else None,
        "overlay_well": overlay_well,
        "draw_giant": draw_giant,
        "hero_moon_bbox": [round(v, 1) for v in hero_moon_bbox] if hero_moon_bbox else None,
    }


def generate_images(day_info: dict[str, Any], count: int, out_dir: str) -> list[dict[str, Any]]:
    count = max(1, min(int(count), 7))
    results = []
    ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    date_s = day_info["date"]
    # same-date batch: distinct meme layouts, still prompt-driven
    import random as _rnd
    used_stickers: set[str] = set()
    used_footers: set[str] = set()
    batch_rng = _rnd.Random(int(hashlib.sha256(f"{ts}:{date_s}:motifs".encode()).hexdigest()[:16], 16))
    # card-news + matching impact-bars read as a form in a 3-up — at most one barred/form layout
    formish = ("card-news", "impact-bars")
    lays = [l for l in MEME_LAYOUTS if l not in formish]
    batch_rng.shuffle(lays)
    if count >= 5:
        extra = list(formish)
        batch_rng.shuffle(extra)
        lays.extend(extra)
        batch_rng.shuffle(lays)
    elif batch_rng.random() < 0.22:
        pick = batch_rng.choice(formish)
        lays[batch_rng.randrange(min(count, len(lays)))] = pick
    # wrap-around must not create a second barred layout in a 3-up
    seen_bar = False
    capped = []
    for l in lays:
        if l == "impact-bars":
            if seen_bar:
                continue
            seen_bar = True
        capped.append(l)
    lays = capped or list(MEME_LAYOUTS)
    _load_recent_motifs(out_dir)
    friday_pals: list[dict] = []
    friday_motifs: list[str] = []
    friday_slogans: list[str] = []
    if day_info.get("weekday") == "금요일":
        cool = [p for p in FRIDAY_PALETTES if p["mood"] != "hot"]
        hot = [p for p in FRIDAY_PALETTES if p["mood"] == "hot"]
        batch_rng.shuffle(cool)
        batch_rng.shuffle(hot)
        friday_pals = cool[:count]
        if len(friday_pals) < count and hot:
            friday_pals.append(hot[0])
        if hot and count >= 2 and batch_rng.random() < 0.4:
            friday_pals[-1] = hot[0]
        batch_rng.shuffle(friday_pals)
        friday_motifs, friday_slogans = _assign_friday_pair(count, friday_pals, batch_rng)
    for i in range(count):
        seed = f"{uuid.uuid4().hex}:{ts}:{i}:{date_s}"
        layout = lays[i % len(lays)]
        slogan = motif = None
        pal_spec = friday_pals[i % len(friday_pals)] if friday_pals else None
        if day_info.get("weekday") == "금요일":
            motif = friday_motifs[i % len(friday_motifs)] if friday_motifs else None
            slogan = friday_slogans[i % len(friday_slogans)] if friday_slogans else None
        prompt = write_image_prompt(day_info, seed, layout=layout, slogan=slogan, motif=motif)
        fname = f"feed_{date_s}_{ts}_{i+1}.png"
        path = os.path.join(out_dir, fname)
        meta = render_poster(
            day_info, prompt, seed, path,
            used_stickers=used_stickers,
            palette_spec=pal_spec,
            used_footers=used_footers,
        )
        meta["index"] = i
        if slogan:
            meta["slogan"] = slogan
        if motif:
            meta["motif"] = motif
        _remember_motif(meta.get("motif") or "")
        _remember_slogan(meta.get("slogan") or "")
        results.append(meta)
    _save_recent_motifs(out_dir)
    return results
