# -*- coding: utf-8 -*-
"""한국 요일 · 공휴일 · 24절기 · 잘 알려진 기념일."""
from __future__ import annotations

import math
from datetime import date, datetime, timedelta, timezone
from typing import Any

WEEKDAYS_KR = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
WEEKDAY_SHORT = ["월", "화", "수", "목", "금", "토", "일"]

# 1900–2099 음력 정보 (중국력과 동일 계열, 근현대 설날/추석에 사용)
LUNAR_INFO = [
    0x04BD8, 0x04AE0, 0x0A570, 0x054D5, 0x0D260, 0x0D950, 0x16554, 0x056A0, 0x09AD0, 0x055D2,
    0x04AE0, 0x0A5B6, 0x0A4D0, 0x0D250, 0x1D255, 0x0B540, 0x0D6A0, 0x0ADA2, 0x095B0, 0x14977,
    0x04970, 0x0A4B0, 0x0B4B5, 0x06A50, 0x06D40, 0x1AB54, 0x02B60, 0x09570, 0x052F2, 0x04970,
    0x06566, 0x0D4A0, 0x0EA50, 0x06E95, 0x05AD0, 0x02B60, 0x186E3, 0x092E0, 0x1C8D4, 0x0C950,
    0x0D4A0, 0x1D8A6, 0x0B550, 0x056A0, 0x1A5B4, 0x025D0, 0x092D0, 0x0D2B2, 0x0A950, 0x0B557,
    0x06CA0, 0x0B550, 0x15355, 0x04DA0, 0x0A5B0, 0x14573, 0x052B0, 0x0A9A8, 0x0E950, 0x06AA0,
    0x0AEA6, 0x0AB50, 0x04B60, 0x0AAE4, 0x0A570, 0x05260, 0x0F263, 0x0D950, 0x05B57, 0x056A0,
    0x096D0, 0x04DD5, 0x04AD0, 0x0A4D0, 0x0D4D4, 0x0D250, 0x0D558, 0x0B540, 0x0B6A0, 0x195A6,
    0x095B0, 0x049B0, 0x0A974, 0x0A4B0, 0x0B27A, 0x06A50, 0x06D40, 0x0AF46, 0x0AB60, 0x09570,
    0x04AF5, 0x04970, 0x064B0, 0x074A3, 0x0EA50, 0x06B58, 0x055C0, 0x0AB60, 0x096D5, 0x092E0,
    0x0C960, 0x0D954, 0x0D4A0, 0x0DA50, 0x07552, 0x056A0, 0x0ABB7, 0x025D0, 0x092D0, 0x0CAB5,
    0x0A950, 0x0B4A0, 0x0BAA4, 0x0AD50, 0x055D9, 0x04BA0, 0x0A5B0, 0x15176, 0x052B0, 0x0A930,
    0x07954, 0x06AA0, 0x0AD50, 0x05B52, 0x04B60, 0x0A6E6, 0x0A4E0, 0x0D260, 0x0EA65, 0x0D530,
    0x05AA0, 0x076A3, 0x096D0, 0x04AFB, 0x04AD0, 0x0A4D0, 0x1D0B6, 0x0D250, 0x0D520, 0x0DD45,
    0x0B5A0, 0x056D0, 0x055B2, 0x049B0, 0x0A577, 0x0A4B0, 0x0AA50, 0x1B255, 0x06D20, 0x0ADA0,
    0x14B63, 0x09370, 0x049F8, 0x04970, 0x064B0, 0x168A6, 0x0EA50, 0x06B20, 0x1A6C4, 0x0AAE0,
    0x0A2E0, 0x0D2E3, 0x0C960, 0x0D557, 0x0D4A0, 0x0DA50, 0x05D55, 0x056A0, 0x0A6D0, 0x055D4,
    0x052D0, 0x0A9B8, 0x0A950, 0x0B4A0, 0x0B6A6, 0x0AD50, 0x055B0, 0x04BA0, 0x0A5B6, 0x052B0,
    0x0A930, 0x07397, 0x06AA0, 0x0AD50, 0x14B55, 0x04B60, 0x0A570, 0x054E4, 0x0D160, 0x0E968,
    0x0D520, 0x0DAA0, 0x16AA6, 0x056D0, 0x04AE0, 0x0A9D4, 0x0A2D0, 0x0D150, 0x0F252, 0x0D520,
]

