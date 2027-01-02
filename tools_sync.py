"""무료 웹 툴 단일 소스 동기화 — 카드 내부링크 + README 도구 목록.

단일 소스: TOOLS (slug · 아이콘 마크 · 이름 · 카드 설명 · 허브 README 한 줄 · 프로필 표 이름/설명)

1) 각 도구 페이지 `.more-tools > ul.tool-cards` 를 '자기 자신만 제외한 형제 카드'로 재생성
   - 헤더 로고(허브 링크)·푸터 허브 링크·푸터 블로그 링크·canonical 은 건드리지 않는다.
2) `projects/hub/README.md`(목록)와 `projects/profile/README.md`(표)의
   `<!-- TOOLS_LIST_START -->` ~ `<!-- TOOLS_LIST_END -->` 사이를 TOOLS 로 재생성
   - 마커 규칙을 먼저 검사한다(`marker_problems`). 아래 중 하나라도 걸리면
     조용히 넘어가지 않고 **exit 1** 로 실패한다.
       · START 가 없음 · END 가 없음
       · START 중복(2개 이상) · END 중복(2개 이상)
       · END 가 START 보다 앞에 있음
   - 도구 개수(N)는 생성 구역 안에서만 쓴다. 마커 밖 본문에 `10개 도구` 같은
     수기 숫자를 두지 않는다(도구가 늘면 본문이 낡기 때문).

실행 위치(경로 매핑)
  공개 허브 저장소(`k5w97d6dgb-dot/k5w97d6dgb-dot.github.io`) 루트가 실행 기준이다.
  - 워크스페이스 모드: `projects/hub/index.html` 을 찾으면 ROOT=projects/ (카드: `{slug}/index.html`,
    README: `hub/README.md` · `profile/README.md`).
  - 허브 단독 모드: 공개 저장소 루트(`index.html`·`sitemap.xml`·`README.md` 가 같은 폴더)면
    ROOT=저장소 루트, README 대상은 `README.md` 하나이고, 도구 페이지가 없으므로 카드 동기화는
    조용히 넘기지 않고 `[SKIP]` 한 줄을 남긴 뒤 건너뛴다.

사용:
  python3 tools_sync.py                # 카드 + README 모두 반영
  python3 tools_sync.py --check        # 파일을 쓰지 않고 현재 상태만 검사
  python3 tools_sync.py --cards-only   # 카드만
  python3 tools_sync.py --readme-only  # README 목록만
"""
import re
import sys
from pathlib import Path

BASE = "https://k5w97d6dgb-dot.github.io"
BLOG_URL = "https://nam100205.tistory.com/"
BLOG_LABEL = "티스토리 블로그 · 디지털 꿀팁 연구소"
BLOG_DESC = "스마트폰 · PC · AI 실전 가이드"

