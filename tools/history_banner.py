#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
history_banner.py — 홈 화면에 '종목 변천' 안내 띠와 플로팅 버튼을 덧붙인다 (배포본 dist/index.html 에만).

■ 하는 일
  배포 꾸러미의 홈 화면(dist/index.html)에 두 가지를 넣는다.
   1) 본문 맨 앞에 남색 안내 띠 한 줄. 띠의 버튼을 누르면 종목 변천 페이지(history/)로 간다.
   2) 화면을 내리면 오른쪽 아래에 뜨는 플로팅 버튼 3개(연혁 · 주소 복사 · 맨 위로). Q-Radar 플로팅과 같은 자리·동작.
  저장소의 원본(q-page-outside_*.html)은 고치지 않는다. 방문자 집계 스니펫과 같은 방식이다.

■ 쓰는 법 (배포 지시서가 부른다)
  python tools/history_banner.py dist/index.html

■ 안전장치
  · dist/history/index.html 이 없으면 띠를 넣지 않는다(갈 곳 없는 버튼 방지).
  · 이미 띠가 있으면 다시 넣지 않는다.
  · 넣을 자리(<main id="app">, </body>)가 각각 정확히 한 번 나오지 않으면 아무것도 고치지 않고 실패로 끝낸다.
    지시서는 이 실패를 경고로만 남기고 띠 없이 배포를 계속한다.

■ 문구·모양을 바꾸려면 아래 BANNER(띠)와 FAB(플로팅 버튼)만 고친다.
"""
import io
import os
import sys

ANCHOR = '<main id="app">'
ANCHOR_END = '</body>'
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

FAB = r"""<style>
.hx-fab{position:fixed;right:18px;bottom:calc(22px + env(safe-area-inset-bottom,0px));display:flex;flex-direction:column;align-items:center;gap:10px;z-index:60;font-family:'Noto Sans KR','Malgun Gothic',sans-serif}
.hx-fab[hidden]{display:none}
.hx-fb{width:46px;height:46px;border-radius:50%;border:1px solid #D8DFE8;background:#fff;color:#1F3864;font-size:18px;font-weight:800;cursor:pointer;box-shadow:0 4px 14px rgba(20,40,70,.18);display:flex;align-items:center;justify-content:center;padding:0;font-family:inherit}
.hx-fb:hover{background:#F2F6FB}
.hx-fb:focus-visible,.hx-fh:focus-visible{outline:3px solid #B08A1F;outline-offset:2px}
.hx-ft{background:#1F3864;color:#fff;border-color:#1F3864}.hx-ft:hover{background:#152A4E}
.hx-fh{width:46px;height:46px;border-radius:50%;background:#B08A1F;color:#fff;text-decoration:none;font-size:13.5px;font-weight:800;letter-spacing:-.02em;display:flex;align-items:center;justify-content:center;box-shadow:0 4px 14px rgba(20,40,70,.28);border:1px solid #9A7818}
.hx-fh:hover{background:#9A7818}
.hx-toast{position:fixed;right:18px;bottom:calc(196px + env(safe-area-inset-bottom,0px));background:#152A4E;color:#fff;font-size:13px;padding:9px 14px;border-radius:10px;z-index:62;box-shadow:0 6px 18px rgba(0,0,0,.25);font-family:'Noto Sans KR','Malgun Gothic',sans-serif}
.hx-toast[hidden]{display:none}
@media(max-width:707px){.hx-fab{right:12px;bottom:calc(78px + env(safe-area-inset-bottom,0px))}.hx-toast{right:12px;bottom:calc(252px + env(safe-area-inset-bottom,0px))}}
@media print{.hx-fab,.hx-toast{display:none!important}}
</style>
<div class="hx-fab" id="hx-fab" hidden>
  <a class="hx-fh" href="history/" title="종목 연혁(신설·폐지·명칭변경) 보기" aria-label="종목 연혁 보기">연혁</a>
  <button type="button" class="hx-fb" id="hx-copy" title="현재 주소 복사" aria-label="현재 주소 복사">🔗</button>
  <button type="button" class="hx-fb hx-ft" id="hx-top" title="맨 위로" aria-label="맨 위로">↑</button>
</div>
<div class="hx-toast" id="hx-toast" role="status" hidden>주소가 복사되었습니다</div>
<script>
(function(){
  var fab=document.getElementById('hx-fab'),toast=document.getElementById('hx-toast');
  if(!fab)return;
  function show(){fab.hidden=(window.pageYOffset||document.documentElement.scrollTop)<300}
  window.addEventListener('scroll',show,{passive:true});show();
  document.getElementById('hx-top').addEventListener('click',function(){
    var calm=window.matchMedia&&window.matchMedia('(prefers-reduced-motion:reduce)').matches;
    window.scrollTo({top:0,behavior:calm?'auto':'smooth'})});
  document.getElementById('hx-copy').addEventListener('click',function(){
    var u=location.href,done=function(){toast.hidden=false;setTimeout(function(){toast.hidden=true},1800)};
    if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(u).then(done,function(){})}
    else{var t=document.createElement('textarea');t.value=u;document.body.appendChild(t);t.select();try{document.execCommand('copy');done()}catch(e){}document.body.removeChild(t)}});
})();
</script>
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
    for anchor in (ANCHOR, ANCHOR_END):
        if html.count(anchor) != 1:
            print('넣을 자리(%s)가 %d번 나옴 - 고치지 않고 종료' % (anchor, html.count(anchor)))
            return 1
    html = html.replace(ANCHOR, BANNER + ANCHOR).replace(ANCHOR_END, FAB + ANCHOR_END)
    io.open(path, 'w', encoding='utf-8').write(html)
    print('종목 변천 안내 띠·플로팅 버튼 주입 완료 (%s)' % path)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
