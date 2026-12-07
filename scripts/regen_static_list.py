"""Rebuild the static publication list of index.html from PUBLICATIONS.md.

The site reads PUBLICATIONS.md at runtime; index.html also carries a copy of the
list, shown when GitHub cannot be reached and inside the artifact. This script
renders that copy with the same logic as parse/item/render in index.html.

Usage:
  python3 scripts/regen_static_list.py PUBLICATIONS.md [index.html] [--artifact OUT.html]

--artifact also writes a copy of index.html for the claude.ai artifact, with the
favicon paths made relative (publish favicon.ico, favicon.svg and
apple-touch-icon.png next to it).
"""
import json,re,sys
args=[a for a in sys.argv[1:]]
art=None
if '--artifact' in args:
    i=args.index('--artifact'); art=args[i+1]; del args[i:i+2]
if not args: sys.exit(__doc__)
md_path=args[0]; html_path=args[1] if len(args)>1 else 'index.html'
H=open(html_path,encoding='utf-8').read()
MEMBERS=json.loads(re.search(r'MEMBERS=(\[[^\]]*\])',H).group(1))
BLOB='https://github.com/matterofshapes/repository/blob/main/'
LABEL={'journal':'Published','preprint':'Preprint'}
EMPTY={'','—','-','–'}
def esc(s): return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
def attr(s): return esc(s).replace('"','&quot;')
def ab(u): return u if re.match(r'^[a-z]+:',u) else BLOB+re.sub(r'^\./','',u)
LINK=re.compile(r'\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)')
def fmt(s):
    s=esc(s); s=re.sub(r'\*\*([^*]+)\*\*',r'<b>\1</b>',s); return re.sub(r'\*([^*]+)\*',r'<i>\1</i>',s)
def inline(s):
    r='';p=0
    for m in LINK.finditer(s):
        r+=fmt(s[p:m.start()])+'<a href="'+attr(ab(m.group(2)))+'" target="_blank" rel="noopener">'+fmt(m.group(1))+'</a>';p=m.end()
    return r+fmt(s[p:])
def links(s):
    r=''
    for m in LINK.finditer(s):
        t=esc(m.group(1))
        if t.startswith('arXiv:'): t='arXiv:<span class="mono">'+t[6:]+'</span>'
        r+='<a href="'+attr(ab(m.group(2)))+'" target="_blank" rel="noopener">'+t+'</a>'
    for w in re.split(r'[\s,·]+',LINK.sub(' ',s)):
        if w not in EMPTY: r+='<span class="off" title="Not online yet">'+esc(w)+'</span>'
    return r
def authors(s):
    return ', '.join('<span class="me">'+esc(n)+'</span>' if n in MEMBERS else esc(n) for n in (x.strip() for x in s.split(',')) if n)
def kindOf(h):
    h=h.lower(); return 'prepreprint' if re.search(r'pre-?preprint|mined',h) else 'preprint' if 'preprint' in h else 'journal'
md=re.sub(r'<!--[\s\S]*?-->','',open(md_path,encoding='utf-8').read())
kind=None;items=[]
for line in re.split(r'\r?\n',md):
    m=re.match(r'^##\s+(.*)$',line)
    if m: kind=kindOf(m.group(1)); continue
    s=line.strip()
    if not kind or not s.startswith('|'): continue
    s=re.sub(r'^\|','',s); s=re.sub(r'\|$','',s)
    c=[x.strip() for x in s.split('|')]
    if len(c)<5 or not re.match(r'^\d{4}$',c[0]): continue
    items.append(dict(k=kind,y=int(c[0]),t=c[1],a=c[2],d=c[3],l=c[4]))
def item(p,label):
    v='' if p['d'] in EMPTY else '<span class="venue">'+inline(p['d'])+'</span>'
    return '<li class="pub" data-k="'+p['k']+'"><span class="kind k-'+p['k']+'">'+label+'</span><h4 class="pt">'+inline(p['t'])+'</h4><p class="pa">'+authors(p['a'])+'</p><p class="pv">'+v+links(p['l'])+'</p></li>'
items=[p for p in items if p['k']!='prepreprint']
ys=sorted({p['y'] for p in items},reverse=True)
out=[]
for i,y in enumerate(ys):
    lis=[item(p,LABEL[k]) for k in ('preprint','journal') for p in items if p['y']==y and p['k']==k]
    n=len(lis)
    out.append('<details class="yr"'+(' open' if i<2 else '')+'><summary><h3>'+str(y)+'</h3><span class="yr-n">'+str(n)+(' work' if n==1 else ' works')+'</span><span class="yr-t" aria-hidden="true"></span></summary><ol class="publist">\n'+'\n'.join(lis)+'\n</ol></details>')
new='\n'.join(out)
a=H.index('<div class="pubs fr">')+len('<div class="pubs fr">')
b=H.index('    </div>\n    <p class="pubs-empty"')
old=H[a:b]
lead=re.match(r'\s*',old).group(0)
H=H[:a]+lead+new+'\n'+H[b:]
H=re.sub(r'All our works, \d{4}–\d{4}\.','All our works, %d–%d.'%(min(ys),max(ys)),H,count=1)
open(html_path,'w',encoding='utf-8').write(H)
print(html_path,len(items),'works')

if art:
    A=re.sub(r'href="/(apple-touch-icon\.png|favicon\.ico|favicon\.svg)"',r'href="\1"',H)
    open(art,'w',encoding='utf-8').write(A); print('artifact copy:',art)
