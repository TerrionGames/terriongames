"""Regenerate the static Terrion website. Python 3.10+, standard library only."""
from pathlib import Path
from html import escape as e
import argparse
import json
import re

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / '_content'
ORIGIN = 'https://terriongames.com'
ORG = {'@type': 'Organization', '@id': ORIGIN + '/#studio', 'name': 'Terrion Games',
       'url': ORIGIN + '/', 'email': 'contact@terriongames.com'}
SITE = {'@type':'WebSite', '@id':ORIGIN+'/#website', 'url':ORIGIN+'/', 'name':ORG['name'],
        'publisher':{'@id':ORG['@id']}}
read = lambda path: json.loads((SRC / path).read_text(encoding='utf-8'))
ui = read('ui.json')
home = read('home.json')
guides = read('guides.json')
games = sorted((read(p) for p in (SRC/'games').glob('*.json')), key=lambda g:g['order'])
by_id = {g['id']:g for g in games}
featured = games[0]
outputs = {}
pages = []
def check(condition, message):
    if not condition:
        raise ValueError(message)

def root(lang):
    return '/ko/' if lang=='ko' else '/'

def game_url(game, lang):
    suffix = '' if lang=='en' else '_'+lang
    return '/'+game['slug']+suffix+'.html'

def article_url(guide,lang):
    return root(lang)+'date-ideas/'+guide['slug']+'/'

def local_name(game,lang):
    return game.get('localNames',{}).get(lang,game['name'])

def screens(game,lang):
    order=game.get('screenOrder',range(1,game.get('screenCount',0)+1))
    return [game['screenshots'].format(locale=lang,n=i) for i in order]

def tag(text):
    # JSON intended for a script element must not be able to close the element.
    return json.dumps(text,ensure_ascii=False,indent=2).replace('<',r'\u003c')

def app(game,lang):
    copy = game['locales'][lang]
    data = {'@type':['MobileApplication','VideoGame'],'@id':ORIGIN+game_url(game,'en')+'#app',
            'name':game['name'],'url':ORIGIN+game_url(game,lang),'description':copy['intro'],
            'applicationCategory':'GameApplication','genre':game['genre'],'operatingSystem':['iOS','Android'],
            'numberOfPlayers':{'@type':'QuantitativeValue','value':game['players']},
            'gamePlatform':['iOS','Android'],'publisher':{'@id':ORG['@id']},'image':ORIGIN+game['icon'],
            'downloadUrl':[game['ios'],game['android']],
            'offers':{'@type':'Offer','price':str(game['downloadPrice']),'priceCurrency':'USD',
                      'description':copy['price']}}
    if game.get('localNames'):
        data['alternateName']=list(game['localNames'].values())
    if screens(game,lang):
        data['screenshot']=[ORIGIN+p for p in screens(game,lang)]
    return data

