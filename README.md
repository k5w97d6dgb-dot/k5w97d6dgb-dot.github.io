# 디지털 꿀팁 연구소 (Digital Tips Lab)

무료 웹 툴 모음 허브입니다. 도구 목록과 개수는 아래 구역에서 자동으로 갱신됩니다.

- https://k5w97d6dgb-dot.github.io/ — 이 허브
<!-- TOOLS_LIST_START -->
무료 웹 툴 10개 — 전부 브라우저 안에서만 동작합니다.

- `pdf-tools` — PDF 합치기·분할·이미지 변환
- `image-tools` — 이미지 용량 줄이기·리사이즈·포맷 변환
- `image-crop` — 이미지 자르기·회전·반전
- `text-counter` — 글자수·바이트 계산
- `qr-maker` — QR 코드 생성
- `password-gen` — 비밀번호 생성기
- `unit-calc` — 퍼센트·날짜·급여 계산기
- `unit-converter` — 단위 변환기
- `lotto-gen` — 로또 6/45 번호 생성기
- `utm-builder` — UTM 캠페인 링크 빌더·파서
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
| `og-image.png` · `og-image-v2.png` | 공유 미리보기 이미지 (1200×630) |
| `check_invariants.py` | 불변식 검사 스크립트 (수동 실행, CI 미연결) |
| `tools_sync.py` | 도구 카드·README 목록 동기화 스크립트 |

## 검사 스크립트

```bash
python3 check_invariants.py    # N 동적 계산 · 카드/링크 불변식 · 개인정보 0건
python3 tools_sync.py --check  # 카드·README 목록이 최신인지 검사(쓰기 없음)
```

- `check_invariants.py` 는 개인정보 금지어 목록을 코드에 넣지 않고, 같은 폴더의
  로컬 전용 비공개 파일 `.privacy_patterns.local.json`(`.gitignore` 등록)에서 읽습니다.
  그 파일이 없으면 개인정보 검사만 미실시로 남기고 나머지 불변식을 그대로 검사한 뒤
  종료코드 78(EX_CONFIG)로 끝나며, 확인한 파일 경로를 stderr 에 한 줄로 출력합니다.
  검사할 도구 목록이 없는 경우처럼 건너뛸 때는 `[SKIP] <사유>` 를 출력하고 exit 0 입니다.
- 이 저장소에는 도구 페이지가 없으므로, 이 폴더만으로 실행하면 허브 단독 모드로
  동작해 저장소 안에서 확인 가능한 항목(도구 수 N·허브 카드 수·사이트맵 URL 수·
  `og:image:alt`·canonical·개인정보)만 검사합니다. 도구 페이지의 형제 카드 불변식은
  각 도구 저장소에 있으므로 작업 폴더(`projects/`)에서 실행할 때 함께 검사됩니다.