# ── 단일 소스 ────────────────────────────────────────────────────────────────
TOOLS = [
    {"slug": "pdf-tools", "mark": "PDF", "name": "PDF 도구",
     "desc": "합치기 · 분할·페이지 추출 · 이미지↔PDF",
     "hub": "PDF 합치기·분할·이미지 변환",
     "pname": "로컬 무료 PDF 웹 툴",
     "pdesc": "서버 전송 없이 브라우저에서 바로 쓰는 PDF 합치기 · 분할 · 이미지 변환 도구"},
    {"slug": "image-tools", "mark": "IMG", "name": "이미지 도구",
     "desc": "용량 줄이기 · 리사이즈 · WebP/JPG/PNG 변환",
     "hub": "이미지 용량 줄이기·리사이즈·포맷 변환",
     "pname": "로컬 무료 이미지 웹 툴",
     "pdesc": "사진 용량 줄이기 · 리사이즈 · WebP·JPG·PNG 포맷 변환을 브라우저에서 바로"},
    {"slug": "image-crop", "mark": "CROP", "name": "이미지 자르기",
     "desc": "자르기 · 회전 · 반전, 비율 프리셋",
     "hub": "이미지 자르기·회전·반전",
     "pname": "로컬 무료 이미지 자르기 도구",
     "pdesc": "사진 구도를 다시 잡는 자르기 · 90° 회전 · 좌우/상하 반전, PNG·JPG·WebP 저장"},
    {"slug": "exif-cleaner", "mark": "EXIF", "name": "EXIF 제거기",
     "desc": "사진 EXIF·GPS 위치 정보 확인·삭제, 자동 재검사",
     "hub": "사진 EXIF·GPS 위치 정보 삭제",
     "pname": "로컬 무료 사진 EXIF·GPS 정보 삭제기",
     "pdesc": "사진에 숨은 EXIF·GPS 위치 정보를 확인하고 무손실로 삭제, 저장 전 재검사로 남은 0건 확인"},
    {"slug": "text-counter", "mark": "123", "name": "글자수 계산기",
     "desc": "글자수·바이트(UTF-8·EUC-KR·NEIS) 계산",
     "hub": "글자수·바이트 계산",
     "pname": "로컬 무료 글자수·바이트 계산기",
     "pdesc": "공백 포함·제외 글자수, NEIS·UTF-8·EUC-KR 바이트, 플랫폼별 제한 미리보기"},
    {"slug": "qr-maker", "mark": "QR", "name": "QR 메이커",
     "desc": "Wi-Fi · URL · 텍스트 QR 생성, SVG/PNG 저장",
     "hub": "QR 코드 생성",
     "pname": "로컬 무료 QR 메이커",
     "pdesc": "Wi-Fi·URL·텍스트·연락처 QR을 브라우저에서 만들고 SVG·PNG 저장, 인쇄용 안내 카드"},
    {"slug": "password-gen", "mark": "#", "name": "비밀번호 생성기",
     "desc": "비밀번호·패스프레이즈·PIN 생성과 강도 검사",
     "hub": "비밀번호 생성기",
     "pname": "로컬 무료 비밀번호 생성기",
     "pdesc": "암호학적 난수로 비밀번호·패스프레이즈·PIN 생성, 엔트로피와 추정 해독 시간으로 강도 확인"},
    {"slug": "unit-calc", "mark": "%", "name": "퍼센트·날짜·급여 계산기",
     "desc": "할인·증감률 · D-day · 시급↔연봉 환산",
     "hub": "퍼센트·날짜·급여 계산기",
     "pname": "로컬 무료 퍼센트·날짜·급여 계산기",
     "pdesc": "전체의 X%·증감률·할인가, 두 날짜 사이 일수·D-day, 시급↔연봉 환산과 실수령 참고 추정"},
    {"slug": "unit-converter", "mark": "↔", "name": "단위 변환기",
     "desc": "길이 · 무게 · 넓이(평) · 온도 · 데이터 · 속도 변환",
     "hub": "단위 변환기",
     "pname": "로컬 무료 단위 변환기",
     "pdesc": "길이·무게·넓이(평)·온도·데이터 용량·속도 6종 단위 변환, 2진/10진 선택과 전체 단위 표"},
    {"slug": "lotto-gen", "mark": "6/45", "name": "로또 번호 생성기",
     "desc": "포함수·제외수 설정, 보너스 번호, 1–10게임",
     "hub": "로또 6/45 번호 생성기",
     "pname": "로컬 무료 로또 6/45 번호 생성기",
     "pdesc": "1–45 중 6개를 암호학적 난수로 무작위 추첨, 1–10게임 · 포함수·제외수 · 보너스 번호 · 복사·TXT 저장"},
    {"slug": "utm-builder", "mark": "UTM", "name": "UTM 링크 빌더",
     "desc": "캠페인 UTM 링크 생성·분해, TXT/CSV 저장",
     "hub": "UTM 캠페인 링크 빌더·파서",
     "pname": "로컬 무료 UTM 링크 빌더",
     "pdesc": "utm_source·utm_medium·utm_campaign 등 UTM 5종과 채널 프리셋으로 캠페인 주소 생성, 이미 만든 UTM 주소 분해, 목록 TXT·CSV 저장"},
    {"slug": "prompt-builder", "mark": "PRMT", "name": "프롬프트 생성기",
     "desc": "규칙 기반 프롬프트 템플릿 조합, 전체 복사·TXT 저장",
     "hub": "규칙 기반 프롬프트 생성기",
     "pname": "로컬 무료 규칙 기반 프롬프트 생성기",
     "pdesc": "목적 12종·톤·출력 형식을 골라 프롬프트 문장을 조합, 100% 브라우저 처리"},
    {"slug": "json-formatter", "mark": "{}", "name": "JSON 포맷터",
     "desc": "JSON 정렬·압축·검증, 오류 줄·열, 트리 보기",
     "hub": "JSON 포맷터·검증기",
     "pname": "로컬 무료 JSON 포맷터·검증기",
     "pdesc": "JSON 정렬(2/4/탭)·압축·오류 줄·열·중복 키·큰 정수 경고·트리 보기, 100% 브라우저 처리"},
    {"slug": "text-diff", "mark": "DIFF", "name": "텍스트 비교기",
     "desc": "줄·글자 단위 diff, 나란히/합쳐 보기, HTML 리포트",
     "hub": "텍스트 비교기·Diff Checker",
     "pname": "로컬 무료 텍스트 비교기·Diff Checker",
     "pdesc": "두 텍스트의 줄·글자 단위 차이 비교, 나란히/합쳐 보기 · 한글 NFC 정규화 · CRLF→LF · Unified 복사 · .diff·.txt·HTML 리포트"},
    {"slug": "base64-url-codec", "mark": "B64", "name": "Base64·URL 코덱",
     "desc": "Base64 · Base64URL(JWT) · URL 인코딩, 오류 위치·원인 진단",
     "hub": "Base64·URL 인코더·디코더",
     "pname": "로컬 무료 Base64·URL 인코더·디코더",
     "pdesc": "Base64(RFC 4648)·Base64URL(JWT)·URL 인코딩을 브라우저에서 변환하고, 잘못된 문자·길이·패딩·UTF-8·%HH 오류의 정확한 위치와 원인 진단"},
    {"slug": "timestamp-converter", "mark": "TS", "name": "타임스탬프 변환기",
     "desc": "유닉스 타임스탬프 ↔ 날짜, 초·밀리초·JWT exp, UTC·KST",
     "hub": "유닉스 타임스탬프 변환기·JWT exp",
     "pname": "로컬 무료 유닉스 타임스탬프 변환기",
     "pdesc": "유닉스 타임스탬프를 초·밀리초·JWT exp 단위로 읽어 UTC·KST ISO 8601·한국어 형식·상대 시간으로 변환, 날짜 → 타임스탬프 역변환"},
    {"slug": "cron-explainer", "mark": "CRON", "name": "크론 표현식 해석기",
     "desc": "크론 표현식 5필드 분해, 다음 실행 시각 KST·UTC, 일·요일 OR 경고",
     "hub": "크론 표현식 해석기·다음 실행 시각",
     "pname": "로컬 무료 크론 표현식 해석기",
     "pdesc": "표준 5필드 크론 표현식을 한국어로 풀고 KST 고정 기준 다음 실행 시각 10회를 UTC와 나란히 계산, 일·요일 OR 경고·8년 탐색 상한"},
]

