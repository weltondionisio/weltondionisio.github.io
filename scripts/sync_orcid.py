import json, urllib.request, re, html, pathlib, textwrap
from xml.sax.saxutils import escape
ORCID='0000-0002-3847-4418'
req=urllib.request.Request('https://pub.orcid.org/v3.0/'+ORCID+'/works',headers={'Accept':'application/json','User-Agent':'Portfolio ORCID sync'})
with urllib.request.urlopen(req,timeout=60) as response:
    data=json.load(response)
def val(d,k):
    return (d.get(k) or {}).get('value') or ''
def date(w):
    d=w.get('publication-date') or {}
    return tuple(int(val(d,k) or 0) for k in ('year','month','day'))
def doi(w):
    for e in (w.get('external-ids') or {}).get('external-id',[]):
        if e.get('external-id-type','').lower()=='doi' and e.get('external-id-relationship')=='self':
            return e.get('external-id-value','').lower().removeprefix('https://doi.org/')
    return ''
def title(w):
    return val(w.get('title') or {},'title')
works=[]
for g in data.get('group',[]):
    candidates=[w for w in g.get('work-summary',[]) if title(w)]
    if candidates:
        works.append(max(candidates,key=lambda w:(date(w),bool(doi(w)))))
works.sort(key=date,reverse=True)
selected=[]; seen=set()
for w in works:
    keys={title(w).casefold().strip()}
    if doi(w): keys.add(doi(w))
    if keys & seen: continue
    seen.update(keys); selected.append(w)
    if len(selected)==10: break
if len(selected)<10: raise RuntimeError('ORCID returned fewer than ten distinct works; preserving existing page')
p=pathlib.Path('index.html'); original=p.read_text()
pattern=r'<!-- ORCID:START -->[\s\S]*?<!-- ORCID:END -->'
old=re.search(pattern,original).group()
cards=re.findall(r'<a href="[^"]+"><picture>.*?</picture></a>',old,re.S)
heading=next((c for c in cards if 'publicacoes-v2' in c),'')
existing={re.search(r'href="https://doi.org/([^"]+)"',c).group(1).lower():c for c in cards if re.search(r'href="https://doi.org/([^"]+)"',c)}
out=[heading] if heading else []
assets=pathlib.Path('orcid-cards'); assets.mkdir(exist_ok=True)
for w in selected:
    d=doi(w); t=title(w); year=date(w)[0]; journal=val(w,'journal-title') or {'book-chapter':'Capítulo de livro','journal-article':'Artigo científico'}.get(w.get('type'),'Publicação')
    if d in existing:
        out.append(existing[d]); continue
    code=str(w['put-code']); url='https://doi.org/'+d if d else 'https://orcid.org/'+ORCID
    for mobile in (False,True):
        width=760 if mobile else 1200; fs=27 if mobile else 32; x=112 if mobile else 130
        lines=textwrap.wrap(t,width=43 if mobile else 65,break_long_words=False)
        height=110+len(lines)*(fs+8)+42
        texts=''.join(f'<text x="{x}" y="{83+i*(fs+8)}" font-family="Georgia,serif" font-size="{fs}" font-weight="bold" fill="#214d36">{escape(line)}</text>' for i,line in enumerate(lines))
        meta=escape(str(year or '')+' · '+journal)
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}"><rect width="100%" height="100%" rx="14" fill="#c6dfb9"/><circle cx="57" cy="60" r="34" fill="#a8cda1"/><g stroke="#214d36" stroke-width="3" fill="none"><path d="M40 43H56L73 43V73H56L40 73ZM56 43V73M45 51H51M61 51H68M45 58H51M61 58H68"/></g><text x="{x}" y="42" font-family="Georgia,serif" font-size="22" fill="#214d36">{meta}</text>{texts}<text x="{x}" y="{height-24}" font-family="Georgia,serif" font-size="18" fill="#214d36">{escape("DOI: "+d if d else "Ver no ORCID")}</text></svg>'
        (assets/(code+('-mobile' if mobile else '')+'.svg')).write_text(svg)
    out.append(f'<a href="{html.escape(url,quote=True)}"><picture><source media="(max-width: 767px)" srcset="orcid-cards/{code}-mobile.svg"><img src="orcid-cards/{code}.svg" width="100%" alt="{html.escape(t,quote=True)}"></picture></a>')
new='<!-- ORCID:START -->\n<p>\n'+'<br>\n'.join(out)+'\n</p>\n<!-- ORCID:END -->'
p.write_text(original[:re.search(pattern,original).start()]+new+original[re.search(pattern,original).end():])
