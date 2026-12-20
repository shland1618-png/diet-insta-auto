"""승인된 게시물(posts/approved) 중 올릴 시간이 된 것을 인스타그램에 올립니다.
GitHub Actions에서 실행됩니다. 필요한 비밀값: IG_USER_ID, IG_ACCESS_TOKEN
"""
import datetime as dt, json, os, pathlib, shutil, sys, time
import urllib.parse, urllib.request, urllib.error

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip()
# 인스타 로그인 토큰(IG...)은 graph.instagram.com, 페이스북 로그인 토큰(EAA...)은 graph.facebook.com
HOST = "graph.facebook.com" if TOKEN.startswith("EAA") else "graph.instagram.com"
API = f"https://{HOST}/v25.0"
IG_ID = os.environ.get("IG_USER_ID", "").strip() or "me"
REPO = os.environ.get("GITHUB_REPOSITORY", "")
BRANCH = os.environ.get("GITHUB_REF_NAME", "main")
DRY = os.environ.get("DRY_RUN") == "1"
SHARE_REEL = "false"  # 릴스는 피드(프로필 격자)에 안 보이고 릴스 탭·추천에만 노출
CHECK = os.environ.get("CHECK_ONLY") == "1"  # 올리지 않고 연결만 확인


def call(path, method="POST", **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace").replace(TOKEN, "***")
        raise SystemExit(f"Instagram API 오류 {e.code} ({path}): {body}")


def caption_of(post):
    cap = post["caption"].strip()
    if post.get("ad"):
        cap = "[광고] " + cap
    if post.get("hashtags"):
        cap += "\n\n" + " ".join("#" + h.lstrip("#") for h in post["hashtags"])
    return cap[:2200]


def wait_ready(cid, tries=60):
    for _ in range(tries):
        st = call(cid, "GET", fields="status_code").get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise SystemExit(f"컨테이너 {cid} 상태: {st}")
        time.sleep(5)
    raise SystemExit(f"컨테이너 {cid} 준비 시간 초과")


def base_url(post_dir):
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/posts/{post_dir.parent.name}/{post_dir.name}"


def make_carousel(post_dir, post):
    urls = [f"{base_url(post_dir)}/{p.name}" for p in sorted(post_dir.glob("slide_*.jpg"))][:10]
    print(f"카드뉴스: {post_dir.name} / 이미지 {len(urls)}장")
    if DRY:
        print("\n".join(urls)); return None
    if len(urls) == 1:
        return call(f"{IG_ID}/media", image_url=urls[0], caption=caption_of(post))["id"]
    kids = [call(f"{IG_ID}/media", image_url=u, is_carousel_item="true")["id"] for u in urls]
    for k in kids:
        wait_ready(k)
    return call(f"{IG_ID}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption_of(post))["id"]


def make_reel(post_dir, post):
    url = f"{base_url(post_dir)}/reel.mp4"
    print(f"릴스: {post_dir.name} / {url}")
    if DRY:
        return None
    return call(f"{IG_ID}/media", media_type="REELS", video_url=url,
                caption=caption_of(post), share_to_feed=SHARE_REEL)["id"]


def publish(post_dir, kind):
    post = json.loads((post_dir / "post.json").read_text(encoding="utf-8"))
    cid = (make_reel if kind == "reel" else make_carousel)(post_dir, post)
    if cid is None:
        return "dry-run"
    wait_ready(cid)
    if CHECK:
        print(f"연결 확인 완료({kind}): 토큰, 계정, 파일 모두 정상이에요. (실제로 올리지는 않았어요)")
        return "check-only"
    return call(f"{IG_ID}/media_publish", creation_id=cid)["id"]


def due_at(at, now):
    return not at or dt.datetime.fromisoformat(at) <= now


def main():
    if CHECK:
        cands = [p for st in ("pending", "approved") for p in sorted((ROOT / "posts" / st).iterdir()) if (p / "post.json").exists()]
        if not cands:
            print("확인할 게시물이 없어요."); return
        publish(cands[0], "carousel")
        r = next((c for c in cands if (c / "reel.mp4").exists()), None)
        if r:
            publish(r, "reel")
        return
    now = dt.datetime.now(dt.timezone.utc)
    for d in sorted((ROOT / "posts" / "approved").iterdir()):
        f = d / "post.json"
        if not f.exists():
            continue
        post = json.loads(f.read_text(encoding="utf-8"))
        reel = post.get("reel")
        jobs = []
        if reel and (d / "reel.mp4").exists() and not reel.get("published_media_id") and due_at(reel.get("publish_at"), now):
            jobs.append("reel")
        if not post.get("published_media_id") and due_at(post.get("publish_at"), now):
            jobs.append("carousel")
        if not jobs:
            continue
        kind = jobs[0]  # 한 번에 하나씩만 올림
        media_id = publish(d, kind)
        if DRY:
            return
        if kind == "reel":
            post["reel"]["published_media_id"] = media_id
            post["reel"]["published_at"] = now.isoformat()
        else:
            post["published_media_id"] = media_id
            post["published_at"] = now.isoformat()
        f.write_text(json.dumps(post, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"올리기 완료({kind}): media id {media_id}")
        reel_done = not reel or not (d / "reel.mp4").exists() or post["reel"].get("published_media_id")
        if post.get("published_media_id") and reel_done:
            shutil.move(str(d), str(ROOT / "posts" / "published" / d.name))
        return
    print("지금 올릴 게시물이 없어요.")


if __name__ == "__main__":
    main()