# 프로필 README 표의 표시 순서 (카드 순서와 별개로 관리)
PROFILE_ORDER = ["pdf-tools", "image-tools", "image-crop", "exif-cleaner", "lotto-gen", "utm-builder",
                 "prompt-builder", "json-formatter", "text-diff", "base64-url-codec", "timestamp-converter", "cron-explainer", "text-counter", "qr-maker", "password-gen",
                 "unit-calc", "unit-converter"]

BY_SLUG = {t["slug"]: t for t in TOOLS}

CARD = """      <li>
        <a class="tool-card" href="{base}/{slug}/">
          <span class="tool-mark" aria-hidden="true">{mark}</span>
          <span class="tool-name">{name}</span>
          <span class="tool-desc">{desc}</span>
        </a>
      </li>"""

OPEN = '<ul class="tool-cards">'
CLOSE = '    </ul>'
PATTERN = re.compile(r'(<ul class="tool-cards">)(.*?)(</ul>)', re.S)

START = "<!-- TOOLS_LIST_START -->"
END = "<!-- TOOLS_LIST_END -->"
MARKER_RE = re.compile(r"(<!-- TOOLS_LIST_START -->\n)(.*?)(\n<!-- TOOLS_LIST_END -->)", re.S)


def marker_problems(text):
    """README 마커 규칙 위반 목록 (빈 목록 = 정상 1쌍).

    START/END 가 정확히 1개씩, START 가 END 보다 앞에 있어야 한다.
    중복·순서 역전은 정규식이 조용히 '없음'으로 처리해 버리므로 먼저 따로 잡는다.
    """
    problems = []
    n_start = text.count(START)
    n_end = text.count(END)
    if n_start == 0:
        problems.append(f"START 마커 없음({START})")
    if n_end == 0:
        problems.append(f"END 마커 없음({END})")
    if n_start > 1:
        problems.append(f"START 마커 중복 {n_start}개(1개여야 함)")
    if n_end > 1:
        problems.append(f"END 마커 중복 {n_end}개(1개여야 함)")
    if n_start >= 1 and n_end >= 1 and text.index(END) < text.index(START):
        problems.append("END 마커가 START 마커보다 앞에 있음")
    return problems