ICONS={
 'gallery':'<rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="9" cy="9" r="2"/><path d="m4 18 4-4 3 3 5-6 5 6"/>',
 'globe':'<circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/>',
 'down':'<path d="m6 9 6 6 6-6"/>',
 'arrow':'<path d="M4 12h16m-7-7 7 7-7 7"/>',
 'prev':'<path d="M20 12H4m7-7-7 7 7 7"/>',
 'next':'<path d="M4 12h16m-7-7 7 7-7 7"/>',
 'close':'<path d="m6 6 12 12M6 18 18 6"/>',
 'menu':'<path d="M3 6h18M3 12h18M3 18h18"/>',
 'two':'<circle cx="9" cy="7" r="3.4"/><path d="M2 20v-1a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v1M16 4a3.5 3.5 0 0 1 0 6.6M18 14q4 1 4 6"/>',
 'one':'<rect x="6" y="2" width="12" height="20" rx="3"/><path d="M11 18.5h2"/>',
 'offline':'<path d="m3 3 18 18M2 8a16 16 0 0 1 3.1-2M9.5 4a16 16 0 0 1 12.5 4M5 12a10 10 0 0 1 4-2.4M15 9.5q2 .6 4 2.5M8 16a6 6 0 0 1 7.8 0M12 20h.01"/>',
 'cards':'<rect x="8" y="4" width="12" height="17" rx="2" transform="rotate(10 14 12)"/><path d="m5 18-2-13q0-2 2-2l5-.8"/><path fill="currentColor" stroke="none" d="M14 11c-2.5-3.7-6 0-.5 4.3 6-3 3.8-7.3.5-4.3Z"/>',
 'star':'<path stroke="none" fill="currentColor" d="M10 1C8.8 8.4 8 9.8 1 11.7c7.5 1.7 8.1 3.1 9 11.3 1.4-8.3 2.5-9.5 9-11.3C12.3 10 11.1 8.4 10 1Zm10 0c-.5 3-.9 3.4-3.7 4 2.6.6 3.3 1.3 3.7 4 .4-2.7.9-3.4 4-4-3.1-.6-3.6-1-4-4Z"/>'
}
def icon(key):
    return f'<svg aria-hidden="true" class="i i-{key}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONS[key]}</svg>'

def brand(lang):
    return f'''<a class="brand" href="{root(lang)}" aria-label="{home.get(lang,home['en'])['homeLabel']}">
    <img src="/assets/terrion.svg" alt="" width="42" height="42"><span>Terrion Games</span></a>'''

def header(lang,kind,game,alts):
    t=ui[lang]
    name=local_name(game,lang)
    dest=game_url(game,lang)
    if lang in home:
        h=home[lang]
        links=[(dest,name),(dest+'#how',t['how']),(root(lang)+'#ideas',h['ideas']),
               ((root(lang) if kind!='game' else dest)+'#faq',h['faq'])]
    else:
        links=[('/',t['back']),('#how',t['how'])]
        if screens(game,lang): links.append(('#preview',t['gallery']))
        if game.get('packs'): links.append(('#packs',t['packs']))
    if kind=='game' and not game['locales'][lang].get('faq'):
        links=[link for link in links if not link[0].endswith('#faq')]
    nav=''.join(f'<a href="{p}">{e(txt)}</a>' for p,txt in links)
    # A home visitor can also go straight to any localized version of the featured game.
    choices = alts if kind!='home' else {l:alts.get(l,game_url(game,l)) for l in game['locales']}
    options=''.join(f'<a lang="{l}" hreflang="{l}" href="{p}"'+(' aria-current="page"' if l==lang else '')+'>'+e(ui[l]['name'])+'</a>' for l,p in choices.items())
    return f'''<header><div class="wrap top">{brand(lang)}
    <nav>{nav}</nav>
    <details class="picker"><summary aria-label="{e(t['lang'])} · {e(t['name'])}">{icon('globe')}<span>{e(t['name'])}</span>{icon('down')}</summary><div class="popup">{options}</div></details>
    <details class="small-nav"><summary aria-label="{e(name)} {e(t['back'])}">{icon('menu')}</summary><div class="popup">{nav}</div></details>
    </div></header>'''

def footer(lang,game):
    t=ui[lang]
    return f'''<footer><div class="wrap foot">{brand(lang)}
    <a href="mailto:contact@terriongames.com">contact@terriongames.com</a>
    <a href="{game['privacy']}">{e(t['privacy'])}</a>
    <small>© 2026 Terrion Games · {home.get(lang,home['en'])['location']}</small>
    </div></footer>'''

def stores(game,lang,where):
    links=''
    for store,file,name in [('ios','app-store','App Store'),('android','google-play','Google Play')]:
        links+=f'<a href="{e(game[store])}" data-game="{game["id"]}" data-store="{store}" data-slot="{where}" aria-label="{e(local_name(game,lang))} · {name}"><img src="/assets/{file}.svg" width="162" height="48" alt="{name}"></a>'
    return f'<div class="stores">{links}</div><p class="price">{e(game["locales"][lang]["price"])}</p>'

