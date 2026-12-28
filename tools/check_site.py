"""Offline checks on published HTML, independent of build.py. Run with Python 3.10+."""
import json
import re
from collections import Counter, defaultdict
from html.parser import HTMLParser
from operator import itemgetter
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://terriongames.com'
OFFICIAL = {
    'lovemarble': {'ios': 'https://apps.apple.com/app/id6758433860',
                   'android': 'https://play.google.com/store/apps/details?id=com.terriongames.lovemarble'}
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    return (ROOT / path).read_text(encoding='utf-8')


def data(path):
    return json.loads(read(path))


def disk_path(url):
    path = unquote(urlsplit(url).path).lstrip('/')
    if not path or path.endswith('/'):
        path += 'index.html'
    target = (ROOT / path).resolve()
    require(target.is_relative_to(ROOT) and target.is_file(), 'Missing local target ' + url)
    return target


class Page(HTMLParser):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.tags = defaultdict(list)
        self.head = False
        self.text = []
        self.title = []
        self.ids = set()
        self.capture = ''
        self.feed(disk_path(url).read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags[tag].append(a)
        if tag == 'head':
            self.head = True
        if tag in ('meta', 'title', 'link'):
            require(self.head, f'{tag} outside head')
        if 'id' in a:
            require(a['id'] and a['id'] not in self.ids, f'Invalid or duplicate id {a["id"]}')
            self.ids.add(a['id'])
        if tag in ('title', 'script', 'style'):
            self.capture = tag

    def handle_endtag(self, tag):
        if tag == 'head':
            self.head = False
        if tag == self.capture:
            self.capture = ''

    def handle_data(self, text):
        if self.capture == 'script':
            self.tags['script'][-1]['raw'] = text
        elif self.capture == 'title':
            self.title.append(text)
        elif not self.capture and not self.head:
            self.text.append(text)

    def check_head(self, lang, alts):
        for tag in ('html', 'head', 'title', 'body', 'main', 'h1'):
            require(len(self.tags[tag]) == 1, 'Expected one ' + tag)
        require(self.tags['html'][0]['lang'] == lang, 'html lang')
        links = self.tags['link']
        require([x['href'] for x in links if x['rel'] == 'canonical'] == [self.url], 'canonical')
        actual = [(x['hreflang'], x['href']) for x in links if 'hreflang' in x and x['rel'] == 'alternate']
        require(sorted(actual) == sorted({**alts, 'x-default': alts['en']}.items()), 'hreflang set')
        require(any(x.get('type') == 'application/json' and x['rel'] == 'alternate'
                    and urljoin(self.url, x['href']) == BASE+'/games.json' for x in links), 'catalog link')
        meta = defaultdict(list)
        for item in self.tags['meta']:
            meta[item.get('property') or item.get('name')].append(item.get('content', ''))
        require(''.join(self.title).strip() and meta['og:title'] == [''.join(self.title)], 'HTML/OG title')
        require(meta['description'] and meta['description'][0].strip() and len(meta['description']) == 1
                and meta['description'] == meta['og:description'], 'HTML/OG description')
        require(meta['og:url'] == [self.url], 'OG URL')
        require(len(meta['og:image']) == 1 and meta['og:image'][0].startswith(BASE+'/'), 'OG image')
        disk_path(meta['og:image'][0])
        for field in ('title','description','image','image:alt'):
            require(meta['twitter:'+field]==meta['og:'+field] and meta['og:'+field][0].strip(),
                    'Missing or mismatched sharing metadata: '+field)
        require('noindex' not in str(meta['robots']).lower() and 'nosnippet' not in str(meta['robots']).lower(),
                'Restricted indexing')
        return meta['description'][0]

    def check_schema(self, lang, game, kind, desc):
        scripts = [json.loads(s['raw']) for s in self.tags['script'] if s.get('type') == 'application/ld+json']
        require(len(scripts) == 1 and scripts[0]['@context'] == 'https://schema.org', 'JSON-LD context')
        graph = scripts[0]['@graph']
        nodes = {node['@id']: node for node in graph}
        require(len(nodes) == len(graph), 'Duplicate JSON-LD @id')
        page = nodes[self.url+'#webpage']
        require(page['@type'] == 'WebPage' and page['url'] == self.url and page['inLanguage'] == lang
                and page['description'] == desc, 'WebPage metadata')
        site = nodes[page['isPartOf']['@id']]
        org = nodes[site['publisher']['@id']]
        if kind!='home':
            crumbs=nodes[page['breadcrumb']['@id']]
            items=crumbs['itemListElement']
            require(crumbs['@type']=='BreadcrumbList' and [row['position'] for row in items]==[1,2]
                    and all(row['@type']=='ListItem' and row['name'].strip() for row in items)
                    and items[0]['item']==BASE+('/ko/' if lang=='ko' else '/')
                    and items[1]['item']==self.url, 'Breadcrumb route')
        require(site['@type'] == 'WebSite' and org['@type'] == 'Organization'
                and org['name'] == 'Terrion Games', 'Publisher')
        entity = nodes[page['mainEntity']['@id']]
        require(entity['publisher']['@id'] == org['@id'], 'Main entity publisher')
        local = game['localizedPages'][lang]
        if kind == 'guide':
            require(entity['@type'] == 'Article' and entity['inLanguage'] == lang
                    and entity['description'] == desc and entity['mainEntityOfPage']['@id'] == page['@id']
                    and entity['mentions']['url'] == local['url'], 'Article JSON-LD')
            return
        require({'MobileApplication', 'VideoGame'} <= set(entity['@type'])
                and entity['@id'] == game['url']+'#app' and entity['url'] == local['url']
                and entity['description'] == local['summary'] and entity['name'] == game['name']
                and entity['numberOfPlayers']['value'] == game['players'], 'Game JSON-LD')
        require(set(entity['downloadUrl']) == {game['ios'], game['android']}
                and entity['offers']['price'] == str(game['downloadPrice'])
                and entity['offers']['description'] == local['pricing'], 'Store JSON-LD')
        for asset in [entity['image'], *entity.get('screenshot', [])]:
            disk_path(asset)
        if kind == 'game':
            shots = [urljoin(self.url, i['src']) for i in self.tags['img'] if i['alt'] and 'src' in i]
            require(set(entity.get('screenshot', [])) <= set(shots), 'Screenshot missing or empty alt')


def run():
    require(read('CNAME').strip() == urlsplit(BASE).hostname, 'CNAME')
    catalog = data('games.json')
    home = data('_content/home.json')
    games = {g['id']: g for g in catalog['games']}
    sources = [data(p) for p in (ROOT/'_content/games').glob('*.json')]
    require(OFFICIAL.keys() <= games.keys(), 'Missing registered game')
    require(len(sources) == len(games) == len(catalog['games'])
            and set(games) == {s['id'] for s in sources}, 'Catalog game IDs')
    expected = {}
    roots = {l: BASE+('/' if l == 'en' else f'/{l}/') for l in home}
    for lang, url in roots.items():
        expected[url] = (lang, roots, 'home', catalog['games'][0])
    for src in sources:
        if src['id'] == 'lovemarble':
            require(set('en ko ja zh-TW es-ES es-MX pt-BR fr de it ru tr vi th id hi'.split())
                    <= set(src['locales']), 'Love Marble locale coverage')
        game = games[src['id']]
        for key in ('name', 'genre', 'players', 'devices', 'offline', 'contexts', 'limitations',
                    'ios', 'android', 'downloadPrice', 'inAppPurchases'):
            require(game[key] == src[key], f'{game["id"]} catalog {key}')
        for store, target in OFFICIAL.get(game['id'], {}).items():
            require(game[store] == target, f'{game["id"]} official {store} URL')
        urls = {l: BASE+'/'+src['slug']+('' if l == 'en' else '_'+l)+'.html' for l in src['locales']}
        require(game['url'] == urls['en'] and game['privacy'] == BASE+src['privacy']
                and set(game['localizedPages']) == set(urls), 'Game routes')
        for lang, url in urls.items():
            loc = game['localizedPages'][lang]
            copy = src['locales'][lang]
            require(loc['url'] == url and loc['name'] == src.get('localNames', {}).get(lang, game['name'])
                    and loc['summary'] == copy['intro'] and loc['howToPlay'] == copy['steps']
                    and loc['pricing'] == copy['price'], 'Catalog entry '+url)
            expected[url] = (lang, urls, 'game', game)
    guides = []
    for src in data('_content/guides.json'):
        urls = {l: base+'date-ideas/'+src['slug']+'/' for l, base in roots.items()}
        for lang, url in urls.items():
            expected[url] = (lang, urls, 'guide', games[src['game']])
            guides.append(dict(language=lang, url=url, game=src['game'], title=src[lang]['title']))
    by_url = itemgetter('url')
    require(sorted(catalog['guides'], key=by_url) == sorted(guides, key=by_url), 'Catalog guides')
    locs = [node.text for node in ElementTree.fromstring(read('sitemap.xml')).findall(
        '{http://www.sitemaps.org/schemas/sitemap/0.9}url/{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
    targets = set(expected) | {g['privacy'] for g in games.values()}
    require(Counter(locs) == Counter(targets), f'Sitemap mismatch {set(locs)^targets} or duplicate URLs')
    robots = RobotFileParser()
    robots.parse(read('robots.txt').splitlines())
    require(robots.site_maps() == [BASE+'/sitemap.xml'], 'robots.txt sitemap')
    for url in locs:
        disk_path(url)
        for bot in ('OAI-SearchBot', 'Googlebot', 'bingbot', 'Claude-SearchBot', 'PerplexityBot'):
            require(robots.can_fetch(bot, url), f'{bot} blocked for {url}')
    llms = set(re.findall(r'\]\((https?://[^)]+)\)', read('llms.txt')))
    required = {BASE+'/games.json'} | {g['url'] for g in guides}
    for game in games.values():
        required.update((game['url'], game['ios'], game['android']))
        required.update(v['url'] for v in game['localizedPages'].values())
    require(required <= llms, f'Missing llms.txt links {required-llms}')
    for link in llms:
        if link.startswith(BASE+'/'):
            disk_path(link)
    pages = {url: Page(url) for url in expected}
    internal = defaultdict(set)
    for url, (lang, alts, kind, game) in expected.items():
        p = pages[url]
        try:
            desc = p.check_head(lang, alts)
            p.check_schema(lang, game, kind, desc)
            if kind=='game' and game['id']=='lovemarble':
                require(any(m.get('property')=='og:image' and m['content']==f'{BASE}/images/{lang}/banner.jpg'
                            for m in p.tags['meta']), 'Localized banner missing')
            require(p.tags['body'][0]['data-game'] == game['id'], 'Game identifier')
            require(any(s.get('src') == '/assets/site.js' for s in p.tags['script']), 'Missing site.js')
            for image in p.tags['img']:
                require('alt' in image, 'Missing alt')
            for source in p.tags['source']:
                for candidate in source.get('srcset','').split(','):
                    if candidate.strip():
                        disk_path(urljoin(url,candidate.strip().split()[0]))
            if game['id']=='lovemarble':
                media = [img.get('src','') for img in p.tags['img']]
                require(not any(s.endswith('/screen_01.jpg') for s in media), 'Retired die artwork')
                if kind=='guide':
                    require('game-card' in p.ids and f'/assets/board-{lang}.webp' in media,
                            'Missing guide preview')
                else:
                    require('preview' in p.ids and f'/images/{lang}/screen_02.jpg' in media,
                            'Missing board preview')
                    require(all(f'/assets/die-{side}.webp' in media for side in ['upper','lower']),
                            'Missing die layer')
            for tag, attr in [('a','href'), ('link','href'), ('img','src'), ('script','src')]:
                for item in p.tags[tag]:
                    if attr not in item and tag in ('script','img'):
                        continue
                    ref = item.get(attr)
                    require(ref and ref != '#', f'Empty {tag} {attr}')
                    dest = urlsplit(urljoin(url, ref))
                    if dest.scheme == 'mailto':
                        continue
                    require(dest.scheme == 'https', f'Unexpected URL {ref}')
                    if dest.netloc != urlsplit(BASE).netloc:
                        continue
                    target = BASE + dest.path
                    disk_path(target)
                    if tag == 'a' and target in pages:
                        internal[url].add(target)
                        if 'hreflang' in item:
                            require(expected[target][0] == item['hreflang'], 'Language picker '+ref)
                    if dest.fragment:
                        other = pages.get(target) or Page(target)
                        require(unquote(dest.fragment) in other.ids, 'Missing fragment '+ref)
            visible = ' '.join(p.text)
            group = catalog['games'] if kind == 'home' else [game]
            links = [a for a in p.tags['a'] if 'data-store' in a]
            require({(a['data-store'],a['href']) for a in links} ==
                    {(k, g[k]) for g in group for k in ('ios','android')}, 'Direct store links')
            for a in links:
                game_id = a.get('data-game', game['id'])
                require(games[game_id][a['data-store']] == a['href'] and a.get('data-slot'), 'Store tracking')
            require(game['privacy'] in {urljoin(url, a['href']) for a in p.tags['a']}, 'Privacy link')
            if kind == 'game':
                loc = game['localizedPages'][lang]
                require(all(t in visible for t in [loc['summary'], loc['pricing'], *loc['howToPlay']]),
                        'Missing visible catalog content')
        except (ValueError, KeyError, TypeError, IndexError) as err:
            raise ValueError(f'{url} — {err}') from err
    seen, pending = set(), [BASE+'/']
    while pending:
        url = pending.pop()
        if url not in seen:
            seen.add(url)
            pending.extend(internal[url])
    require(seen == set(pages), f'Orphan pages {set(pages)-seen}')
    print(f'OK: {len(games)} games, {len(pages)} linked pages, {len(locs)} sitemap entries, {len(guides)} guides')


if __name__ == '__main__':
    run()