SOLAR_TERMS = [
    (315, "입춘", "봄의 문턱"),
    (330, "우수", "눈이 비로 바뀌는 때"),
    (345, "경칩", "개구리가 깨어나는 때"),
    (0, "춘분", "낮과 밤이 같아지는 봄"),
    (15, "청명", "하늘이 맑고 밝은 때"),
    (30, "곡우", "곡식을 깨우는 비"),
    (45, "입하", "여름의 시작"),
    (60, "소만", "만물이 조금씩 가득해지는 때"),
    (75, "망종", "곡식 씨앗을 뿌리는 때"),
    (90, "하지", "낮이 가장 긴 날"),
    (105, "소서", "작은 더위"),
    (120, "대서", "큰 더위"),
    (135, "입추", "가을의 문턱"),
    (150, "처서", "더위가 그치는 때"),
    (165, "백로", "이슬이 내리기 시작하는 때"),
    (180, "추분", "낮과 밤이 같아지는 가을"),
    (195, "한로", "찬 이슬이 내리는 때"),
    (210, "상강", "서리가 내리기 시작하는 때"),
    (225, "입동", "겨울의 시작"),
    (240, "소설", "작은 눈"),
    (255, "대설", "큰 눈"),
    (270, "동지", "밤이 가장 긴 날"),
    (285, "소한", "작은 추위"),
    (300, "대한", "큰 추위"),
]

# (월, 일): [(이름, 설명, 종류)]  kind: public | memorial | folk
SOLAR_DAYS: dict[tuple[int, int], list[tuple[str, str, str]]] = {
    (1, 1): [("신정", "새해 첫날. 양력 설.", "public")],
    (2, 14): [("밸런타인데이", "사랑하는 이에게 초콜릿을 전하는 날.", "memorial")],
    (3, 1): [("삼일절", "3·1 독립운동을 기리는 국경일.", "public")],
    (3, 3): [("삼겹살데이", "삼겹살을 즐기자는 기념일.", "memorial")],
    (3, 8): [("세계 여성의 날", "여성의 권리와 성취를 기리는 날.", "memorial")],
    (3, 14): [("화이트데이", "밸런타인데이에 받은 마음을 되돌려 주는 날.", "memorial")],
    (3, 22): [("세계 물의 날", "물의 소중함을 생각하는 날.", "memorial")],
    (4, 1): [("만우절", "가벼운 장난과 농담이 오가는 날.", "memorial")],
    (4, 5): [("식목일", "나무를 심고 숲을 생각하는 날.", "memorial")],
    (4, 14): [("블랙데이", "짜장면을 먹으며 싱글을 자축하는 날.", "memorial")],
    (4, 19): [("4·19 혁명 기념일", "4·19 민주 혁명을 기리는 날.", "memorial")],
    (4, 20): [("장애인의 날", "장애인의 권익과 복지를 생각하는 날.", "memorial")],
    (4, 22): [("지구의 날", "지구 환경을 지키는 날.", "memorial")],
    (5, 1): [("근로자의 날", "노동의 가치를 기리는 날.", "memorial")],
    (5, 5): [("어린이날", "어린이의 인격과 행복을 존중하는 날.", "public")],
    (5, 8): [("어버이날", "부모님께 감사와 사랑을 전하는 날.", "memorial")],
    (5, 15): [("스승의 날", "가르침에 감사하는 날.", "memorial")],
    (5, 18): [("5·18 민주화운동 기념일", "광주 민주화운동을 기리는 날.", "memorial")],
    (5, 21): [("부부의 날", "부부 사이의 사랑을 확인하는 날.", "memorial")],
    (5, 31): [("바다의 날", "바다와 해양 수산의 가치를 기리는 날.", "memorial")],
    (6, 6): [("현충일", "순국선열과 호국영령을 추모하는 날.", "public")],
    (6, 25): [("6·25 한국전쟁일", "한국전쟁이 일어난 날을 기억하는 날.", "memorial")],
    (7, 17): [("제헌절", "대한민국 헌법 제정을 기념하는 날.", "memorial")],
    (8, 15): [("광복절", "일제로부터의 광복을 기념하는 국경일.", "public")],
    (9, 18): [("철도의 날", "한국 철도의 시작을 기념하는 날.", "memorial")],
    (10, 1): [("국군의 날", "국군의 위상을 기리는 날.", "memorial")],
    (10, 2): [("노인의 날", "어르신의 경륜과 지혜를 존중하는 날.", "memorial")],
    (10, 3): [("개천절", "고조선 건국을 기리는 국경일.", "public")],
    (10, 9): [("한글날", "한글 창제를 기념하는 국경일.", "public")],
    (10, 15): [("체육의 날", "운동과 건강을 생각하는 날.", "memorial")],
    (10, 24): [("유엔의 날", "국제연합 창설을 기념하는 날.", "memorial")],
    (11, 3): [("학생독립운동 기념일", "광주학생독립운동을 기리는 날.", "memorial")],
    (11, 11): [("빼빼로데이", "막대 과자를 나누는 날. 농업인의 날이기도 하다.", "memorial"),
               ("농업인의 날", "농업인의 노고에 감사하는 날.", "memorial")],
    (11, 17): [("순국선열의 날", "나라를 위해 목숨을 바친 선열을 기리는 날.", "memorial")],
    (12, 10): [("세계 인권의 날", "세계인권선언을 기념하는 날.", "memorial")],
    (12, 25): [("성탄절", "크리스마스. 예수 탄생을 기념하는 날.", "public")],
    (12, 31): [("제야", "한 해를 보내고 새해를 맞이하는 밤.", "memorial")],
}

