#!/usr/bin/env python3
"""Doi plugin Javis MKT (tac gia Pham Quang Dai) thanh "Friday Facebook MKT": ten hien thi, mau, logo, font FRIDAY.

    python3 friday/facebook-mkt/doi_giao_dien.py <thu-muc-javis-mkt-goc> <thu-muc-dich-moi> [https://dia-chi-friday <thu-muc-extension-moi>]

Ma cua plugin KHONG nam trong repo (goi goc khong kem giay phep). Giu nguyen tac gia, so ban.
Moi chu Javis thanh Friday, ke ca slug (javis-mkt -> friday-facebook-mkt) nen link la /ext/friday-facebook-mkt/.
Chi giu 3 ten cua loi FRIDAY ma plugin phai doc dung: JAVIS_STATE_DIR, JAVIS_TZ, javis-drive-oauth-token.json.
Tac gia ra ban moi: giai nen ban moi roi chay lai script nay.
"""
import base64,hashlib,re,shutil,sys
from pathlib import Path
SRC,D=Path(sys.argv[1]),Path(sys.argv[2])
if D.exists(): sys.exit(f"{D} da co, chon thu muc moi")
shutil.copytree(SRC,D)
TEN='Friday Facebook MKT'
P=D/'page.html.txt'
for f in D.rglob('*'):
    if not f.is_file() or '.b64' in f.name: continue
    t=o=f.read_text(encoding='utf-8')
    t=t.replace('Javis MKT',TEN)
    if f.name in('page.html.txt','popup.html.txt','popup.js.txt','background.js.txt','agent.js.txt','manifest.json'):
        t=re.sub(r'\bJavis\b','Friday',t)
    if f.name=='page.html.txt': t=re.sub(r'Friday(\s*<[^>]+>\s*)MKT(</)',r'Friday\1Facebook MKT\2',t)
    if f.name=='plugin.yaml':
        t=re.sub(r'(?m)^name: .*$','name: '+TEN,t); t=re.sub(r'(?m)^name_en: .*$','name_en: '+TEN,t)
        t=re.sub(r'\bJavis\b','Friday',t)
    if t!=o: f.write_text(t,encoding='utf-8')
