"""projects/hub/og-image-v9.png (1200x630) 생성 — 17개 도구 기준.

실행: python3 projects/hub/og_gen.py
"""
from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
REG = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
OUT = "projects/hub/og-image-v9.png"


def font(size):
    return ImageFont.truetype(REG, size)


img = Image.new("RGB", (W, H))
px = img.load()
top = (5, 26, 24)
bottom = (8, 58, 53)
for y in range(H):
    t = y / (H - 1)
    row = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    for x in range(W):
        px[x, y] = row

d = ImageDraw.Draw(img)

for cx, cy, r, col in ((1090, -60, 260, (16, 86, 78)), (-100, 600, 220, (12, 68, 62))):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=col)

WHITE = (255, 255, 255)
TEAL = (45, 212, 191)
SOFT = (203, 222, 218)
DIM = (150, 190, 184)

# 상단 배지
badge = "서버 전송 없이 브라우저 안에서만"
bf = font(23)
bw = d.textlength(badge, font=bf)
x0, y0 = 64, 46
d.rounded_rectangle((x0, y0, x0 + bw + 60, y0 + 46), radius=23, outline=TEAL, width=2)
d.ellipse((x0 + 17, y0 + 19, x0 + 30, y0 + 32), fill=(52, 211, 153))
d.text((x0 + 41, y0 + 8), badge, font=bf, fill=(226, 245, 241))

# 제목
d.text((62, 120), "디지털 꿀팁 연구소", font=font(62), fill=WHITE, stroke_width=1, stroke_fill=WHITE)
d.text((62, 196), "무료 웹 툴 17가지", font=font(62), fill=TEAL, stroke_width=1, stroke_fill=TEAL)

# 설명
d.text((64, 276), "PDF · 이미지 · EXIF 삭제 · 글자수 · QR · 비밀번호 · 계산기 · Base64", font=font(22), fill=SOFT)
d.text((64, 308), "단위 변환 · 로또 · UTM · 프롬프트 · JSON · 텍스트 비교 · 타임스탬프 · 크론", font=font(22), fill=SOFT)

# 칩 (넘치지 않게 자동 줄바꿈)
chips = ["PDF 합치기", "용량 줄이기", "이미지 자르기", "EXIF 삭제", "글자수", "QR",
         "비밀번호", "계산기", "단위 변환", "로또", "UTM", "프롬프트", "JSON 정렬", "텍스트 비교", "Base64·URL", "타임스탬프", "크론 표현식", "로컬 처리"]
cf = font(20)
GAP, PADX, LIMIT = 9, 15, 748
cx, cy = 64, 352
for c in chips:
    cw = d.textlength(c, font=cf)
    if cx + cw + PADX * 2 > 64 + LIMIT:
        cx, cy = 64, cy + 44
    d.rounded_rectangle((cx, cy, cx + cw + PADX * 2, cy + 40), radius=20,
                        fill=(19, 60, 56), outline=(37, 106, 98))
    d.text((cx + PADX, cy + 5), c, font=cf, fill=(230, 244, 241))
    cx += cw + PADX * 2 + GAP

# 오른쪽 카드
cx0, cy0, cx1, cy1 = 812, 100, 1138, 440
d.rounded_rectangle((cx0, cy0, cx1, cy1), radius=24, fill=(7, 35, 32), outline=(45, 150, 136), width=2)
rows = [
    ("도구", "17가지 · 전부 무료"),
    ("파일", "내 기기 안에서만"),
    ("서버", "전송 · 저장 0"),
    ("회원가입", "필요 없음"),
]
ry = cy0 + 24
for label, value in rows:
    d.text((cx0 + 28, ry), label, font=font(19), fill=DIM)
    d.text((cx0 + 28, ry + 24), value, font=font(25), fill=WHITE)
    ry += 74

# 하단 구분선과 주소
d.line((64, 490, 1136, 490), fill=(31, 92, 85), width=2)
d.text((64, 512), "k5w97d6dgb-dot.github.io", font=font(27), fill=WHITE)
d.text((64, 562), "설치 없이 · 회원가입 없이 · 광고로 운영", font=font(20), fill=DIM)

img.save(OUT, "PNG", optimize=True)
print("saved", OUT, img.size)