KST = timezone(timedelta(hours=9))


def _leap_month(year: int) -> int:
    return LUNAR_INFO[year - 1900] & 0xF


def _leap_days(year: int) -> int:
    if _leap_month(year):
        return 30 if (LUNAR_INFO[year - 1900] & 0x10000) else 29
    return 0


def _month_days(year: int, month: int) -> int:
    return 30 if (LUNAR_INFO[year - 1900] & (0x10000 >> month)) else 29


def _year_days(year: int) -> int:
    total = 348
    info = LUNAR_INFO[year - 1900]
    i = 0x8000
    while i > 0x8:
        total += 1 if (info & i) else 0
        i >>= 1
    return total + _leap_days(year)


def solar_to_lunar(d: date) -> dict[str, Any]:
    if d.year < 1900 or d.year > 2099:
        return {"year": d.year, "month": d.month, "day": d.day, "leap": False, "label": "음력 미지원"}
    base = date(1900, 1, 31)
    offset = (d - base).days
    year = 1900
    while year < 2100 and offset > 0:
        yd = _year_days(year)
        if offset < yd:
            break
        offset -= yd
        year += 1
    leap = _leap_month(year)
    is_leap = False
    month = 1
    while month < 13 and offset > 0:
        if leap > 0 and month == leap + 1 and not is_leap:
            month -= 1
            is_leap = True
            md = _leap_days(year)
        else:
            md = _month_days(year, month)
        if is_leap and month == leap + 1:
            is_leap = False
        if offset < md:
            break
        offset -= md
        month += 1
    if offset == 0 and leap > 0 and month == leap + 1:
        if is_leap:
            is_leap = False
        else:
            is_leap = True
            month -= 1
    day = offset + 1
    leap_txt = "윤" if is_leap else ""
    return {
        "year": year,
        "month": month,
        "day": day,
        "leap": is_leap,
        "label": f"음력 {leap_txt}{month}월 {day}일",
    }


def lunar_to_solar(year: int, month: int, day: int, leap: bool = False) -> date | None:
    """해당 음력일을 양력으로. 없으면 None."""
    if year < 1900 or year > 2099:
        return None
    leap_m = _leap_month(year)
    if leap and leap_m != month:
        return None
    offset = 0
    for y in range(1900, year):
        offset += _year_days(y)
    m = 1
    while m < month:
        offset += _month_days(year, m)
        if leap_m == m:
            offset += _leap_days(year)
        m += 1
    if leap:
        offset += _month_days(year, month)
    md = _leap_days(year) if leap else _month_days(year, month)
    if day < 1 or day > md:
        return None
    offset += day - 1
    return date(1900, 1, 31) + timedelta(days=offset)


