"""카드뉴스 이미지 생성기: posts/<상태>/<글ID>/post.json -> slide_01.jpg ...
사용법: python scripts/render.py posts/pending/2026-12-19-xxx
"""
import json, sys, pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONT = str(ROOT / "fonts" / "NotoSansKR.ttf")
W, H = 1080, 1350
M = 96  # 여백

THEMES = {
    "green":  {"bg": "#EEF6EC", "accent": "#2F8F5B", "ink": "#1E2B22", "sub": "#5B6B5F", "chip": "#D5EBD3"},
    "peach":  {"bg": "#FFF1EA", "accent": "#E46F4A", "ink": "#2E211C", "sub": "#7A6258", "chip": "#FFDCCD"},
    "blue":   {"bg": "#EDF3FB", "accent": "#3D6FD1", "ink": "#1C2433", "sub": "#5A6478", "chip": "#D6E3F7"},
    "yellow": {"bg": "#FFF8E1", "accent": "#D99A00", "ink": "#2D2715", "sub": "#6F664A", "chip": "#FFECB0"},
}


def font(size, weight="Bold"):
    f = ImageFont.truetype(FONT, size)
    try:
        f.set_variation_by_name(weight)
    except Exception:
        pass
    return f


def wrap(draw, text, f, max_w):
    lines = []
    for para in str(text).split("\n"):
        words, cur = para.split(" "), ""
        for w in words:
            cand = (cur + " " + w).strip()
            if draw.textlength(cand, font=f) <= max_w:
                cur = cand
                continue
            if cur:
                lines.append(cur)
            cur = ""
            for ch in w:  # 아주 긴 단어는 글자 단위로 자름
                if draw.textlength(cur + ch, font=f) > max_w:
                    lines.append(cur); cur = ch
                else:
                    cur += ch
        lines.append(cur)
    return lines


def block(draw, xy, text, f, fill, max_w, gap=1.45):
    x, y = xy
    lh = int(f.size * gap)
    for line in wrap(draw, text, f, max_w):
        draw.text((x, y), line, font=f, fill=fill)
        y += lh
    return y


def footer(d, t, handle, idx, total):
    d.text((M, H - 110), handle, font=font(30, "Medium"), fill=t["sub"])
    s = f"{idx} / {total}"
    d.text((W - M - d.textlength(s, font=font(30, "Medium")), H - 110), s, font=font(30, "Medium"), fill=t["sub"])


def cover(d, t, s):
    y = 300
    if s.get("kicker"):
        kf = font(38, "Bold")
        kw = d.textlength(s["kicker"], font=kf)
        d.rounded_rectangle((M, y, M + kw + 56, y + 76), radius=38, fill=t["accent"])
        d.text((M + 28, y + 12), s["kicker"], font=kf, fill="white")
        y += 130
    y = block(d, (M, y), s["title"], font(92, "Black"), t["ink"], W - 2 * M, 1.3)
    if s.get("subtitle"):
        y += 30
        block(d, (M, y), s["subtitle"], font(44, "Medium"), t["sub"], W - 2 * M)
    d.text((M, H - 220), "옆으로 넘겨보세요  →", font=font(36, "Bold"), fill=t["accent"])


def tip(d, t, s):
    y = 170
    if s.get("no") is not None:
        d.ellipse((M, y, M + 120, y + 120), fill=t["accent"])
        nf = font(60, "Black")
        n = str(s["no"])
        d.text((M + 60 - d.textlength(n, font=nf) / 2, y + 18), n, font=nf, fill="white")
        y += 180
    y = block(d, (M, y), s["title"], font(68, "Black"), t["ink"], W - 2 * M, 1.3)
    y += 40
    d.rectangle((M, y, M + 90, y + 8), fill=t["accent"])
    y += 60
    y = block(d, (M, y), s.get("body", ""), font(44, "Regular"), t["ink"], W - 2 * M, 1.6)
    if s.get("note"):
        y += 40
        nf = font(36, "Medium")
        lines = wrap(d, s["note"], nf, W - 2 * M - 80)
        bh = len(lines) * int(36 * 1.5) + 60
        d.rounded_rectangle((M, y, W - M, y + bh), radius=28, fill=t["chip"])
        block(d, (M + 40, y + 28), s["note"], nf, t["ink"], W - 2 * M - 80, 1.5)


def end(d, t, s):
    y = 360
    y = block(d, (M, y), s["title"], font(80, "Black"), t["ink"], W - 2 * M, 1.3)
    y += 50
    block(d, (M, y), s.get("body", ""), font(44, "Medium"), t["sub"], W - 2 * M, 1.6)


LAYOUTS = {"cover": cover, "tip": tip, "end": end}


def render(post_dir):
    post_dir = pathlib.Path(post_dir)
    post = json.loads((post_dir / "post.json").read_text(encoding="utf-8"))
    cfg = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
    t = THEMES.get(post.get("theme", "green"), THEMES["green"])
    slides = post["slides"]
    out = []
    for i, s in enumerate(slides, 1):
        img = Image.new("RGB", (W, H), t["bg"])
        d = ImageDraw.Draw(img)
        LAYOUTS[s.get("type", "tip")](d, t, s)
        footer(d, t, cfg["handle"], i, len(slides))
        p = post_dir / f"slide_{i:02d}.jpg"
        img.save(p, "JPEG", quality=92)
        out.append(p.name)
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, render(p))
