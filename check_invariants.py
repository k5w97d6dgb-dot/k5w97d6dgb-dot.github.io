#!/usr/bin/env python3
"""웹 툴 허브 + 도구 페이지 동적 불변식 검사 (수동 실행 전용).

웹 툴 정비 합의(#750~#761, #771~#775)에 따른 불변식 검사 스크립트.
도구 수 N 을 숫자로 하드코딩하지 않고, 실제 파일(사이트맵·도구 디렉터리)에서
매번 다시 계산한다. 도구가 늘거나 줄면 검사 기준도 같이 움직인다.

검사 항목
  1. N 을 `projects/hub/sitemap.xml` URL 수와 `projects/` 실제 도구 디렉터리에서
     각각 계산 → 두 값이 일치해야 하고 N >= 2 (아니면 exit 1)
  2. 허브(`/`) 포함 전체 N+1 페이지에 `og:image:alt` 가 정확히 1건, 비어 있지 않음
  3. 각 도구 페이지 `.more-tools > ul.tool-cards` 에
       - 자기 제외 형제 카드 N-1개, 자기 링크 0, 중복 0
       - 허브 링크 2개 · 블로그 링크 1개 · 자기 canonical 유지
  4. 루트 허브 `projects/hub/index.html` 도구 카드 N개,
     `projects/hub/sitemap.xml` URL N+1개
  5. 개인정보 문자열 0건 (금지어 목록은 로컬 전용 비공개 파일에서 읽는다)

개인정보 금지어 목록 (중요)
  금지어 문자열은 이 파일(공개 저장소에 올라가는 코드)에 두지 않는다.
  같은 폴더의 `.privacy_patterns.local.json` 에만 두고 `.gitignore` 로 제외한다.
    { "patterns": ["...", "..."] }   또는   ["...", "..."]
  - 파일이 있으면: 그 목록으로 개인정보 검사를 함께 수행한다.
  - 파일이 없으면(공개 클론 등): 개인정보 검사만 미실시로 남기고,
    나머지 불변식(N 동적 계산·og:image:alt·9/0/0 형제 링크·허브/사이트맵 일치)은
    그대로 검사한 뒤 EX_CONFIG 종료코드로 끝낸다. 이때 확인한 파일 경로를
    stderr 에 한 줄로 출력한다. EX_CONFIG 는 이 '금지어 파일 누락' 한 갈래에만 쓴다.
  - 금지어 파일은 있는데 읽지 못하거나 형식이 잘못된 경우는 불변식 실패(exit 1)다.
  - 검사 대상(도구 목록) 자체가 없는 경우처럼 '건너뜀'은 `[SKIP] <사유>` 를
    출력하고 exit 0 으로 끝낸다(EX_CONFIG 와 구분).

실행 모드
  - 워크스페이스 모드: `projects/hub/index.html` 을 가진 상위 폴더를 찾으면
    허브 + 도구 페이지 전체를 검사한다(이 파일의 원래 용도).
  - 허브 단독 모드: 이 파일이 `index.html`·`sitemap.xml` 과 같은 폴더에 있는
    공개 허브 저장소 클론이면, 그 저장소만으로 검사할 수 있는 항목
    (N 계산·허브 카드 수·사이트맵 URL 수·허브 og:image:alt·canonical·개인정보)을
    검사하고, 도구 페이지 항목은 각 도구 저장소에 있으므로 건너뛴다고 알린다.

사용: python3 check_invariants.py
종료 코드:
  0  = 전부 통과 (또는 [SKIP] 사유를 출력하고 건너뜀)
  1  = 하나라도 실패(또는 금지어 파일이 있으나 읽지 못함)
  EX_CONFIG = 개인정보 금지어 파일(.privacy_patterns.local.json) 누락 한 갈래에만 (숫자 코드는 아래 return 한 곳에만 둔다)

※ CI/워크플로에 연결하지 않는다(수동 실행 전용). `.github/workflows` 를 만들지 말 것.
"""
import json
import re
import sys
from pathlib import Path

BASE = "https://k5w97d6dgb-dot.github.io"
HUB = BASE + "/"
BLOG = "https://nam100205.tistory.com/"
SELF_NAME = Path(__file__).name
SCRIPT_DIR = Path(__file__).resolve().parent

# 개인정보 금지어는 로컬 전용 비공개 파일에서만 읽는다 (공개 파일에 0건 유지).
PATTERNS_NAME = ".privacy_patterns.local.json"
PATTERNS_PATH = SCRIPT_DIR / PATTERNS_NAME