def hero(game,lang,kind):
    t=game['locales'][lang]
    name=e(game['name'])
    first,gap,last=name.partition(' ')
    intro=t.get('pitch',t['intro']) if kind=='home' else t['intro']
    specs=''.join(f'<span>{icon(k)}{e(t[k])}</span>' for k in ('two','one','offline') if t.get(k))
    artwork=f'<img src="{game["art"]}" fetchpriority="high" alt="">'
    if game.get('artLayers'):
        layers=''.join(f'<img class="die die-{i}" src="{e(src)}" width="420" height="420" alt="">' for i,src in enumerate(game['artLayers']))
        artwork=f'<div class="scene">{artwork}{layers}</div>'
    shortcut=''
    if screens(game,lang):
        label=home.get(lang,{}).get('seeScreens',ui[lang]['gallery'])
        shortcut=f'<a class="shotlink" href="#preview" data-screens="hero">{icon("gallery")}{e(label)}</a>'
    return f'''<section class="hero" id="download">
    <div class="world" aria-hidden="true">{artwork}</div>
    <div class="wrap"><div class="copy"><div class="specs">{specs}</div>
    <h1 class="game-name">{first}{gap}<span>{last}</span></h1>
    <p class="pitch">{e(intro)}</p>
    {stores(game,lang,'hero')}{shortcut}</div></div></section>'''

def faq(game,lang):
    questions=game['locales'][lang].get('faq',[])
    if not questions: return ''
    rows=''.join(f'<details><summary>{e(q)}{icon("down")}</summary><p>{e(a)}</p></details>' for q,a in questions)
    return f'<section class="wrap faq" id="faq"><h2>{home[lang]["questions"]}</h2><div>{rows}</div></section>'

def draw(lang):
    h=home[lang]
    source=next(g for g in guides if g['slug']=='questions-for-couples')
    questions=[q for s in source[lang]['sections'] for q in s['items']]
    return f'''<div class="draw" hidden>
    <button class="outline" data-draw>{icon('cards')}{h['open']}</button>
    <dialog aria-labelledby="prompt-title" class="deck">
    <button class="circle close" aria-label="{ui[lang]['close']}" data-close>{icon('close')}</button>
    <h3 id="prompt-title">{h['promptTitle']}</h3>
    <p aria-live="polite"></p><button class="primary" data-draw>{h['again']}{icon('arrow')}</button>
    <a href="{article_url(source,lang)}#list">{h['all']}</a>
    <script type="application/json">{tag(questions)}</script></dialog></div>'''

def ideas(lang,current=None):
    h=home[lang]
    cards=[]
    for g in guides:
        if current==g: continue
        c=g[lang]
        cards.append(f'''<a class="story" href="{article_url(g,lang)}">
        <div class="cover"><img loading="lazy" width="724" height="724" src="{g['image']}" alt=""></div>
        <div class="caption"><h3>{e(c['title'])}</h3>{icon('arrow')}</div></a>''')
    heading=h['more'] if current else h['heading']
    return f'''<section class="wrap ideas" id="ideas">
    <div class="bar"><h2>{icon('star')}{heading}</h2>{draw(lang) if not current else ''}</div>
    <div class="stories">{''.join(cards)}</div></section>'''

def promo(game,lang,description,slot):
    url=game_url(game,lang)
    preview=''
    thumb=game.get('previewThumbs',{}).get(lang)
    if thumb:
        preview=f'''<a class="board" href="{url}#preview" data-screens="{slot}">
        <img src="{e(thumb)}" width="1100" height="508" alt="{e(home[lang]['galleryAlt'][0])}" loading="lazy">
        <span>{icon('gallery')}{e(home[lang]['seeScreens'])}</span></a>'''
    anchor=' id="game-card"' if slot=='guide' else ''
    return f'''<section class="promo"{anchor}>
    <div><a class="more" href="{url}"><img src="{game['icon']}" width="52" height="52" loading="lazy" alt="">
    {e(local_name(game,lang))}</a><p>{e(description)}</p></div>
    {preview}<div class="get">{stores(game,lang,slot)}</div></section>'''

