# -*- coding: utf-8 -*-
"""한국어 조사 선택. 마지막 한글 음절의 받침만 본다."""
from __future__ import annotations

HANGUL_BASE = 0xAC00
HANGUL_LAST = 0xD7A3


def last_jong(word: str) -> int | None:
    """종성 인덱스 0–27. 한글이 없으면 None. 0은 무종성."""
    if not word:
        return None
    for ch in reversed(word.strip()):
        code = ord(ch)
        if HANGUL_BASE <= code <= HANGUL_LAST:
            return (code - HANGUL_BASE) % 28
    return None


def has_batchim(word: str) -> bool:
    j = last_jong(word)
    return bool(j)  # 0, None → False


def eun_neun(word: str) -> str:
    return word + ("은" if has_batchim(word) else "는")


def i_ga(word: str) -> str:
    return word + ("이" if has_batchim(word) else "가")


def eul_reul(word: str) -> str:
    return word + ("을" if has_batchim(word) else "를")


def euro(word: str) -> str:
    j = last_jong(word)
    if j is None or j == 0 or j == 8:  # 무종성 or ㄹ
        return word + "로"
    return word + "으로"


def gwa_wa(word: str) -> str:
    return word + ("과" if has_batchim(word) else "와")


# 알려진 템플릿 실수. 생성문 검사에 쓴다.
KNOWN_BAD = (
    "용기을",
    "인내을",
    "변화을",
    "감사을",
    "마무리을",
    "정리을",
    "비누을",
    "엽서을",
    "텀블러을",
    "스티커을",
    "책갈피을",
    "손시계을",
    "손난로을",
    "손편지을",
    "손부채을",
    "실반지을",
    "복숭아을",
    "따뜻한이",
    "단호한이",
    "시적인이",
    "유머러스한이",
    "차분한이",
    "격려하는이",
    "신비로운이",
    "현실적인이",
    "장난스러운이",
    "진지한이",
    "다정한이",
    "대담한이",
    "섬세한이",
    "호탕한이",
    "담백한이",
    "느긋한이",
    "날카로운이",
    "수줍은이",
    "명랑한이",
    "고요한이",
    "산들바람로",
    "먹구름로",
    "장맛빛로",
    "소슬바람로",
    "별빛로",
    "해거름로",
    "장마끝로",
    "여유을",
    "신뢰을",
    "절제을",
    "온기을",
    "리듬를",
    "경계을",
    "숨고르기을",
    "정리은",
    "인내은",
    "변화은",
    "감사은",
    "용기은",
    "마무리은",
    "여유은",
    "신뢰은",
    "절제은",
    "온기은",
    "리듬는",
    "경계은",
    "숨고르기은",
    "을(를)",
)



def find_particle_bugs(text: str) -> list[str]:
    return [b for b in KNOWN_BAD if b in text]
