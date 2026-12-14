#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
history_banner.py — 홈 화면 맨 위에 '종목 변천' 안내 띠를 덧붙인다 (배포본 dist/index.html 에만).

■ 하는 일
  배포 꾸러미의 홈 화면(dist/index.html) 본문 맨 앞에 남색 안내 띠 한 줄을 넣는다.
  띠의 버튼을 누르면 종목 변천 페이지(history/)로 간다.
  저장소의 원본(q-page-outside_*.html)은 고치지 않는다. 방문자 집계 스니펫과 같은 방식이다.

■ 쓰는 법 (배포 지시서가 부른다)
  python tools/history_banner.py dist/index.html

■ 안전장치
  · dist/history/index.html 이 없으면 띠를 넣지 않는다(갈 곳 없는 버튼 방지).
  · 이미 띠가 있으면 다시 넣지 않는다.
  · 넣을 자리(<main id="app">)가 정확히 한 번 나오지 않으면 아무것도 고치지 않고 실패로 끝낸다.
    지시서는 이 실패를 경고로만 남기고 띠 없이 배포를 계속한다.

■ 문구·모양을 바꾸려면 아래 BANNER 한 곳만 고친다.
"""
import io
import os
import sys

ANCHOR = '<main id="app">'
MARK = 'hx-bar'

BANNER = """<style>
.hx-bar{background:#152A4E;color:#fff;font-family:'Noto Sans KR','Malgun Gothic',sans-serif}
.hx-in{max-width:1080px;margin:0 auto;padding:10px 20px;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px 16px;font-size:15px;line-height:1.4;word-break:keep-all;text-align:center}
.hx-tag{background:#B08A1F;color:#fff;font-weight:700;font-size:12.5px;padding:2px 9px;border-radius:3px;letter-spacing:.04em}
.hx-in b{font-weight:700}
.hx-go{display:inline-block;background:#fff;color:#152A4E;font-weight:700;text-decoration:none;padding:6px 16px;border-radius:6px;white-space:nowrap}
.hx-go:hover,.hx-go:focus{background:#F3E7C3;outline:3px solid #B08A1F;outline-offset:1px}
@media print{.hx-bar{display:none}}
</style>
<nav class="hx-bar" aria-label="종목 변천 안내"><div class="hx-in"><span class="hx-tag">종목 변천</span><span>이름이 바뀌었거나 없어진 종목을 찾으세요? <b>2001년부터의 신설·폐지·통합·명칭변경</b>을 한곳에서 볼 수 있어요.</span><a class="hx-go" href="history/">옛 이름·연혁 찾아보기 →</a></div></nav>
"""


def main(argv):
    if len(argv) != 2:
        print('사용법: python tools/history_banner.py dist/index.html')
        return 2
    path = argv[1]
    target = os.path.join(os.path.dirname(path) or '.', 'history', 'index.html')
    if not os.path.isfile(target):
        print('종목 변천 페이지(%s)가 꾸러미에 없음 - 안내 띠 생략' % target)
        return 0
    html = io.open(path, encoding='utf-8').read()
    if MARK in html:
        print('안내 띠 이미 존재 - 건너뜀')
        return 0
    if html.count(ANCHOR) != 1:
        print('넣을 자리(%s)가 %d번 나옴 - 고치지 않고 종료' % (ANCHOR, html.count(ANCHOR)))
        return 1
    io.open(path, 'w', encoding='utf-8').write(html.replace(ANCHOR, BANNER + ANCHOR))
    print('종목 변천 안내 띠 주입 완료 (%s)' % path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