def homepage(lang):
    game=featured
    other=''.join(promo(g,lang,g['locales'][lang]['intro'],'catalog') for g in games[1:])
    extras=f'<section class="wrap extra"><h2>{home[lang]["moreGames"]}</h2>{other}</section>' if other else ''
    return hero(game,lang,'home')+extras+gallery(game,lang,True)+ideas(lang)+faq(game,lang)

def gallery(game,lang,on_home=False):
    t=ui[lang]
    shots=screens(game,lang)
    if not shots: return ''
    alts=home.get(lang,{}).get('galleryAlt',[]) if game['id']=='lovemarble' else []
    images=''
    for i,url in enumerate(shots):
        thumb=game.get('previewThumbs',{}).get(lang) if i==0 else None
        source=f'<source media="(max-width: 760px)" srcset="{e(thumb)}">' if thumb else ''
        alt=alts[i] if i<len(alts) else t['gallery']+' '+str(i+1)
        images+=f'<a href="{url}" data-screens="slide-{i+1}"><picture>{source}<img src="{url}" alt="{e(alt)}" loading="lazy" width="2796" height="1290"></picture></a>'
    buttons=''.join(f'<button class="circle" data-slide="{d}" aria-label="{e(t[d])}">{icon(d)}</button>' for d in ('prev','next'))
    detail=f'<a class="detail" href="{game_url(game,lang)}">{e(home[lang]["detail"])}</a>' if on_home else ''
    return f'''<section class="wrap preview" id="preview"><div class="bar"><h2>{e(t["gallery"])}</h2><div class="controls" hidden>{buttons}</div></div>
    <div class="slides">{images}</div>{detail}<dialog class="lightbox" aria-label="{e(t['gallery'])}"><button class="circle close" data-close aria-label="{e(t["close"])}">{icon("close")}</button><img alt="">{buttons}</dialog></section>'''

def gamepage(game,lang):
    t=ui[lang]
    c=game['locales'][lang]
    how=''.join(f'<li>{e(step)}</li>' for step in c['steps'])
    body=hero(game,lang,'game')+f'<section class="wrap how" id="how"><h2>{icon("star")}{e(t["how"])}</h2><ol>{how}</ol></section>'
    body+=gallery(game,lang)
    if game.get('packs'):
        packs=game.get('localPacks',{}).get(lang,game['packs'])
        symbols=game.get('packIcons',['']*len(packs))
        details=''.join(f'<details><summary><span><span aria-hidden="true">{e(symbol)}</span> {e(name)}</span>{icon("down")}</summary><p>{e(desc)}</p></details>' for name,desc,symbol in zip(packs,c['packDescriptions'],symbols,strict=True))
        body+=f'<section class="wrap packs" id="packs"><h2>{e(t["packs"])}</h2><div>{details}</div></section>'
    body+=faq(game,lang)
    if lang in home: body+=ideas(lang)
    banner=''
    if game.get('banner'):
        banner=f'<img class="neon" src="{e(game["banner"].format(locale=lang))}" alt="" width="2796" height="1290" loading="lazy">'
    return body+f'<section class="wrap bottom">{banner}<h2>{e(local_name(game,lang))} · {e(t["download"])}</h2>{stores(game,lang,"footer")}</section>'

