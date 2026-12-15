#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
jobs_inject.py — 종목 상세 화면에 '채용공고 현황' 칸과
                 '확인된 우대 법령이 없습니다' 칸을 덧붙인다 (배포본 dist/index.html 에만).  [v1.1]

■ 하는 일
  배포 꾸러미의 홈 화면(dist/index.html) 맨 끝에 작은 자료 묶음과 표시용 스크립트를 넣는다.
  방문자가 종목 상세 화면을 열면 그 스크립트가 두 가지를 그린다.
   1) 「법령 우대 현황」 칸 바로 아래에 「채용공고 현황」 칸: '최근 한 달 채용공고 ○○건' + [고용24에서 보기] 버튼.
      0건이면 '최근 한 달 새로 등록된 공고 없음' + [고용24에서 전체 기간 보기] 버튼.
   2) 우대 법령이 없는 종목에는 「법령 우대 현황」 칸을 같은 모양으로 그리고
      '확인된 우대 법령이 없습니다'라고 적는다.
   3) 두 칸이 또렷이 보이도록 왼쪽에 굵은 색 띠를 단다(우대현황=남색, 채용공고=금색).
      원본의 우대현황 칸 모양도 화면에서 이 모양으로 덧씌워진다(원본 파일은 그대로).
  저장소의 원본(q-page-outside_*.html)과 엑셀은 고치지 않는다. 종목 변천 안내 띠와 같은 방식이다.

■ 쓰는 법 (배포 지시서가 부른다 · 반드시 '우대법령 오버레이 주입' 단계 뒤에)
  python tools/jobs_inject.py dist/index.html [worknet_jobs.json] [--max-age-days 14]
  · worknet_jobs.json = Q-Radar 가 일요일 저녁마다 게시하는 종목별 채용공고 건수 파일.
    파일을 못 받았으면 이름을 빼고 부른다(그러면 2)만 동작).

■ 안전장치
  · 건수 파일이 없거나, 모양이 다르거나, 조회일(asof)이 --max-age-days(기본 14일)보다 오래됐으면
    채용공고 줄은 넣지 않는다(묵은 숫자 방지).
  · 건수 파일에 없는 종목(조회 실패 종목)은 그 종목 화면에서만 줄을 숨긴다. 0건과 '자료 없음'은 다르다.
  · 2)는 이번 배포에서 우대법령 자료가 실제로 들어갔을 때만 켠다. 자료를 못 받은 날에
    모든 종목에 '없습니다'라고 잘못 적는 일을 막기 위해서다.
  · 넣을 것이 하나도 없으면 파일을 건드리지 않는다. 이미 넣었으면 다시 넣지 않는다.
  · 넣을 자리(</body>)가 정확히 한 번 나오지 않거나 명찰(qpage-master)이 없으면
    아무것도 고치지 않고 실패(exit 1)로 끝낸다. 지시서는 이를 경고로만 남기고 배포를 계속한다.

■ 화면 쪽 전제 (원본 화면이 바뀌면 여기를 같이 봐야 한다)
  · 종목 상세 주소가 #/q/종목코드 이고, 본문이 <main id="app"> 안에 그려진다.
  · 우대 현황 칸의 id 가 preflaw 이고, 그 다음에 '한눈에 보는 종목 진단' 제목(h3.zt)이 온다.
  전제가 깨지면 화면에는 아무것도 덧붙지 않을 뿐, 기존 화면은 그대로다.