CARDS_RE = re.compile(r'<ul class="tool-cards">(.*?)</ul>', re.S)
HREF_RE = re.compile(r'<a class="tool-card" href="([^"]+)">')
HUB_CARD_RE = re.compile(r'<li class="tool-card">\s*<a href="([^"]+)">')
OG_ALT_RE = re.compile(r'<meta property="og:image:alt" content="([^"]*)"')
TW_ALT_RE = re.compile(r'<meta name="twitter:image:alt" content="([^"]*)"')
CANON_RE = re.compile(r'<link rel="canonical" href="([^"]+)">')

fails, notes = [], []
privacy_missing = False  # 금지어 파일 누락 — main 에서 EX_CONFIG 종료코드로 끝낸다


def err(msg):
    fails.append(msg)


def ok(msg):
    notes.append(msg)


def load_patterns():
    """로컬 전용 금지어 목록. 파일이 없으면 None (privacy_missing → EX_CONFIG)."""
    global privacy_missing
    if not PATTERNS_PATH.is_file():
        privacy_missing = True
        return None
    try:
        data = json.loads(PATTERNS_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        err(f"금지어 파일을 읽지 못했습니다: {PATTERNS_NAME} ({exc})")
        return None
    if isinstance(data, dict):
        items = data.get("patterns", [])
    elif isinstance(data, list):
        items = data
    else:
        err(f"금지어 파일 형식이 이상합니다: {PATTERNS_NAME} (배열 또는 {{\"patterns\": [...]}})")
        return None
    pats = [str(p) for p in items if str(p).strip()]
    if not pats:
        err(f"금지어 파일이 비어 있습니다: {PATTERNS_NAME}")
        return None
    return pats


def find_projects():
    """cwd 또는 스크립트 위치에서 projects/hub/index.html 을 가진 루트를 찾는다."""
    starts = [Path.cwd().resolve(), SCRIPT_DIR]
    for start in starts:
        for p in [start, *start.parents]:
            cand = p / "projects"
            if (cand / "hub" / "index.html").is_file():
                return cand
    return None


def scan_privacy(scan_root, patterns):
    """개인정보 문자열 0건 검사. patterns 가 None 이면 검사할 수 없다.

    - 파일 누락(privacy_missing): 여기서는 통과 표시를 남기지 않고 main 이 EX_CONFIG 로 끝낸다.
    - 파일은 있으나 읽기·형식 오류: load_patterns 가 이미 err() 를 남겼다(→ exit 1).
    """
    if patterns is None:
        return
    scan_exts = {".html", ".md", ".xml", ".txt", ".py", ".css", ".js", ".json"}
    skip_parts = {".git", "__pycache__", "snapshots"}
    scanned, hits = 0, []
    for p in sorted(scan_root.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in scan_exts:
            continue
        parts = set(p.relative_to(scan_root).parts)
        if p.name == PATTERNS_NAME:
            continue  # 금지어 목록 파일 자체는 로컬 전용이라 제외
        # 테스트·검사 스크립트는 금지어 목록을 '데이터'로 품고 있으므로 스캔 대상에서 뺀다
        # (공개 산출물이 아니라 로컬 검증 도구: tests/, test_*.py, check_*.py)
        if "tests" in parts or p.name.startswith(("test_", "check_")):
            continue
        if skip_parts & parts:
            continue
        scanned += 1
        text = p.read_text(encoding="utf-8", errors="replace")
        for b in patterns:
            if b in text:
                hits.append(f"{p.relative_to(scan_root)}: '{b}'")
    if hits:
        for h in hits:
            err(f"개인정보 {h}")
    else:
        ok(f"개인정보 0건 ({scanned}개 파일 스캔 · 금지어 {len(patterns)}개)")


def read(path):
    return path.read_text(encoding="utf-8")


def check_hub_page(hub_html, n_expected, mode_label):
    """허브 페이지: og:image:alt 1건 · 도구 카드 N개 · 빈 alt 없음."""
    alts = OG_ALT_RE.findall(hub_html)
    if len(alts) != 1:
        err(f"hub: og:image:alt {len(alts)}건 (기대 1건)")
    elif not alts[0].strip():
        err("hub: og:image:alt 값이 비어 있음")

    cards = HUB_CARD_RE.findall(hub_html)
    if n_expected is None:
        ok(f"hub: 도구 카드 {len(cards)}개 (사이트맵 없이 카드 수만 확인)")
    elif len(cards) != n_expected:
        err(f"hub: 도구 카드 {len(cards)}개 (기대 N={n_expected})")
    else:
        ok(f"hub({mode_label}): og:image:alt 1건 · 도구 카드 {len(cards)}개 (N)")

    # 도구 수 표기 문구: 'N가지' 1건 이상 · 'N-1가지' 잔존 0건
    if n_expected is not None:
        want = f"{n_expected}가지"
        stale = f"{n_expected - 1}가지"
        n_want = hub_html.count(want)
        n_stale = hub_html.count(stale)
        if n_want == 0:
            err(f"hub: '{want}' 문구 0건")
        elif n_stale > 0:
            err(f"hub: '{stale}' 잔존 {n_stale}건 ('{want}'로 통일해야 함)")
        else:
            ok(f"hub: '{want}' 문구 {n_want}건 · '{stale}' 잔존 0건")

    canon = CANON_RE.findall(hub_html)
    if canon and canon[0] != HUB:
        err(f"hub: canonical 값 이상 {canon[0]} (기대 {HUB})")


def run_hub_only():
    """공개 허브 저장소 단독 실행: 저장소만으로 확인 가능한 항목만 검사한다."""
    sitemap = SCRIPT_DIR / "sitemap.xml"
    hub_index = SCRIPT_DIR / "index.html"
    if not hub_index.is_file() or not sitemap.is_file():
        print(
            "[SKIP] 검사할 도구 목록이 없습니다 — "
            f"{SCRIPT_DIR} 에 index.html·sitemap.xml 이 없고 projects/hub/index.html 도 찾지 못했습니다"
        )
        return None

    print("[SKIP] 허브 단독 모드 — 도구 페이지 불변식(형제 카드 N-1개)은 각 도구 저장소에 있어 이 모드에서는 검사하지 않습니다")

    locs = re.findall(r"<loc>([^<]+)</loc>", read(sitemap))
    if HUB not in locs:
        err("사이트맵에 허브 URL이 없습니다")
    n_sitemap = len(locs) - 1
    if n_sitemap < 2:
        err(f"사이트맵 도구 URL {n_sitemap}개 (N >= 2 여야 검사가 의미 있음)")
    ok(f"N = {n_sitemap} (사이트맵 {len(locs)} URL = 허브 1 + 도구 {n_sitemap})")

    check_hub_page(read(hub_index), n_sitemap, "단독")

    if len(locs) != n_sitemap + 1:
        err(f"sitemap: URL {len(locs)}개 (기대 N+1={n_sitemap + 1})")
    else:
        ok(f"sitemap: URL {len(locs)}개 (N+1)")

    scan_privacy(SCRIPT_DIR, load_patterns())
    return n_sitemap


def run_workspace(root):
    """허브 + 도구 페이지 전체 검사 (워크스페이스 모드)."""
    # ── 1. N 동적 계산 ──────────────────────────────────────────────────────
    sitemap = root / "hub" / "sitemap.xml"
    if not sitemap.is_file():
        print(f"[SKIP] 도구 목록(사이트맵)이 없어 검사하지 않습니다 — 확인한 경로: {sitemap}")
        return None

    locs = re.findall(r"<loc>([^<]+)</loc>", read(sitemap))
    n_sitemap = len(locs) - 1  # 허브 1건 제외

    exclude_dirs = {"hub", "hub-live"}
    tool_dirs = sorted(
        d.name for d in root.iterdir()
        if d.is_dir() and d.name not in exclude_dirs and (d / "index.html").is_file()
    )
    n_dirs = len(tool_dirs)

    if n_sitemap != n_dirs:
        err(f"N 불일치: 사이트맵 {n_sitemap}개 vs 도구 디렉터리 {n_dirs}개")
    n = n_dirs
    if n < 2:
        err(f"도구 수 N={n} (N >= 2 여야 검사가 의미 있음)")

    # 사이트맵 슬러그 집합 == 디렉터리 집합
    sm_slugs = set()
    if HUB in locs:
        for loc in locs:
            if loc == HUB:
                continue
            m = re.fullmatch(re.escape(BASE) + r"/([^/]+)/", loc)
            if not m:
                err(f"사이트맵 URL 형식 이상: {loc}")
            else:
                sm_slugs.add(m.group(1))
        if sm_slugs != set(tool_dirs):
            err("사이트맵 슬러그 != 도구 디렉터리 "
                f"(사이트맵만 {sorted(sm_slugs - set(tool_dirs))} / 디렉터리만 {sorted(set(tool_dirs) - sm_slugs)})")
    else:
        err("사이트맵에 허브 URL이 없습니다")

    if n_sitemap == n_dirs and n >= 2:
        ok(f"N = {n} (사이트맵 {len(locs)} URL = 허브 1 + 도구 {n_sitemap}, 도구 디렉터리 {n_dirs})")

    # 도구 디렉터리 수 = sitemap URL-1 = 허브 카드 수 = N 단일 불변식
    hub_card_count = len(HUB_CARD_RE.findall(read(root / "hub" / "index.html")))
    if hub_card_count != n_dirs or len(locs) - 1 != n_dirs:
        err(f"불일치: 도구 디렉터리 {n_dirs} · sitemap URL-1 {len(locs) - 1} · 허브 카드 {hub_card_count}")
    else:
        ok(f"단일 불변식: 도구 디렉터리 {n_dirs} = sitemap URL-1 {len(locs) - 1} = 허브 카드 {hub_card_count} = N")

    # ── 2. og:image:alt : 허브 포함 N+1 페이지 ─────────────────────────────
    pages = [("hub", root / "hub" / "index.html")]
    pages += [(slug, root / slug / "index.html") for slug in tool_dirs]

    for name, path in pages:
        html = read(path)
        alts = OG_ALT_RE.findall(html)
        if len(alts) != 1:
            err(f"{name}: og:image:alt {len(alts)}건 (기대 1건)")
        elif not alts[0].strip():
            err(f"{name}: og:image:alt 값이 비어 있음")
        else:
            tw = len(TW_ALT_RE.findall(html))
            ok(f"{name}: og:image:alt 1건 (twitter:image:alt {tw}건)")

    # ── 3. 도구 페이지 카드·링크 불변식 ─────────────────────────────────────
    known = {f"{BASE}/{slug}/" for slug in tool_dirs}

    for slug in tool_dirs:
        path = root / slug / "index.html"
        html = read(path)
        self_url = f"{BASE}/{slug}/"

        sec = re.search(r'<section class="more-tools".*?</section>', html, re.S)
        if not sec:
            err(f"{slug}: section.more-tools 없음")
            continue
        m = CARDS_RE.search(sec.group(0))
        if not m:
            err(f"{slug}: .more-tools 안 ul.tool-cards 없음")
            continue
        hrefs = HREF_RE.findall(m.group(1))

        if len(hrefs) != n - 1:
            err(f"{slug}: 형제 카드 {len(hrefs)}개 (기대 N-1={n - 1})")
        if len(set(hrefs)) != len(hrefs):
            err(f"{slug}: 중복 링크 {len(hrefs) - len(set(hrefs))}건")
        if self_url in hrefs:
            err(f"{slug}: 자기 링크 {hrefs.count(self_url)}건")
        unknown = [h for h in hrefs if h not in known]
        if unknown:
            err(f"{slug}: 알 수 없는 카드 링크 {unknown}")

        outside = CARDS_RE.sub("", html)
        hub_links = outside.count(f'href="{HUB}"')
        blog_links = len(re.findall(re.escape('href="') + re.escape(BLOG), outside))
        canon = CANON_RE.findall(html)

        if hub_links != 2:
            err(f"{slug}: 허브 링크 {hub_links}개 (기대 2)")
        if blog_links != 1:
            err(f"{slug}: 블로그 링크 {blog_links}개 (기대 1)")
        if len(canon) != 1:
            err(f"{slug}: canonical {len(canon)}건 (기대 1)")
        elif canon[0] != self_url:
            err(f"{slug}: canonical 값 이상 {canon[0]} (기대 {self_url})")

        if (len(hrefs) == n - 1 and not unknown and self_url not in hrefs
                and len(set(hrefs)) == len(hrefs) and hub_links == 2
                and blog_links == 1 and canon == [self_url]):
            ok(f"{slug}: 카드 {len(hrefs)}개(N-1) · 자기 0 · 중복 0 · 허브 2 · 블로그 1 · canonical 유지")

    # ── 4. 루트 허브 카드 수 · 사이트맵 URL 수 ─────────────────────────────
    check_hub_page(read(root / "hub" / "index.html"), n, "워크스페이스")
    if len(locs) != n + 1:
        err(f"sitemap: URL {len(locs)}개 (기대 N+1={n + 1})")
    else:
        ok(f"sitemap: URL {len(locs)}개 (N+1)")

    # ── 5. 개인정보 문자열 0건 ─────────────────────────────────────────────
    scan_privacy(root, load_patterns())
    return n


def main():
    root = find_projects()
    if root is not None:
        n = run_workspace(root)
    else:
        n = run_hub_only()

    if n is None:
        # 검사할 도구 목록이 없는 경우 — [SKIP] 사유를 출력했고 정상 종료(0)
        return 0

    print("\n".join(f"  ✓ {msg}" for msg in notes))
    print()
    if fails:
        print("실패:")
        for f in fails:
            print("  ✗", f)
        print(f"\n불변식 검사 실패: {len(fails)}건 (N={n})")
        return 1
    if privacy_missing:
        print("개인정보 검사 미실시 — 금지어 파일(.privacy_patterns.local.json) 없음")
        print(
            "[EX_CONFIG] 개인정보 패턴 파일 누락 — 확인한 경로: " + str(PATTERNS_PATH.resolve()),
            file=sys.stderr,
        )
        return 78
    print(f"불변식 검사 통과: N={n} · {len(notes)}항목 · 실패 0")
    return 0


if __name__ == "__main__":
    sys.exit(main())
