# 다이어트 인스타 자동 운영

- `posts/pending/` 검토 대기 → `posts/approved/` 올릴 글 → `posts/published/` 올린 글
- 글 하나 = 폴더 하나 (`post.json` + `slide_01.jpg` …)
- 이미지 만들기: `python scripts/render.py posts/pending/<폴더>`
- 업로드: GitHub Actions가 30분마다 `scripts/publish.py` 실행 (비밀값 IG_ACCESS_TOKEN, IG_USER_ID 필요)
- 토큰 연장: 매달 1일·15일 자동 (GH_PAT 있으면 새 토큰 저장까지)
