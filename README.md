# 디지털 꿀팁 연구소 (Digital Tips Lab)

무료 웹 툴 모음 허브입니다. 도구 목록과 개수는 아래 구역에서 자동으로 갱신됩니다.

- https://k5w97d6dgb-dot.github.io/ — 이 허브

## 실행 기준

**이 공개 저장소(`k5w97d6dgb-dot/k5w97d6dgb-dot.github.io`)가 웹 툴 허브의 실행 기준입니다.**
스크립트와 목록은 이 저장소 루트에서 바로 실행합니다. 워크스페이스의 `projects/hub/` 는 같은 파일을 두는
작업 사본이며, `tools_sync.py` 는 공개 루트 ↔ `projects/hub/` 두 배치의 경로를 자동으로 구분해 매핑합니다.
<!-- TOOLS_LIST_START -->
무료 웹 툴 17개 — 전부 브라우저 안에서만 동작합니다.

- `pdf-tools` — PDF 합치기·분할·이미지 변환
- `image-tools` — 이미지 용량 줄이기·리사이즈·포맷 변환
- `image-crop` — 이미지 자르기·회전·반전
- `exif-cleaner` — 사진 EXIF·GPS 위치 정보 삭제
- `text-counter` — 글자수·바이트 계산
- `qr-maker` — QR 코드 생성
- `password-gen` — 비밀번호 생성기
- `unit-calc` — 퍼센트·날짜·급여 계산기
- `unit-converter` — 단위 변환기
- `lotto-gen` — 로또 6/45 번호 생성기
- `utm-builder` — UTM 캠페인 링크 빌더·파서
- `prompt-builder` — 규칙 기반 프롬프트 생성기
- `json-formatter` — JSON 포맷터·검증기
- `text-diff` — 텍스트 비교기·Diff Checker
- `base64-url-codec` — Base64·URL 인코더·디코더
- `timestamp-converter` — 유닉스 타임스탬프 변환기·JWT exp
- `cron-explainer` — 크론 표현식 해석기·다음 실행 시각
- 블로그: https://nam100205.tistory.com/
<!-- TOOLS_LIST_END -->

## 원칙

- 100% 정적 페이지, 외부 CDN·폰트·추적 스크립트 없음
- 모든 도구는 파일과 입력값을 서버로 보내지 않고 브라우저 안에서만 처리
- 개인정보를 담지 않음

## 파일

| 파일 | 설명 |
|---|---|
| `index.html` | 허브 페이지 (도구 카드 목록 + 블로그 링크) |
| `style.css` | 라이트/다크 자동 대응 반응형 스타일 |
| `robots.txt` | 크롤링 허용 + 사이트맵 위치 |
| `sitemap.xml` | 허브 + 도구 URL (도구 수 + 1) |
| `og-image.png` · `og-image-v2.png` · `og-image-v3.png` · `og-image-v4.png` · `og-image-v5.png` · `og-image-v6.png` · `og-image-v7.png` · `og-image-v8.png` · `og-image-v9.png` | 공유 미리보기 이미지 (1200×630) |
| `check_invariants.py` | 불변식 검사 스크립트 (수동 실행, CI 미연결) |
| `tools_sync.py` | 도구 카드·README 목록 동기화 스크립트 (워크스페이스 `projects/hub/` ↔ 공개 루트 경로 매핑) |
| `test_tools_sync.py` | 동기화 스크립트 단위 테스트 + 불변식 종료코드 판정(요약 줄: 통과 / 건너뜀 / 실패) |

## 검사 스크립트 (이 저장소 루트에서 실행)

```bash
python3 check_invariants.py    # N 동적 계산 · 카드/링크 불변식 · 개인정보 0건
python3 tools_sync.py          # README 도구 목록 동기화 (허브 단독 모드: 카드 동기화는 [SKIP])
python3 tools_sync.py --check  # 쓰기 없이 목록이 최신인지 검사
python3 test_tools_sync.py     # 단위 테스트 + 불변식 종료코드 판정 → 요약 줄
```

실행 결과(2026-12-20, 클론 루트에서 위 명령 그대로): `tools_sync.py` → 변경 0건(재실행도 변경 0건 · 멱등) · `tools_sync.py --check` → 변경 0건 · `test_tools_sync.py` → 요약: 통과 16 / 건너뜀 1 / 실패 0 · `check_invariants.py` → exit 78(EX_CONFIG: 개인정보 패턴 파일 누락, 확인 경로 stderr 1줄)

- `test_tools_sync.py` 는 `check_invariants.py` 종료코드를 판정합니다: `0` 통과 · `78` 은 건너뜀(실패로 세지 않음) · 그 외 실패. 요약 줄에 `통과 / 건너뜀 / 실패` 를 따로 표기합니다.
- `tools_sync.py` 는 도구 페이지가 없는 공개 허브 저장소 루트에서 실행하면 허브 단독 모드로 동작해 카드 동기화를 `[SKIP]` 한 줄 남기고 건너뛴 뒤, 이 `README.md` 의 도구 목록만 갱신합니다.
- `check_invariants.py` 는 개인정보 금지어 목록을 코드에 넣지 않고, 같은 폴더의
  로컬 전용 비공개 파일 `.privacy_patterns.local.json`(`.gitignore` 등록)에서 읽습니다.
  그 파일이 없으면 개인정보 검사만 미실시로 남기고 나머지 불변식을 그대로 검사한 뒤
  종료코드 78(EX_CONFIG)로 끝나며, 확인한 파일 경로를 stderr 에 한 줄로 출력합니다.
  검사할 도구 목록이 없는 경우처럼 건너뛸 때는 `[SKIP] <사유>` 를 출력하고 exit 0 입니다.
- 이 저장소에는 도구 페이지가 없으므로, 이 폴더만으로 실행하면 허브 단독 모드로
  동작해 저장소 안에서 확인 가능한 항목(도구 수 N·허브 카드 수·사이트맵 URL 수·
  `og:image:alt`·canonical·개인정보)만 검사합니다. 도구 페이지의 형제 카드 불변식은
  각 도구 저장소에 있으므로 작업 폴더(`projects/`)에서 실행할 때 함께 검사됩니다.