PET='M -1 -13 C -18 -28 -32 -50 -28 -70 C -25 -87 -12 -98 3 -98 C 20 -98 31 -84 30 -67 C 29 -48 13 -31 -1 -13 Z'
def hoa(la): return ''.join(f'<path transform="rotate({a})" d="{PET}" fill="{"#B2987F" if a==0 else la}"/>' for a in range(0,360,60))
LOGO='<svg class="jlogo" aria-label="FRIDAY" xmlns="http://www.w3.org/2000/svg" viewBox="-104 -104 208 208">'+hoa('#F8F5EE')+'</svg>'
ICON='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-130 -130 260 260"><rect x="-130" y="-130" width="260" height="260" rx="56" fill="#032D23"/>'+hoa('#F8F5EE')+'</svg>'
CSS='''
  /* ---------- FRIDAY: xanh rung, vang dong, giay kem, font Be Vietnam Pro */
  html:not([data-theme=dark]) { --bg:#fffdf8; --card:#fff; --line:#e6dfd0; --line2:#d8ceb9; --tx:#1f2a28; --tx2:#3d4845; --mut:#5c635e; --mut2:#5c635e; --mut3:#7d8079;
    --pri:#0b4a3b; --prih:#032d23; --prib:#eaf1ed; --ring:#cfdfd7; --inf:#7a5a2c; --infb:#f8f1e4; --infl:#e2cfae;
    --soft:#f3eee2; --soft2:#faf6ed; --sidebg:#032d23; --topbg:rgba(255,253,248,.9); }
  html[data-theme=dark] { --bg:#0f1715; --card:#17211e; --line:#2c3a36; --line2:#3a4a45; --tx:#f4efe4; --tx2:#d2c9b7; --mut:#a69e8d; --mut2:#a69e8d; --mut3:#8d8778;
    --pri:#c9a46c; --prih:#d9b47e; --prib:#2a261b; --ring:#4d4229; --inf:#d9b47e; --infb:#2a261b; --infl:#57482c;
    --soft:#1e2a27; --soft2:#1a2522; --sidebg:#032d23; --topbg:rgba(15,23,21,.9); }
  body { font-family: 'Be Vietnam Pro', 'Segoe UI', Arial, sans-serif; }
  html[data-theme=dark] button.pri, html[data-theme=dark] .btn.pri, html[data-theme=dark] .chips button.on, html[data-theme=dark] .bdgf, html[data-theme=dark] .navlink .bdg.blue { color: #141a18; }
  /* thanh ben luon xanh rung o ca hai che do */
  nav.side { background: var(--sidebg); border-right-color: transparent; color: #f8f5ee; }
  nav.side .brand { color: #f8f5ee; font-size: 16px; font-weight: 700; } nav.side .brand .bn2 { color: #d9bf9f; } nav.side .brand .logo { border-radius: 0; }
  nav.side .navlink, nav.side .navgrp { color: #dcd8cb; } nav.side .navlink > i, nav.side .navgrp > i:first-child, nav.side .navgrp .chev { color: #b9b7a8; }
  nav.side .navlink:hover, nav.side .navgrp:hover, nav.side .ubtn:hover { background: rgba(248,245,238,.08); }
  nav.side .navlink.on, html[data-theme=dark] nav.side .navlink.on { background: rgba(178,152,127,.24); color: #fff; box-shadow: inset 3px 0 0 #b2987f; }
  nav.side .navlink.on > i { color: #d9bf9f; }
  nav.side .navsub { border-left-color: rgba(248,245,238,.16); }
  nav.side .navlink .bdg:not(.red) { background: rgba(248,245,238,.16); color: #f8f5ee; }
  nav.side .user, nav.side .sidefoot { border-top-color: rgba(248,245,238,.14); } nav.side .ubtn { color: #f8f5ee; } nav.side .ubtn .nm small { color: #b9b7a8; }
  nav.side .ubtn .cog { background: transparent; border-color: rgba(248,245,238,.24); color: #dcd8cb; } nav.side .ubtn:hover .cog, nav.side .ubtn.on .cog { color: #d9bf9f; border-color: #b2987f; }
  .umenu { color: var(--tx); }
  .tile .ic { background: rgba(178,152,127,.2); color: var(--inf); }
  .step .n, .av { background: rgba(178,152,127,.2); color: var(--inf); }
  .tile:hover { border-color: #b2987f; }
'''
t=P.read_text(encoding='utf-8')
t,n=re.subn(r'<svg class="jlogo".*?</svg>',lambda m:LOGO,t,count=1,flags=re.S); assert n==1
fav='data:image/svg+xml;base64,'+base64.b64encode(ICON.encode()).decode()
t,n=re.subn(r'<link rel="icon"[^>]*>',lambda m:f'<link rel="icon" href="{fav}">\n<link rel="stylesheet" href="/static/fonts/fonts.css">',t,count=1); assert n==1
for a,b in (('border-color: #155eef; background: rgba(21,94,239,.06)','border-color: var(--pri); background: var(--prib)'),('color: #155eef','color: var(--pri)'),('color:#155eef','color:var(--pri)')): t=t.replace(a,b)
t=re.sub(r'(\.gmark|\.gbox|\.gn) (\{[^}]*)#f79009',r'\1 \2#a8763e',t)
i=t.index('</style>'); t=t[:i]+CSS+t[i:]
P.write_text(t,encoding='utf-8')
f=D/'extension/popup.html.txt'; t=f.read_text(encoding='utf-8')
for a,b in {'#101828':'#032d23','#155eef':'#0b4a3b','#1d2430':'#1f2a28','background: #fff;':'background: #fffdf8;','#667085':'#5c635e','#f2f4f7':'#f3eee2','#475467':'#47504d','#344054':'#1f2a28','#d0d5dd':'#d8ceb9','#f9fafb':'#faf6ed','#eaecf0':'#e6dfd0','system-ui, -apple-system':"'Be Vietnam Pro', system-ui, -apple-system"}.items(): t=t.replace(a,b)
f.write_text(t,encoding='utf-8')
f=D/'extension/agent.js.txt'; t=f.read_text(encoding='utf-8'); t=t.replace('rgba(17,24,39,.88)','rgba(3,45,35,.94)'); f.write_text(t,encoding='utf-8')
for s in (16,32,48,128):
    (D/f'extension/icon{s}.png.b64.txt').write_text(base64.b64encode((Path(__file__).parent/f'icon{s}.png').read_bytes()).decode())
GIU=('JAVIS_STATE_DIR','JAVIS_TZ','javis-drive-oauth-token.json')
def friday(t):
    for i,g in enumerate(GIU): t=t.replace(g,f'\0{i}\0')
    for a,b in (('_javis_mkt','_friday_facebook_mkt'),('javis-mkt','friday-facebook-mkt'),('javis','friday'),('Javis','Friday'),('JAVIS','FRIDAY')): t=t.replace(a,b)
    for i,g in enumerate(GIU): t=t.replace(f'\0{i}\0',g)
    return t
for f in D.rglob('*'):
    if f.is_file() and '.b64' not in f.name: f.write_text(friday(f.read_text(encoding='utf-8')),encoding='utf-8')
if len(sys.argv)>4:   # xuat san extension nhu nut "Tai extension (.zip)" cua plugin
    O,E=sys.argv[3].rstrip('/'),Path(sys.argv[4]); E.mkdir(parents=True)
    ver=re.search(r'(?m)^version:\s*([0-9.]+)',(D/'plugin.yaml').read_text(encoding='utf-8')).group(1)
    for f in (D/'extension').iterdir():
        n=f.name[:-4] if f.name.endswith('.txt') else f.name; t=f.read_text(encoding='utf-8')
        if n.endswith('.b64'): (E/n[:-4]).write_bytes(base64.b64decode(t)); continue
        for a,b in (('__ORIGIN_PATTERN__',re.sub(r':\d+$','',O)+'/*'),('__ORIGIN__',O),('__SLUG__','friday-facebook-mkt'),('__EXT_VER__',ver)): t=t.replace(a,b)
        (E/n).write_text(t,encoding='utf-8')
h=hashlib.sha256()
for f in sorted(D.rglob('*')):
    if f.is_file(): h.update(str(f.relative_to(D)).encode()+b'\0'+f.read_bytes())
print('OK',D,h.hexdigest())
