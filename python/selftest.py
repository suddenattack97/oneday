# -*- coding: utf-8 -*-
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from calendar_kr import describe_day
from fortune import compose_batch, _is_dull_title
from image_gen import (
    generate_images, _overlap, render_poster, write_image_prompt,
    HOT_FRIDAY_MOTIFS, HOT_FRIDAY_SLOGANS, HOT_FRIDAY_STICKERS,
    _hot_friday_sticker, _quiet_blocked_sticker, _contains_geum, _inflate,
    _text_box, _font, FONT_SANS_B, _footer_options, WEEKDAY_EN, EN_FOOTERS,
    MEME_LAYOUTS,
)
from particles import find_particle_bugs
from PIL import Image

def uniq(xs):
    return len(xs) == len(set(xs))

def atoms(batch):
    s = set()
    for f in batch:
        s.update(f["sections"].values())
        s.add(f["poem"])
        s.add(f["lucky"]["phrase"])
        # first non-empty paragraph often the opener
        paras = [p.strip() for p in f["body"].split("\n") if p.strip()]
        if paras:
            s.add(paras[0])
    return s

def main():
    d = date(2026, 8, 28)
    info = describe_day(d)
    print("DAY", json.dumps({k: info[k] for k in ("date","weekday","headline","kind_label","summary","overlay_headline")}, ensure_ascii=False))
    print("TAGS", info["tags"])
    print("LUNAR", info["lunar"])

    for wd in WEEKDAY_EN:
        fake = dict(info)
        fake["weekday"] = wd
        for mood in (None, "quiet", "hot", "cool"):
            for lay in MEME_LAYOUTS:
                opts = _footer_options(fake, lay, "OFF", "OFF", mood)
                bad = [o for o in opts if o in EN_FOOTERS]
                assert not bad, f"English footer still in pool wd={wd} mood={mood} layout={lay}: {bad}"
    print("NO ENGLISH WEEKDAY FOOTERS IN POOL OK")

    a = compose_batch(info, 3)
    b = compose_batch(info, 3)
    print("\n===== BATCH A =====")
    for i, f in enumerate(a, 1):
        print(f"\n--- A{i} {f['title']} layout={f['layout']} seed={f['seed'][:20]} ---")
        print(f["body"][:900])
    print("\n===== BATCH B =====")
    for i, f in enumerate(b, 1):
        print(f"\n--- B{i} {f['title']} layout={f['layout']} seed={f['seed'][:20]} ---")
        print(f["body"][:900])
    bodies_a = [f["body"] for f in a]
    bodies_b = [f["body"] for f in b]
    assert len(set(bodies_a)) == 3, "batch A not distinct"
    assert len(set(bodies_b)) == 3, "batch B not distinct"
    assert set(bodies_a).isdisjoint(set(bodies_b)), "same date produced identical fortunes — cache?"

    shared = atoms(a) & atoms(b)
    print("\nSHARED FULL SENTENCES", len(shared))
    for x in sorted(shared):
        print("  ·", x[:120])
    assert len(shared) <= 1, f"two count=3 batches share too many sentences: {len(shared)}"

    for label, batch in (("A", a), ("B", b)):
        items = [f["lucky"]["item"] for f in batch]
        phrases = [f["lucky"]["phrase"] for f in batch]
        foods = [f["lucky"]["food"] for f in batch]
        times = [f["lucky"]["time"] for f in batch]
        works = [f["sections"]["work"] for f in batch]
        poems = [f["poem"] for f in batch]
        assert uniq(items), f"{label} lucky items reused: {items}"
        assert uniq(phrases), f"{label} lucky phrases reused: {phrases}"
        assert uniq(foods), f"{label} foods reused: {foods}"
        assert uniq(times), f"{label} times reused: {times}"
        assert uniq(works), f"{label} work sentences reused"
        assert uniq(poems), f"{label} poems reused"
        titles = [f["title"] for f in batch]
        assert uniq(titles), f"{label} titles collide: {titles}"
        chrome = (
            "일 —", "마음 —", "돈 —", "몸 —", "사람 —", "주의 —",
            "WORK", "LOVE", "MONEY", "HEALTH", "PEOPLE", "CAUTION",
            "일터에서는 이렇게", "마음에서는 이렇게", "주머니는 이렇게", "몸은 이렇게",
            "■ 일:", "■ 사랑:", "■ 재정:", "■ 건강:", "■ 인연:", "■ 주의:",
            "[일]", "[마음]", "[장부]",
        )
        n_bulgeum = 0
        for f in batch:
            blob = f["title"] + "\n" + f["body"] + "\n" + f["overlay_text"]
            bugs = find_particle_bugs(blob)
            assert not bugs, f"{label} particle bugs {bugs} in {f['title']}\n{blob[:400]}"
            assert not _is_dull_title(f["title"], info["weekday"], info["headline"]), f"{label} dull title {f['title']}"
            for c in chrome:
                assert c not in f["body"], f"{label} form chrome {c!r} in layout={f['layout']}\n{f['body'][:240]}"
            if "불금" in blob:
                n_bulgeum += 1
            assert "기운" not in blob, f"{label} stuffed 기운 in {f['title']}\n{blob[:240]}"
            assert "아니라" not in f["title"], f"{label} formulaic title {f['title']}"
            assert "퇴근" not in f["sections"]["work"], f"{label} WORK still says 퇴근: {f['sections']['work']}"
        if info["weekday"] == "금요일":
            assert n_bulgeum <= 1, f"{label} Friday batch overuses 불금 ({n_bulgeum}/3)"

    print("\nFORTUNE DISTINCTNESS OK")
    print("SENTENCE OVERLAP OK")
    print("PARTICLE GRAMMAR OK")
    print("LUCKY-ITEM UNIQUENESS OK")
    print("TITLE UNIQUENESS OK")
    print("LAYOUT VOICE OK")
    print("FRIDAY VOCAB CAP OK")
    print("NO 기운 / 퇴근-WORK / 아니라-TITLE OK")

    out = Path("/workspace/day-fortune/output")
    out.mkdir(exist_ok=True)
    sample = {
        "day": {k: info[k] for k in ("date", "weekday", "summary", "lunar")},
        "A": [
            {k: f[k] for k in ("title", "body", "overlay_text", "lucky", "seed", "layout")}
            for f in a
        ],
        "B": [
            {k: f[k] for k in ("title", "body", "overlay_text", "lucky", "seed", "layout")}
            for f in b
        ],
    }
    (out / "fortune_samples.json").write_text(
        json.dumps(sample, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    for y,m,dd in [(2026,2,17),(2026,3,1),(2026,3,2),(2026,8,15),(2026,8,17),(2026,10,9),(2026,12,25)]:
        x = describe_day(date(y,m,dd))
        print("HOLIDAY", x["date"], x["weekday"], x["headline"], [t["name"] for t in x["tags"]])

    imgs = generate_images(info, 3, str(out))
    sticker_sets = []
    for im in imgs:
        pil = Image.open(im["path"])
        print("IMAGE", im["path"], pil.size, "layout", im.get("layout"),
              "stickers", im.get("sticker_words"), "seal", im.get("seal_bbox"))
        print(" prompt:", im["prompt"][:180])
        assert pil.size == (1080, 1350), pil.size
        seal = tuple(im.get("seal_bbox") or ())
        assert len(seal) == 4, im
        for box in im.get("type_boxes") or []:
            assert not _overlap(seal, tuple(box)), (
                f"seal {seal} overlaps header type {box} layout={im.get('layout')}"
            )
        for box in im.get("shape_boxes") or []:
            assert not _overlap(seal, tuple(box)), (
                f"seal {seal} overlaps sun/moon/scatter {box} layout={im.get('layout')}"
            )
        for box in im.get("scatter_boxes") or []:
            assert not _overlap(seal, tuple(box)), (
                f"seal {seal} overlaps scatter {box} layout={im.get('layout')}"
            )
        for sbox in im.get("sticker_boxes") or []:
            for box in im.get("scatter_boxes") or []:
                assert not _overlap(tuple(sbox), tuple(box)), (
                    f"sticker {sbox} overlaps scatter {box} layout={im.get('layout')}"
                )
            for box in im.get("type_boxes") or []:
                assert not _overlap(tuple(sbox), tuple(box)), (
                    f"sticker {sbox} overlaps type {box} layout={im.get('layout')}"
                )
        for sbox in im.get("star_boxes") or []:
            for box in im.get("type_boxes") or []:
                assert not _overlap(tuple(sbox), tuple(box)), (
                    f"star {sbox} overlaps type {box} layout={im.get('layout')}"
                )
        words = im.get("sticker_words") or []
        boxes = im.get("sticker_boxes") or []
        assert len(words) == len(boxes), (
            f"sticker words consumed without boxes layout={im.get('layout')} words={words} boxes={boxes}"
        )
        if im.get("layout") == "sticker-bomb":
            assert len(boxes) >= 3, (
                f"sticker-bomb starved: words={words} boxes={boxes}"
            )
        else:
            assert len(boxes) >= 1, (
                f"{im.get('layout')} starved below 1: words={words} boxes={boxes}"
            )
        mood = im.get("palette_mood") or ""
        if mood == "quiet":
            assert (im.get("motif") or "") not in HOT_FRIDAY_MOTIFS, (
                f"quiet palette + hot motif {im.get('motif')} slogan={im.get('slogan')}"
            )
            assert not _contains_geum(im.get("slogan") or ""), (
                f"quiet palette + 금 slogan {im.get('slogan')!r} motif={im.get('motif')}"
            )
            assert (im.get("seal_style") or "") == "quiet", (
                f"quiet palette still uses {im.get('seal_style')} seal {im.get('seal_text')!r}"
            )
            assert not _contains_geum(im.get("seal_text") or ""), (
                f"quiet palette red-금 seal {im.get('seal_text')!r}"
            )
            for w in im.get("sticker_words") or []:
                assert not _quiet_blocked_sticker(w), (
                    f"quiet palette + 금/hot sticker {w!r} slogan={im.get('slogan')} mood={mood}"
                )
        foot = im.get("footer") or ""
        assert foot not in EN_FOOTERS, (
            f"English weekday footer {foot!r} layout={im.get('layout')} mood={mood}"
        )
        assert im.get("overlay_well") is False, (
            f"baked overlay well on {im.get('layout')} — posters should be full-bleed"
        )
        sticker_sets.append(set(words))
    slogans = [im.get("slogan") or "" for im in imgs]
    motifs = [im.get("motif") or "" for im in imgs]
    footers = [im.get("footer") if im.get("footer") is not None else "" for im in imgs]
    moods = [im.get("palette_mood") or "" for im in imgs]
    print("SLOGANS", slogans)
    print("MOTIFS", motifs)
    print("FOOTERS", footers)
    print("PALETTE_MOODS", moods)
    layouts = [im.get("layout") for im in imgs]
    print("LAYOUTS", layouts)
    assert layouts.count("card-news") <= 1, f"card-news dominates 3-up: {layouts}"
    assert layouts.count("impact-bars") <= 1, f"impact-bars form-like 3-up: {layouts}"
    if info["weekday"] == "금요일":
        assert uniq(slogans), f"Friday slogans collide: {slogans}"
        assert uniq(motifs), f"Friday motifs collide: {motifs}"
        assert sum("불금" in s for s in slogans) <= 1, slogans
        assert sum("불금" in m for m in motifs) <= 1, motifs
        assert sum("18:00" in m or "18시" in m for m in motifs) <= 1, motifs
        assert footers.count("금요일 · 평일") <= 1, f"Friday footer monotonous: {footers}"
        assert sum(m == "hot" for m in moods) <= 1, f"Friday palettes all neon: {moods}"
        assert not (moods and all(m == "hot" for m in moods)), moods
    for i in range(len(sticker_sets)):
        for j in range(i + 1, len(sticker_sets)):
            shared_st = sticker_sets[i] & sticker_sets[j]
            assert not shared_st, f"images {i+1} and {j+1} share sticker words {shared_st}"
    print("IMAGE SIZE OK")
    print("SEAL OFF GLYPHS OK")
    print("SEAL OFF SUN/MOON OK")
    print("STICKER UNIQUENESS OK")
    print("FRIDAY MOTIF DIVERSITY OK")
    print("SCATTER OCCUPANCY OK")
    print("FRIDAY FOOTER/PALETTE DIVERSITY OK")

    imgs_b = generate_images(info, 3, str(out))
    motifs_b = [im.get("motif") or "" for im in imgs_b]
    slogans_b = [im.get("slogan") or "" for im in imgs_b]
    print("MOTIFS RUN2", motifs_b)
    print("SLOGANS RUN2", slogans_b)
    if info["weekday"] == "금요일":
        assert set(motifs).isdisjoint(set(motifs_b)), (
            f"motifs reused across consecutive runs: {motifs} vs {motifs_b}"
        )
        assert set(slogans).isdisjoint(set(slogans_b)), (
            f"slogans reused across consecutive runs: {slogans} vs {slogans_b}"
        )
        assert uniq(motifs_b), f"run2 Friday motifs collide: {motifs_b}"
        assert uniq(slogans_b), f"run2 Friday slogans collide: {slogans_b}"
        for im in imgs_b:
            if (im.get("palette_mood") or "") == "quiet":
                assert (im.get("motif") or "") not in HOT_FRIDAY_MOTIFS, im
                assert not _contains_geum(im.get("slogan") or ""), im
                assert (im.get("seal_style") or "") == "quiet", im
                assert not _contains_geum(im.get("seal_text") or ""), im
                for w in im.get("sticker_words") or []:
                    assert not _quiet_blocked_sticker(w), im
                assert (im.get("footer") or "") not in EN_FOOTERS, im
            assert (im.get("footer") or "") not in EN_FOOTERS, im
            if im.get("layout") == "sticker-bomb":
                assert len(im.get("sticker_boxes") or []) >= 3, im
            else:
                assert len(im.get("sticker_boxes") or []) >= 1, im
            assert im.get("overlay_well") is False, im.get("layout")
        moods_b = [im.get("palette_mood") or "" for im in imgs_b]
        assert sum(m == "hot" for m in moods_b) <= 1, moods_b
        footers_b = [im.get("footer") if im.get("footer") is not None else "" for im in imgs_b]
        assert footers_b.count("금요일 · 평일") <= 1, footers_b
        layouts_b = [im.get("layout") for im in imgs_b]
        assert layouts_b.count("impact-bars") <= 1, layouts_b
        for im in imgs_b:
            seal = tuple(im.get("seal_bbox") or ())
            for box in (im.get("scatter_boxes") or []) + (im.get("shape_boxes") or []):
                assert not _overlap(seal, tuple(box)), (im.get("layout"), seal, box)
    print("CROSS-RUN MOTIF MEMORY OK")

    seol = describe_day(date(2026, 2, 17))
    imgs2 = generate_images(seol, 1, str(out))
    pil = Image.open(imgs2[0]["path"])
    assert pil.size == (1080, 1350)
    seal = tuple(imgs2[0].get("seal_bbox") or ())
    for box in imgs2[0].get("type_boxes") or []:
        assert not _overlap(seal, tuple(box)), (seal, box, imgs2[0].get("layout"))
    print("SEOL IMAGE", imgs2[0]["path"], pil.size, imgs2[0].get("layout"),
          "stickers", imgs2[0].get("sticker_words"))

    bomb_prompt = write_image_prompt(info, "selftest-sticker-bomb", layout="sticker-bomb",
                                     slogan="금요", motif="city night bus stop")
    bomb = render_poster(info, bomb_prompt, "selftest-sticker-bomb",
                         str(out / "verify_sticker-bomb.png"))
    print("STICKER-BOMB", bomb.get("layout"), "boxes", len(bomb.get("sticker_boxes") or []),
          "words", bomb.get("sticker_words"))
    assert bomb.get("layout") == "sticker-bomb"
    assert len(bomb.get("sticker_boxes") or []) >= 3, bomb.get("sticker_boxes")
    assert len(bomb.get("sticker_words") or []) == len(bomb.get("sticker_boxes") or [])
    print("STICKER-BOMB OCCUPANCY OK")

    md_prompt = write_image_prompt(info, "selftest-moon-disk", layout="moon-disk",
                                   slogan="금요", motif="streetlight and takeout bag")
    md = render_poster(info, md_prompt, "selftest-moon-disk",
                       str(out / "verify_moon-disk.png"))
    print("MOON-DISK", md.get("layout"), "giant", md.get("draw_giant"),
          "moon", md.get("hero_moon_bbox"), "type", md.get("type_boxes"))
    assert md.get("layout") == "moon-disk"
    assert md.get("draw_giant") is False, "moon-disk should skip giant punched type"
    moon = tuple(md.get("hero_moon_bbox") or ())
    assert len(moon) == 4, md
    assert (moon[2] - moon[0]) >= 200, f"moon-disk moon too small {moon}"
    for box in md.get("type_boxes") or []:
        assert not _overlap(moon, tuple(box)), (
            f"moon {moon} parked under type {box}"
        )
    for sbox in md.get("star_boxes") or []:
        for box in md.get("type_boxes") or []:
            assert not _overlap(tuple(sbox), tuple(box)), (
                f"star {sbox} clips type {box} on moon-disk"
            )
    print("MOON-DISK OFFSET OK")

    # occupancy boxes must include stroke so stars miss glyph outlines
    font = _font(FONT_SANS_B, 108)
    bare = _text_box(80, 310, "새해 복", font, pad=0, stroke_width=0)
    stroked = _text_box(80, 310, "새해 복", font, pad=0, stroke_width=4)
    bw, bh = bare[2] - bare[0], bare[3] - bare[1]
    sw, sh = stroked[2] - stroked[0], stroked[3] - stroked[1]
    assert sw >= bw and sh >= bh, (bare, stroked)
    assert (stroked[0] <= bare[0] and stroked[1] <= bare[1]
            and stroked[2] >= bare[2] and stroked[3] >= bare[3]), (bare, stroked)
    print("STROKE GLYPH BOX OK")

    seol_card = write_image_prompt(seol, "selftest-seol-card", layout="card-news",
                                   slogan="새해 복")
    seol_im = render_poster(seol, seol_card, "selftest-seol-card",
                            str(out / "verify_seol_card-news.png"))
    for sbox in seol_im.get("star_boxes") or []:
        for box in seol_im.get("type_boxes") or []:
            assert not _overlap(tuple(sbox), tuple(box)), (
                f"seol star {sbox} clips 새해 복 type {box}"
            )
            assert not _overlap(tuple(sbox), _inflate(tuple(box), 8)), (
                f"seol star {sbox} grazes 새해 복 corner {box}"
            )
    assert seol_im.get("overlay_well") is False
    print("SEOL CARD-NEWS STAR/WELL OK")

if __name__ == "__main__":
    main()