def detect_root(starts):
    """실행 위치 → (ROOT, MODE). 찾지 못하면 (None, None).

    - 워크스페이스 모드('workspace'): `projects/hub/index.html` 이 있으면 ROOT=projects/
      (카드 `{slug}/index.html`, README `hub/README.md` · `profile/README.md`)
    - 허브 단독 모드('hub'): 공개 허브 저장소 루트(`index.html`·`sitemap.xml`·`README.md` 가
      같은 폴더)면 ROOT=그 저장소 루트 (README `README.md`, 도구 페이지 없음 → 카드 건너뜀)
    """
    for start in starts:
        for p in [start, *start.parents]:
            if (p / "projects" / "hub" / "index.html").is_file():
                return p / "projects", "workspace"
    for start in starts:
        for p in [start, *start.parents]:
            if ((p / "index.html").is_file() and (p / "sitemap.xml").is_file()
                    and (p / "README.md").is_file()):
                return p, "hub"
    return None, None


def find_projects():
    """cwd 또는 이 스크립트 위치에서 프로젝트 ROOT 를 찾는다(호환용 별칭)."""
    return detect_root([Path.cwd().resolve(), Path(__file__).resolve().parent])[0]


ROOT, MODE = detect_root([Path.cwd().resolve(), Path(__file__).resolve().parent])
if ROOT is None:
    sys.exit(
        "projects/hub/index.html(워크스페이스) 또는 index.html·sitemap.xml·README.md"
        "(공개 허브 저장소 루트)를 찾지 못했습니다"
    )


# ── 1. 도구 페이지 카드 ─────────────────────────────────────────────────────
def cards_for(slug):
    out = []
    for t in TOOLS:
        if t["slug"] == slug:
            continue
        out.append(CARD.format(base=BASE, **t))
    return "\n".join(out)


def sync_cards(slug, check=False):
    path = ROOT / slug / "index.html"
    if not path.is_file():
        raise SystemExit(f"[{slug}] index.html 이 없습니다: {path}")
    html = path.read_text(encoding="utf-8")
    matches = PATTERN.findall(html)
    if len(matches) != 1:
        raise SystemExit(f"[{slug}] ul.tool-cards 를 1개 찾지 못했습니다 (found {len(matches)})")
    new_block = OPEN + "\n" + cards_for(slug) + "\n" + CLOSE
    new_html = PATTERN.sub(lambda m: new_block, html, count=1)
    changed = new_html != html
    if not check and changed:
        path.write_text(new_html, encoding="utf-8")
    return changed