def article(g,lang):
    c=g[lang]
    sections=''
    for s in c['sections']:
        items=''.join(f'<li>{e(item)}</li>' for item in s['items'])
        sections+=f'<section><h2>{e(s["heading"])}</h2><p>{e(s["body"])}</p><ul>{items}</ul></section>'
    return f'''<article class="wrap">
    <div class="feature"><div><a class="crumb" href="{root(lang)}#ideas">{icon('prev')}{home[lang]['ideas']}</a>
    <h1>{e(c['title'])}</h1><p>{e(c['intro'])}</p>
    {draw(lang) if g['slug']=='questions-for-couples' else ''}</div>
    <img src="{g['image']}" alt="" width="724" height="724"></div>
    <div class="reading" id="list">{sections}{promo(by_id[g['game']],lang,c['fit'],'guide')}</div></article>
    {ideas(lang,g)}'''

def put(path,content):
    check(path.startswith('/') and '..' not in path, path)
    dest=path.lstrip('/')+('index.html' if path.endswith('/') else '')
    check(dest not in outputs, 'Duplicate path '+path)
    outputs[dest]=content.rstrip()+'\n'

def render(lang,kind,game,alts,title,description,body,image):
    path=alts[lang]
    canonical=ORIGIN+path
    pages.append(canonical)
    graph=[ORG,SITE]
    page={'@type':'WebPage','@id':canonical+'#webpage','url':canonical,'name':title,
          'isPartOf':{'@id':SITE['@id']},'inLanguage':lang,'description':description}
    if kind=='guide':
        story={'@type':'Article','@id':canonical+'#article','headline':title,'description':description,
               'inLanguage':lang,'image':ORIGIN+image,'author':{'@id':ORG['@id']},
               'publisher':{'@id':ORG['@id']},'mainEntityOfPage':{'@id':page['@id']},
               'mentions':{'@type':'VideoGame','name':game['name'],'url':ORIGIN+game_url(game,lang)}}
        graph.append(story)
        page['mainEntity']={'@id':story['@id']}
    else:
        entity=app(game,lang)
        graph.append(entity)
        page['mainEntity']={'@id':entity['@id']}
        if kind=='home' and len(games)>1:
            page['mentions']=[app(other,lang) for other in games[1:]]
    if kind!='home':
        # Mirror the routes in the header, including the English home fallback.
        trail={'@type':'BreadcrumbList','@id':canonical+'#breadcrumb','itemListElement':[
            {'@type':'ListItem','position':1,'name':ORG['name'],'item':ORIGIN+root(lang)},
            {'@type':'ListItem','position':2,'name':local_name(game,lang) if kind=='game' else title,
             'item':canonical}]}
        graph.append(trail)
        page['breadcrumb']={'@id':trail['@id']}
    graph.append(page)
    # Use the actual localized banner for sharing. The in-page hero is a composite.
    if kind=='game' and game.get('banner'):
        image=game['banner'].format(locale=lang)
        check((ROOT/image.lstrip('/')).is_file(),'Missing '+image)
    alternates='\n'.join(f'<link rel="alternate" hreflang="{l}" href="{ORIGIN+p}">' for l,p in {**alts,'x-default':alts['en']}.items())
    escaped=e(title)+' | Terrion Games' if kind!='home' else e(title)
    put(path,f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escaped}</title>
