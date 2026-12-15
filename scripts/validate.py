"""Standalone acceptance: no network or other repository needed."""
import hashlib,json,re,sys
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import urlparse
root=Path(__file__).resolve().parents[1]
policy=json.loads((root/'site-policy.json').read_text());host=policy['host'];key=policy['role'];dist=root/'dist'
def require(condition,reason):
 if not condition:raise AssertionError(reason)
class Page(HTMLParser):
 def __init__(self):
  super().__init__();self.canonical=[];self.links=[];self.robots=[];self.desc=[];self.h1=0;self.title='';self.in_title=False;self.ids=set();self.css=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='link' and a.get('rel')=='canonical':self.canonical.append(a.get('href'))
  if tag=='link' and a.get('rel')=='stylesheet':self.css.append(a.get('href'))
  if tag=='a':self.links.append(a.get('href',''))
  if tag=='meta' and a.get('name')=='robots':self.robots.append(a.get('content'))
  if tag=='meta' and a.get('name')=='description':self.desc.append(a.get('content'))
  if tag=='h1':self.h1+=1
  if tag=='title':self.in_title=True
  if 'id' in a:self.ids.add(a['id'])
 def handle_endtag(self,tag):
  if tag=='title':self.in_title=False
 def handle_data(self,data):
  if self.in_title:self.title+=data

def route(f):return '/' + f.relative_to(dist).as_posix().removesuffix('index.html')
def local(path):
 require(not any(x=='..' for x in path.split('/')),f'Unsafe path: {path}')
 p=dist/path.lstrip('/');return (p/'index.html').is_file() if path.endswith('/') else p.is_file()
config=json.loads((root/'vercel.json').read_text())
require(config['outputDirectory']=='dist' and not config.get('redirects') and not config.get('rewrites'),'Independent static deploy')
require(any(h['key']=='X-Robots-Tag' and 'noindex' in h['value'] for rule in config['headers'] for h in rule['headers']),'Missing noindex header')
require(not (dist/'sitemap.xml').exists(),'No sitemap before release')
require(policy['indexing'] is False,'Indexing must remain deferred until public SEO acceptance')
require((dist/'favicon.svg').is_file() and (dist/'robots.txt').is_file(),'Missing local identity assets')
require(all(f.suffix in ('.html','.css','.svg','.txt') for f in dist.rglob('*') if f.is_file()),'Unexpected public file type')
require({f.relative_to(dist).as_posix() for f in dist.rglob('*') if f.is_file() and f.suffix!='.html'}=={'styles.css','favicon.svg','robots.txt'},'Unexpected public assets')
require(all('<script' not in f.read_text().lower() for f in dist.rglob('*.html')),'Executable scripts not admitted')
require(all('property="og:url"' in f.read_text() for f in dist.rglob('*.html')),'Missing canonical social metadata')
require(all(not any(marker in x.read_text() for marker in ('public frontend candidate','candidate public surface','this preview','shared editorial CMS','candidate information only')) for x in dist.rglob('*.html')),'Internal release wording in public output')
require((dist/'styles.css').is_file(),'Local styles missing')
require(not (root/'apps').exists() and not (root/'packages').exists(),'Old monorepo structure')
pkg=json.loads((root/'package.json').read_text());require(not pkg.get('dependencies') and not pkg.get('devDependencies') and not pkg.get('workspaces'),'No npm workspace or package dependency')
files=sorted(dist.rglob('*.html'));seen=set();titles=set();descriptions=set();bodies=set();cross=set()
for f in files:
 raw=f.read_text();p=Page();p.feed(raw);path=route(f);canonical='https://'+host+path
 require(p.canonical==[canonical],f'Wrong canonical {f}: {p.canonical}')
 require(p.robots==['noindex,follow'] and p.h1==1 and len(p.desc)==1 and bool(p.desc[0]) and bool(p.title),f'Page metadata {f}')
 require('content' in p.ids and 'lang="en"' in raw and p.css==['/styles.css'],f'Shell {f}')
 body=hashlib.sha256(raw.split('<main id="content">',1)[1].split('</main>',1)[0].encode()).hexdigest()
 require(path not in seen and p.title not in titles and p.desc[0] not in descriptions and body not in bodies,f'Duplicate page {f}')
 seen.add(path);titles.add(p.title);descriptions.add(p.desc[0]);bodies.add(body)
 for link in p.links:
  u=urlparse(link)
  if link.startswith('#'):require(link[1:] in p.ids,f'Broken fragment {link} in {f}')
  elif link.startswith('/') and not link.startswith('//'):require(local(u.path),f'Broken local link {link} in {f}')
  elif u.hostname==host:require(u.scheme=='https' and local(u.path or '/'),f'Broken same-site URL {link}')
  else:
   require(u.scheme=='https' and bool(u.hostname),f'Unsupported link {link}')
   if u.hostname in policy['peer_hosts']:cross.add(u.hostname)
require(seen==set(policy['owned_routes']),f'Route mismatch: {seen ^ set(policy["owned_routes"])}')
require(cross==set(policy['peer_hosts']),'Missing peer reference')
require('Not a released model' in (dist/'index.html').read_text(),'Research disclaimer missing')
require(not (root/'contracts').exists() and not (root/'registry.json').exists(),'Foreign ownership')
print(f'PASS {host}: {len(seen)} owned pages, unique canonical/title/description/body, valid internal links, 2 peer references, noindex, standalone build, role boundaries.')