_HOLIDAY_CACHE: dict[int, dict[date, list[dict[str, str]]]] = {}


def _julian_day(dt: datetime) -> float:
    y, m, d = dt.year, dt.month, dt.day
    hour = dt.hour + dt.minute / 60.0 + dt.second / 3600.0
    if m <= 2:
        y -= 1
        m += 12
    a = y // 100
    b = 2 - a + a // 4
    jd = int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + b - 1524.5
    return jd + hour / 24.0


def _sun_longitude(jd: float) -> float:
    t = (jd - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360
    m = (357.52911 + 35999.05029 * t - 0.0001537 * t * t) % 360
    mr = math.radians(m)
    c = (
        (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(mr)
        + (0.019993 - 0.000101 * t) * math.sin(2 * mr)
        + 0.000289 * math.sin(3 * mr)
    )
    true_long = (l0 + c) % 360
    omega = 125.04 - 1934.136 * t
    lam = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    return lam % 360


def solar_term_on(d: date) -> list[dict[str, str]]:
    """그날 정오(KST) 기준, 절기 시각이 해당 날짜에 떨어지면 반환."""
    found = []
    # check longitude at start and end of local day
    start = datetime(d.year, d.month, d.day, 0, 0, tzinfo=KST)
    end = start + timedelta(days=1)
    lon0 = _sun_longitude(_julian_day(start.astimezone(timezone.utc)))
    lon1 = _sun_longitude(_julian_day(end.astimezone(timezone.utc)))
    # unwrap
    if lon1 < lon0:
        lon1 += 360
    for deg, name, note in SOLAR_TERMS:
        target = deg if deg >= lon0 else deg + 360
        if lon0 <= target < lon1:
            found.append({"kind": "solar_term", "name": name, "note": note})
    return found


def _add_sub_holidays(holidays: dict[date, list[dict[str, str]]]) -> None:
    """토·일과 겹치는 대체공휴일 추가."""
    substitutable_names = {
        "설날", "설날 연휴", "추석", "추석 연휴",
        "어린이날", "삼일절", "광복절", "개천절", "한글날", "성탄절", "부처님오신날",
    }
    extra: dict[date, list[dict[str, str]]] = {}
    for d, items in list(holidays.items()):
        names = {it["name"] for it in items}
        hit = names & substitutable_names or any("연휴" in n or n in substitutable_names for n in names)
        if not hit:
            continue
        if d.weekday() < 5:
            continue
        # weekend — find next weekday not already a holiday
        nxt = d + timedelta(days=1)
        while nxt.weekday() >= 5 or nxt in holidays or nxt in extra:
            nxt += timedelta(days=1)
        extra.setdefault(nxt, []).append(
            {"kind": "public", "name": "대체공휴일", "note": f"{d.month}월 {d.day}일 공휴일의 대체공휴일."}
        )
    for d, items in extra.items():
        holidays.setdefault(d, []).extend(items)


def public_and_lunar_holidays(year: int) -> dict[date, list[dict[str, str]]]:
    if year in _HOLIDAY_CACHE:
        return _HOLIDAY_CACHE[year]
    table: dict[date, list[dict[str, str]]] = {}

    def add(d: date | None, name: str, note: str, kind: str = "public") -> None:
        if d is None:
            return
        table.setdefault(d, []).append({"kind": kind, "name": name, "note": note})

    add(date(year, 1, 1), "신정", "새해 첫날. 양력 설.", "public")
    add(date(year, 3, 1), "삼일절", "3·1 독립운동을 기리는 국경일.", "public")
    add(date(year, 5, 5), "어린이날", "어린이의 인격과 행복을 존중하는 날.", "public")
    add(date(year, 6, 6), "현충일", "순국선열과 호국영령을 추모하는 날.", "public")
    add(date(year, 8, 15), "광복절", "일제로부터의 광복을 기념하는 국경일.", "public")
    add(date(year, 10, 3), "개천절", "고조선 건국을 기리는 국경일.", "public")
    add(date(year, 10, 9), "한글날", "한글 창제를 기념하는 국경일.", "public")
    add(date(year, 12, 25), "성탄절", "크리스마스. 예수 탄생을 기념하는 날.", "public")

    seol = lunar_to_solar(year, 1, 1, False)
    if seol:
        add(seol - timedelta(days=1), "설날 연휴", "설날 전날.", "public")
        add(seol, "설날", "음력 정월 초하루. 우리 민족 최대 명절.", "public")
        add(seol + timedelta(days=1), "설날 연휴", "설날 다음 날.", "public")

    chuseok = lunar_to_solar(year, 8, 15, False)
    if chuseok:
        add(chuseok - timedelta(days=1), "추석 연휴", "추석 전날.", "public")
        add(chuseok, "추석", "음력 8월 15일. 한가위, 보름달과 함께하는 명절.", "public")
        add(chuseok + timedelta(days=1), "추석 연휴", "추석 다음 날.", "public")

    buddha = lunar_to_solar(year, 4, 8, False)
    add(buddha, "부처님오신날", "석가탄신일. 음력 4월 8일.", "public")

    daeboreum = lunar_to_solar(year, 1, 15, False)
    add(daeboreum, "정월대보름", "첫 보름달을 맞이하는 날. 오곡밥과 부럼.", "folk")

    dano = lunar_to_solar(year, 5, 5, False)
    add(dano, "단오", "음력 5월 5일. 쑥과 창포의 명절.", "folk")

    chilseok = lunar_to_solar(year, 7, 7, False)
    add(chilseok, "칠석", "견우와 직녀가 만나는 날.", "folk")

    jungyang = lunar_to_solar(year, 9, 9, False)
    add(jungyang, "중양절", "음력 9월 9일. 국화와 높이의 날.", "folk")

    _add_sub_holidays(table)
    _HOLIDAY_CACHE[year] = table
    return table


def describe_day(d: date) -> dict[str, Any]:
    weekday = WEEKDAYS_KR[d.weekday()]
    lunar = solar_to_lunar(d)
    tags: list[dict[str, str]] = []

    for name, note, kind in SOLAR_DAYS.get((d.month, d.day), []):
        tags.append({"kind": kind, "name": name, "note": note})

    year_table = public_and_lunar_holidays(d.year)
    for item in year_table.get(d, []):
        if not any(t["name"] == item["name"] for t in tags):
            tags.append(item)

    tags.extend(solar_term_on(d))

    public = [t for t in tags if t["kind"] == "public"]
    terms = [t for t in tags if t["kind"] == "solar_term"]
    memorials = [t for t in tags if t["kind"] in ("memorial", "folk")]

    if public:
        headline = public[0]["name"]
        kind_label = "공휴일"
    elif terms:
        headline = terms[0]["name"]
        kind_label = "절기"
    elif memorials:
        headline = memorials[0]["name"]
        kind_label = "기념일"
    else:
        headline = weekday
        kind_label = "평일"

    names = [t["name"] for t in tags]
    if names:
        summary = f"{d.year}년 {d.month}월 {d.day}일은 {weekday}이며, " + ", ".join(names) + "입니다."
    else:
        summary = f"{d.year}년 {d.month}월 {d.day}일은 {weekday}입니다. 특별한 공휴일·절기·기념일은 없는 날입니다."

    overlay_headline = f"{d.month}월 {d.day}일 {headline}"
    if headline != weekday:
        overlay_headline = f"오늘은 {headline}"
    else:
        overlay_headline = f"{d.month}월 {d.day}일 {weekday}"

    return {
        "date": d.isoformat(),
        "year": d.year,
        "month": d.month,
        "day": d.day,
        "weekday": weekday,
        "weekday_short": WEEKDAY_SHORT[d.weekday()],
        "lunar": lunar,
        "tags": tags,
        "public_holidays": public,
        "solar_terms": terms,
        "commemorations": memorials,
        "headline": headline,
        "kind_label": kind_label,
        "summary": summary,
        "overlay_headline": overlay_headline,
        "is_weekend": d.weekday() >= 5,
    }