<meta name="description" content="{e(description)}">
<meta name="theme-color" content="#130b27">
<meta name="robots" content="max-image-preview:large">
<link rel="canonical" href="{canonical}">
{alternates}
<link rel="alternate" type="application/json" title="Terrion Games catalog" href="/games.json">
<link rel="icon" href="/assets/terrion.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{game['icon']}">
<meta property="og:type" content="{'article' if kind=='guide' else 'website'}">
<meta property="og:site_name" content="Terrion Games">
<meta property="og:title" content="{escaped}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{ORIGIN+image}">
<meta property="og:image:alt" content="{e(title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{escaped}">
<meta name="twitter:description" content="{e(description)}">
<meta name="twitter:image" content="{ORIGIN+image}">
<meta name="twitter:image:alt" content="{e(title)}">
<link rel="preload" href="/assets/fredoka.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css">
<script type="application/ld+json">{tag({'@context':'https://schema.org','@graph':graph})}</script>
<script defer src="/assets/site.js"></script>
</head>
<body class="{kind}" data-game="{game['id']}">
{header(lang,kind,game,alts)}
<main>{body}</main>
{footer(lang,game)}
</body>
</html>''')

def build():
    check(len(games)==len(by_id),'Duplicate game ID')
    catalog={'publisher':ORG['name'],'url':ORIGIN+'/','games':[],'guides':[]}
    lines=['# Terrion Games','', '> Official game information and original date ideas from Terrion Games.',
           '',f'- [Game catalog (JSON)]({ORIGIN}/games.json)','', '## Games','']
    for game in games:
        check(set(home)<=set(game['locales'])<=set(ui), 'Check locales')
        check(re.fullmatch('[a-z0-9-]+',game['slug']) and re.fullmatch('[a-z0-9-]+',game['id']), 'Invalid game path')
        alts={l:game_url(game,l) for l in game['locales']}
        entry={k:game[k] for k in ('id','name','genre','players','devices','offline','contexts','limitations','ios','android','downloadPrice','inAppPurchases')}
        entry['url']=ORIGIN+alts['en']
        entry['privacy']=ORIGIN+game['privacy']
        entry['localizedPages']={}
        for lang,c in game['locales'].items():
            for src in [game['art'],game['icon'],game['privacy'],*screens(game,lang)]:
                check((ROOT/src.lstrip('/')).is_file(),'Missing '+src)
            entry['localizedPages'][lang]={'name':local_name(game,lang),'url':ORIGIN+alts[lang],
                                          'summary':c['intro'],'howToPlay':c['steps'],'pricing':c['price']}
            render(lang,'game',game,alts,c['title'],c['intro'],gamepage(game,lang),game['art'])
        catalog['games'].append(entry)
        info=game['locales']['en']
        lines.extend([f"### [{game['name']}]({entry['url']})", '', info['intro'],info['price']+'.',
                      *game['limitations'], '',f"- [App Store]({game['ios']})",f"- [Google Play]({game['android']})",
                      *[f"- [{ui[l]['name']}]({ORIGIN+p})" for l,p in alts.items() if l!='en'],''])
    lines+=['## Guides','']
    for lang,h in home.items():
        render(lang,'home',featured,{l:root(l) for l in home},h['title'],h['description'],homepage(lang),featured['art'])
        for g in guides:
            c=g[lang]
            urls={l:article_url(g,l) for l in home}
            check((ROOT/g['image'].lstrip('/')).is_file(),g['image'])
            render(lang,'guide',by_id[g['game']],urls,c['title'],c['description'],article(g,lang),g['image'])
            catalog['guides'].append({'title':c['title'],'language':lang,'url':ORIGIN+urls[lang],'game':g['game']})
            lines.append(f"- [{c['title']}]({ORIGIN+urls[lang]})")
    put('/games.json',json.dumps(catalog,ensure_ascii=False,indent=2))
    put('/llms.txt','\n'.join(lines))
    put('/robots.txt',f'User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml')
    urls=sorted(set(pages+[ORIGIN+g['privacy'] for g in games]))
    put('/sitemap.xml','<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        +''.join('  <url><loc>'+e(u)+'</loc></url>\n' for u in urls)+'</urlset>')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true',help='Check committed output without writing anything')
    args=parser.parse_args()
    build()
    for filename,content in outputs.items():
        p=ROOT/filename
        if args.check:
            check(p.is_file() and p.read_text(encoding='utf8')==content,'Stale output: '+filename)
        else:
            p.parent.mkdir(exist_ok=True,parents=True)
            p.write_text(content,encoding='utf-8')
    print(f'{len(games)} game(s), {len(pages)} pages, {len(outputs)} generated files')