■ 문구·모양을 바꾸려면 아래 VIEW 안의 글자만 고친다.
"""
import datetime
import io
import json
import re
import sys

ANCHOR_END = '</body>'
MARK = 'id="qpage-jobs"'
NAV_URL = 'https://gjtjdwns1008-dev.github.io/hrdk-q-radar/'
KST = datetime.timezone(datetime.timedelta(hours=9))


def load_jobs(path, valid_codes, max_age):
    """건수 파일을 읽어 (asof, {종목코드: [자격면허코드, 건수]}) 를 돌려준다. 못 쓰면 (None, {})."""
    if not path:
        print('[채용공고] 건수 파일 없이 실행 — 채용공고 줄은 넣지 않음')
        return None, {}
    try:
        data = json.loads(io.open(path, encoding='utf-8').read())
    except Exception as e:  # 파일 없음 · JSON 아님
        print('[채용공고] 건수 파일을 읽지 못함(%s) — 줄을 넣지 않음' % type(e).__name__)
        return None, {}
    if not isinstance(data, dict) or data.get('version') != '1.0':
        print('[채용공고] version 이 1.0 이 아님 — 줄을 넣지 않음')
        return None, {}
    asof = data.get('asof')
    if not isinstance(asof, str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', asof):
        print('[채용공고] 조회일(asof) 형식이 다름 — 줄을 넣지 않음')
        return None, {}
    try:
        age = (datetime.datetime.now(KST).date() - datetime.date.fromisoformat(asof)).days
    except ValueError:
        print('[채용공고] 조회일(asof)이 없는 날짜 — 줄을 넣지 않음')
        return None, {}
    if age > max_age or age < -1:
        print('[채용공고] 조회일 %s — %d일 지남(허용 %d일) — 줄을 넣지 않음. Q-Radar 수집 점검 필요' % (asof, age, max_age))
        return None, {}
    items = data.get('items')
    if not isinstance(items, dict):
        print('[채용공고] items 가 없음 — 줄을 넣지 않음')
        return None, {}
    out, bad, extra = {}, 0, 0
    for cd, it in items.items():
        if cd not in valid_codes:
            extra += 1
            continue
        lic = it.get('lic') if isinstance(it, dict) else None
        cnt = it.get('count') if isinstance(it, dict) else None
        if (isinstance(lic, str) and re.fullmatch(r'\d{4,12}', lic)
                and isinstance(cnt, int) and not isinstance(cnt, bool) and cnt >= 0):
            out[cd] = [lic, cnt]
        else:
            bad += 1
    miss = sorted(c for c in valid_codes if c not in out)
    print('[채용공고] 조회일 %s(%d일 전) · 화면 종목 %d개 중 %d개 수록 · 0건 %d개 · 값 이상 %d개 · 화면에 없는 코드 %d개'
          % (asof, age, len(valid_codes), len(out), sum(1 for v in out.values() if v[1] == 0), bad, extra))
    if miss:
        print('[채용공고] 건수 없는 종목(그 화면에서만 줄 숨김) %d개: %s%s'
              % (len(miss), ', '.join(miss[:15]), ' …' if len(miss) > 15 else ''))
    if not out:
        return None, {}
    return asof, out


VIEW = r"""<style id="jx-style">
/* 두 칸을 또렷하게: 왼쪽 색 띠(우대현황=남색, 채용공고=금색). 우대현황 칸은 원본 모양 위에 덧씌운다 */
#preflaw,#jx-nopref{border:1px solid #BCC4D4!important;border-left:5px solid #1F3864!important;border-radius:3px!important;background:#fff!important;margin:12px 0 18px!important;padding:12px 14px 12px 15px!important}
#jx-jobs{border:1px solid #BCC4D4;border-left:5px solid #B08A1F;border-radius:3px;background:#fff;margin:12px 0 20px;padding:12px 14px 12px 15px}
#preflaw+#jx-jobs,#jx-nopref+#jx-jobs{margin-top:-8px}
#preflaw>div:first-child>b,#jx-nopref>div:first-child>b,#jx-jobs .jx-t{font-size:14px!important;color:var(--navy)}
#jx-jobs .jx-h{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
#jx-jobs .jx-s{font-size:11px;color:var(--muted)}
#jx-jobs .jx-go{margin-left:auto;font-size:11.5px;padding:5px 10px}
#jx-jobs .jx-b{margin-top:8px;font-size:12.5px;color:var(--ink)}
#jx-jobs .jx-n{font-size:19px;font-weight:800;color:var(--navy-deep);margin-left:4px}
#jx-jobs .jx-z{color:#4C5260}
#jx-jobs .jx-f{margin:6px 0 0;font-size:10.5px;line-height:1.5;color:var(--muted);word-break:keep-all}
</style>
<script>
/* Q-PAGE 덧붙임: 최근 한 달 채용공고 한 줄 + 우대 법령 없는 종목의 빈 칸 (tools/jobs_inject.py) */
(function(){
  var box=document.getElementById('qpage-jobs'),app=document.getElementById('app');
  if(!box||!app)return;
  var D;try{D=JSON.parse(box.textContent)}catch(e){return}
  var NAV='__NAV__',W24='https://www.work24.go.kr/wk/a/b/1200/retriveDtlEmpSrchList.do?';
  function kst(shift){var t=new Date(Date.now()+9*3600000+(shift||0)*86400000);
    return {y:t.getUTCFullYear(),m:t.getUTCMonth()+1,d:t.getUTCDate()}}
  function ymd(o){return ''+o.y+(o.m<10?'0':'')+o.m+(o.d<10?'0':'')+o.d}
  function link(lic,month){
    var q='cert='+lic+'&licParam='+lic+'&empTpGbcd=1&siteClcd=WORK';
    if(month)q+='&termSearchGbn=M-1&regDateStdtParam='+ymd(kst(-29))+'&regDateEndtParam='+ymd(kst(0));
    return W24+q+'&searchMode=Y&sortField=DATE&sortOrderBy=DESC&resultCnt=10&currentPageNo=1&pageIndex=1'}
  function fresh(){ /* 화면을 오래 열어 둔 경우에도 묵은 숫자를 보이지 않게 */
    if(!D.asof)return false;var p=D.asof.split('-');
    var a=Date.UTC(+p[0],+p[1]-1,+p[2]),n=kst(0),b=Date.UTC(n.y,n.m-1,n.d);
    return (b-a)/86400000<=(D.maxAge||14)}
  function el(html){var t=document.createElement('div');t.innerHTML=html;return t.firstElementChild}
  function draw(){
    var m=/^#\/?q\/(.+)$/.exec(location.hash||'');if(!m)return;
    var code;try{code=decodeURIComponent(m[1])}catch(e){return}
    var hs=app.querySelectorAll('h3.zt'),h3=null,i;
    for(i=0;i<hs.length;i++){if(hs[i].textContent.indexOf('한눈에 보는 종목 진단')>=0){h3=hs[i];break}}
    if(!h3)return;                                   /* 상세 화면이 아니거나 종목 없음 */
    var pref=app.querySelector('#preflaw');
    if(!pref&&D.prefOK&&!app.querySelector('#jx-nopref')){
      pref=el('<div id="jx-nopref" class="noprint" style="margin:12px 0 18px;border:1px solid #E4E7EF;border-radius:10px;padding:12px 14px;background:#FDFDFB">'
        +'<div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">'
        +'<b style="font-size:13px;color:var(--navy)">법령 우대 현황</b>'
        +'<span style="font-size:11px;color:var(--muted)">이 자격을 우대·요구하는 법령</span>'
        +'<a style="margin-left:auto;font-size:11.5px;font-weight:700;padding:5px 10px;border:1px solid var(--navy);border-radius:6px;color:var(--navy);background:#fff;text-decoration:none;white-space:nowrap" href="'+NAV+'" target="_blank" rel="noopener">법령 네비게이터에서 찾아보기 ↗</a>'
        +'</div>'
        +'<p style="margin:9px 0 0;font-size:12.5px;color:#4C5260">확인된 우대 법령이 없습니다</p>'
        +'<p class="fine" style="text-align:right;margin:8px 0 0;font-size:8.5px;color:var(--muted);opacity:.85;font-family:var(--display)">'+(D.prefAsof?D.prefAsof+' 기준 · ':'')+'출처: HRDK Q-Radar(매일 갱신)</p>'
        +'</div>');
      h3.parentNode.insertBefore(pref,h3);
    }
    if(!pref)pref=app.querySelector('#jx-nopref');
    var it=D.items&&D.items[code];
    if(!it||app.querySelector('#jx-jobs')||!fresh())return;
    var lic=it[0],n=it[1],p=D.asof.split('-'),when=(+p[1])+'월 '+(+p[2])+'일 조회';
    var main=n>0
      ?'<span>최근 한 달 채용공고</span> <b class="jx-n">'+n.toLocaleString('ko-KR')+'건</b>'
      :'<span class="jx-z">최근 한 달 새로 등록된 공고 없음</span>';
    var line=el('<div id="jx-jobs" class="noprint">'
      +'<div class="jx-h"><b class="jx-t">채용공고 현황</b><span class="jx-s">고용24에 최근 한 달 동안 새로 등록된 공고</span>'
      +'<a class="btn jx-go" target="_blank" rel="noopener" data-jx="'+(n>0?'m':'a')+'" href="'+link(lic,n>0)+'">'+(n>0?'고용24에서 보기 ↗':'고용24에서 전체 기간 보기 ↗')+'</a></div>'
      +'<div class="jx-b">'+main+'</div>'
      +'<p class="jx-f">고용24 인증 공고 · 상용직 기준 · '+when+' · 고용24 화면에서는 조금 더 많이 보일 수 있습니다 · 자료: 고용노동부 고용24</p>'
      +'</div>');
    var a=line.querySelector('a[data-jx="m"]');   /* 누르는 날 기준으로 '최근 30일'을 다시 맞춘다 */
    if(a){var fix=function(){a.href=link(lic,true)};a.addEventListener('mousedown',fix);a.addEventListener('touchstart',fix,{passive:true});a.addEventListener('focus',fix)}
    h3.parentNode.insertBefore(line,h3);
  }
  function safe(){try{draw()}catch(e){}}
  if(window.MutationObserver)new MutationObserver(safe).observe(app,{childList:true});
  window.addEventListener('hashchange',function(){setTimeout(safe,0)});
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){setTimeout(safe,0)});else safe();
})();
</script>
""".replace('__NAV__', NAV_URL)


def main(argv):
    args, max_age = [], 14
    i = 0
    while i < len(argv):
        if argv[i] == '--max-age-days' and i + 1 < len(argv):
            max_age = int(argv[i + 1]); i += 2
        else:
            args.append(argv[i]); i += 1
    if not args:
        print(__doc__); return 1
    html_path = args[0]
    jobs_path = args[1] if len(args) > 1 else None

    html = io.open(html_path, encoding='utf-8').read()
    if MARK in html:
        print('채용공고·우대현황 덧붙임 이미 있음 - 건너뜀'); return 0
    if html.count(ANCHOR_END) != 1:
        print('[실패] </body> 가 %d번 나옴 — 고치지 않음' % html.count(ANCHOR_END)); return 1
    m = re.search(r'<script type="application/json" id="qpage-master">\s*(.*?)\s*</script>', html, re.S)
    if not m:
        print('[실패] 명찰(qpage-master) 없음 — 고치지 않음'); return 1
    try:
        codes = set(json.loads(m.group(1).replace('<\\/', '</'))['items'].keys())
    except Exception:
        print('[실패] 명찰을 읽지 못함 — 고치지 않음'); return 1

    asof, items = load_jobs(jobs_path, codes, max_age)

    # 이번 배포에 우대법령 자료가 실제로 들어갔는지 (들어갔을 때만 '없습니다' 칸을 켠다)
    n_pref = len(re.findall(r'"pref_law"\s*:\s*\{', html))
    pref_ok = n_pref > 0
    pm = re.search(r'"pref_law"\s*:\s*\{.{0,1500}?"asof"\s*:\s*"(\d{4}-\d{2}-\d{2})"', html, re.S)
    pref_asof = pm.group(1) if (pref_ok and pm) else ''
    print('[우대현황] 우대법령이 들어간 종목 %d개 — 빈 칸 표시 %s%s'
          % (n_pref, '켬' if pref_ok else '끔(우대법령 자료가 안 들어간 배포)',
             (' · 없는 종목 %d개' % (len(codes) - n_pref)) if pref_ok else ''))

    if not items and not pref_ok:
        print('넣을 것이 없음 — 파일을 고치지 않음'); return 0

    payload = {'asof': asof or '', 'maxAge': max_age, 'prefOK': pref_ok, 'prefAsof': pref_asof, 'items': items}
    blob = json.dumps(payload, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    add = '<script type="application/json" id="qpage-jobs">' + blob + '</script>\n' + VIEW
    io.open(html_path, 'w', encoding='utf-8').write(html.replace(ANCHOR_END, add + ANCHOR_END))
    print('채용공고·우대현황 덧붙임 완료 (%s · 채용공고 %d종목 · 늘어난 크기 약 %.0fKB)'
          % (html_path, len(items), len(add.encode('utf-8')) / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