# ── 2. README 도구 목록 ─────────────────────────────────────────────────────
def render_list():
    # 도구 개수 N 은 생성 구역 안에서만 표기한다 (마커 밖 본문에 수기로 쓰지 않는다).
    lines = [f"무료 웹 툴 {len(TOOLS)}개 — 전부 브라우저 안에서만 동작합니다.", ""]
    lines += [f"- `{t['slug']}` — {t['hub']}" for t in TOOLS]
    lines.append(f"- 블로그: {BLOG_URL}")
    return "\n".join(lines)


def render_table():
    lines = [
        "| 프로젝트 | 무엇을 하나요 | 링크 |",
        "| :--- | :--- | :--- |",
    ]
    for slug in PROFILE_ORDER:
        t = BY_SLUG[slug]
        lines.append(f"| **{t['pname']}** | {t['pdesc']} | [바로 가기 →]({BASE}/{t['slug']}/) |")
    lines.append(f"| **{BLOG_LABEL}** | {BLOG_DESC} | [바로 가기 →]({BLOG_URL.rstrip('/')}) |")
    return "\n".join(lines)


def readme_targets(mode):
    """모드별 README 경로 매핑: 워크스페이스 projects/hub/ ↔ 공개 저장소 루트."""
    if mode == "workspace":
        return [
            ("hub/README.md", render_list),
            ("profile/README.md", render_table),
        ]
    return [
        ("README.md", render_list),
    ]


README_TARGETS = readme_targets(MODE)


def sync_readme(rel, renderer, check=False):
    path = ROOT / rel
    if not path.is_file():
        raise SystemExit(f"[README] 파일이 없습니다: {path}")
    text = path.read_text(encoding="utf-8")
    problems = marker_problems(text)
    if problems:
        raise SystemExit(
            f"[README] {rel}: 마커 검사 실패 — " + " / ".join(problems) +
            ". 마커가 규칙대로 없으면 조용히 건너뛰지 않고 실패합니다."
        )
    body = renderer()
    new_text = MARKER_RE.sub(lambda m: f"{START}\n{body}\n{END}", text, count=1)
    changed = new_text != text
    if not check and changed:
        path.write_text(new_text, encoding="utf-8")
    return changed


def main():
    args = set(sys.argv[1:])
    unknown = args - {"--check", "--cards-only", "--readme-only"}
    if unknown:
        raise SystemExit(f"알 수 없는 옵션: {' '.join(sorted(unknown))}")
    check = "--check" in args
    do_cards = "--readme-only" not in args
    do_readme = "--cards-only" not in args

    changed_total = 0
    if do_cards:
        if MODE == "workspace":
            for t in TOOLS:
                changed = sync_cards(t["slug"], check=check)
                changed_total += changed
                print(f"card  {t['slug']:<16} {'CHANGED' if changed else 'unchanged'}")
        else:
            print("[SKIP] 카드 동기화 — 허브 단독 모드(도구 페이지는 각 도구 저장소에 있어 이 저장소에는 없음)")
    if do_readme:
        for rel, renderer in README_TARGETS:
            changed = sync_readme(rel, renderer, check=check)
            changed_total += changed
            print(f"readme {rel:<22} {'CHANGED' if changed else 'unchanged'}")

    print(f"\n도구 {len(TOOLS)}개 · 페이지당 카드 {len(TOOLS) - 1}개 기준"
          f"{' · 허브 단독 모드' if MODE == 'hub' else ''}"
          f"{' · 검사 모드(쓰기 없음)' if check else ''} · 변경 {changed_total}건")


if __name__ == "__main__":
    main()
