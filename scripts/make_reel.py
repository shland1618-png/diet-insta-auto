"""카드뉴스 슬라이드를 릴스용 세로 영상(1080x1920, mp4)으로 만듭니다.
사용법: python scripts/make_reel.py posts/<상태>/<글ID>
"""
import json, pathlib, subprocess, sys, tempfile
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from render import THEMES, font  # noqa: E402
from make_music import make as make_music  # noqa: E402
import zlib

W, H = 1080, 1920


def make(post_dir):
    post_dir = pathlib.Path(post_dir)
    post = json.loads((post_dir / "post.json").read_text(encoding="utf-8"))
    t = THEMES.get(post.get("theme", "green"), THEMES["green"])
    slides = sorted(post_dir.glob("slide_*.jpg"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        lines = []
        for i, s in enumerate(slides):
            frame = Image.new("RGB", (W, H), t["bg"])
            frame.paste(Image.open(s), (0, (H - 1350) // 2))
            d = ImageDraw.Draw(frame)
            d.rectangle((0, 0, W, 150), fill=t["accent"])
            lab = post["slides"][0].get("kicker", "")
            f = font(48, "Bold")
            d.text(((W - d.textlength(lab, font=f)) / 2, 48), lab, font=f, fill="white")
            p = tmp / f"f{i:02d}.jpg"
            frame.save(p, quality=92)
            dur = 2.5 if i == 0 else 3.5
            lines += [f"file '{p}'", f"duration {dur}"]
        lines.append(f"file '{tmp / f'f{len(slides)-1:02d}.jpg'}'")
        (tmp / "list.txt").write_text("\n".join(lines))
        total = 2.5 + 3.5 * (len(slides) - 1)
        music = tmp / "music.wav"
        make_music(str(music), zlib.crc32(post_dir.name.encode()) % 1000, total + 1)
        out = post_dir / "reel.mp4"
        subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", str(tmp / "list.txt"),
            "-i", str(music),
            "-af", f"volume=0.7,afade=t=out:st={total - 1.5}:d=1.5",
            "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-profile:v", "high",
            "-preset", "medium", "-crf", "23", "-c:a", "aac", "-b:a", "128k",
            "-shortest", "-movflags", "+faststart", str(out)], check=True)
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(make(p))
