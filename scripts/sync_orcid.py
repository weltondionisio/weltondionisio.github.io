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
if not selected: raise RuntimeError('ORCID returned fewer than ten distinct works; preserving existing page')
p=pathlib.Path('index.html'); original=p.read_text()
pattern=r'<!-- ORCID:START -->[\s\S]*?<!-- ORCID:END -->'
old=re.search(pattern,original).group()
cards=re.findall(r'<a href="[^"]+"><picture>.*?</picture></a>',old,re.S)
existing={re.search(r'href="https://doi.org/([^"]+)"',c).group(1).lower():c for c in cards if 'raw.githubusercontent.com' in c and re.search(r'href="https://doi.org/([^"]+)"',c)}
out=['<h2>Artigos científicos</h2>']
icons={'marine':'<path d="M3 10Q7 5 11 10T19 10T27 10M3 17Q7 12 11 17T19 17T27 17M3 24Q7 19 11 24T19 24T27 24"/>','scorpion':'<path d="M9 15L4 10M9 17L3 20M12 13L8 7M12 19L8 25M17 13L21 8M17 19L21 24M20 16Q29 15 27 7Q26 3 22 5M8 15L5 12L2 13M8 18L5 21L2 20"/><ellipse cx="14" cy="16" rx="6" ry="4"/>','leaf':'<path d="M5 25Q2 6 26 4Q29 25 5 25ZM5 25L22 8M12 18L10 11M17 13L24 15"/>'}
for w in selected:
    d=doi(w); t=html.unescape(re.sub(r'<[^>]+>','',title(w))); year=date(w)[0]; journal=val(w,'journal-title') or {'book-chapter':'Capítulo de livro','journal-article':'Artigo científico'}.get(w.get('type'),'Publicação')
    if d in existing:
        out.append(existing[d]); continue
    url='https://doi.org/'+d if d else 'https://orcid.org/'+ORCID
    key=(t+' '+journal).lower()
    kind='marine' if re.search(r'marine|holothur|sea cucumber|dendrochirot|thyonidium|ocean|echinoderm|benthic|coast',key) else 'scorpion' if re.search(r'scorpion|buthid|tityus|ananteris|arachnid|intraguild|blae058',key+' '+d) else 'leaf'
    icon='<svg viewBox="0 0 30 30" aria-hidden="true"><g fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">'+icons[kind]+'</g></svg>'
    if kind=='scorpion':
        kind='scorpion-icon'
        icon='<span class="orcid-scorpion-art" aria-hidden="true"></span>'
    out.append(f'<a class="orcid-row" href="{html.escape(url,quote=True)}"><span class="orcid-meta"><span class="orcid-icon {kind}">{icon}</span>{year or ""} · {html.escape(journal)}<span class="orcid-arrow" aria-hidden="true">↗</span></span><strong class="orcid-title">{html.escape(t)}</strong><span class="orcid-doi"><b>{"DOI" if d else "ORCID"}</b> {html.escape(d)}</span></a>')
new='<!-- ORCID:START -->\n'+'\n'.join(out)+'\n<!-- ORCID:END -->'
p.write_text(original[:re.search(pattern,original).start()]+new+original[re.search(pattern,original).end():])
