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
require('not a released model' in (dist/'index.html').read_text(),'Research disclaimer missing')
require(not (root/'contracts').exists() and not (root/'registry.json').exists(),'Foreign ownership')
print(f'PASS {host}: {len(seen)} owned pages, unique canonical/title/description/body, valid internal links, 2 peer references, noindex, standalone build, role boundaries.')

# Candidate research documents are rendered from local immutable-version paths.
records={'h-001':'H-001-v0.1.0.md','h-002':'H-002-v0.1.0.md','p-001':'P-001-v0.1.0.md','sources':'SOURCES-v0.1.0.md','w-001':'W-001-v0.1.0.md','o-001':'O-001-v0.1.0.md','c-001':'C-001-v0.1.0.md','ra-001':'RA-001-v0.1.0.md','dc-001':'DC-001-v0.1.0.md','ei-001':'EI-001-v0.1.0.md','vp-001':'VP-001-v0.1.0.md','rs-001':'RS-001-v0.1.0.md','h-001/v0.1.1':'H-001-v0.1.1.md','p-001/v0.2.0':'P-001-v0.2.0.md','freeze-readiness':'FR-001-v0.1.0.md','prd-001':'PRD-001-v0.1.0.md','peu-001':'PEU-001-v0.1.0.md'}
for slug,filename in records.items():
 source=root/'docs'/'research'/'RQ-001'/filename
 served=dist/'research'/'records'/filename
 require(source.read_bytes()==served.read_bytes(),f'Document source mismatch {filename}')
 html=(dist/'research'/slug/'index.html').read_text(encoding='utf-8')
 require('No execution authority, validated model or experimental result.' in html,f'Missing disclaimer {slug}')
 version=filename.removesuffix('.md').rsplit('-',1)[1]
 require('/research/records/'+filename in html and (' / '+version+'</p>') in html,f'Missing exact revision link {slug}')
 require('<script' not in html.lower() and '<form' not in html.lower(),f'Unexpected active content {slug}')
require('NOT registered, started, implemented or executed' in (dist/'research'/'p-001'/'index.html').read_text(encoding='utf-8'),'Protocol status missing')
require('no study registered or started' in (dist/'research'/'index.html').read_text(encoding='utf-8'),'Index evidence status missing')
require(all(rule['source']=='/(.*)' for rule in config['headers']),'Noindex header must cover all routes and record files')
print('PASS research: 17 exact versioned source records, competing hypothesis, preregistration disclaimer, passive pages, global noindex header.')

require(not (dist/'lab').exists() and not list(dist.rglob('*.py')),'Conformance implementation must not ship to static site')
print('PASS research: world/oracle specifications, no executable lab output.')

require('No trained or validated research WAM' in (dist/'research'/'index.html').read_text(encoding='utf-8'),'Fixture maturity disclaimer')
require(not list(dist.rglob('*.json')),'No artifact or resource receipts in static output')
print('PASS research: comparator/accounting documents, no executable code, artifact or receipt served.')

require('no sealed study dataset' in (dist/'research'/'index.html').read_text(encoding='utf-8'),'Custody maturity disclaimer')
require(not list(dist.rglob('*.jsonl')) and not list(dist.rglob('*.csv')),'No dataset distributed')
print('PASS research: custody/isolation documents only; no datasets or execution artifacts served.')

require('not confirmatory evidence' in (dist/'research'/'index.html').read_text(encoding='utf-8'),'Pilot maturity disclaimer')
print('PASS research: development pilot and deadline documents only; no artifacts or results served.')

# Local source preservation regression only; not a shared contract/pin or freeze engine.
historical_blobs={"C-001-v0.1.0.md":"b87ec66cc9db1e162df7937e20da15b884ba2e6f","DC-001-v0.1.0.md":"3cccf9e100606a80170440fd30da8159fab65cdd","EI-001-v0.1.0.md":"2cee2383a3b18cfa4cc6d5cef5692bcf6482f536","H-001-v0.1.0.md":"0324b144e992cbc647dfe57bbc0d6756c2d4df2a","H-002-v0.1.0.md":"0a934620be8e28b9b5b6b93a28a4a52386533fca","O-001-v0.1.0.md":"2f41e4f1fff8eed1118c1dfe504e0b361bd8c350","P-001-v0.1.0.md":"d535a81e19db4d4a77d0d16955ef7d36ac43af91","RA-001-v0.1.0.md":"bd1a5fba9b65ae056ac2362116c495c230cc3016","RS-001-v0.1.0.md":"2c2c762c70c0d3ae796594c136f23327d995eccd","SOURCES-v0.1.0.md":"9c96dc77431667a765e57e7a664aba24869920d2","VP-001-v0.1.0.md":"2cdf3ba635b07be64e50d3f0908087a903de0e6f","W-001-v0.1.0.md":"8f9e20e00448368f6acb31234a5c468417ef0147"}
for filename,expected in historical_blobs.items():
 raw=(root/'docs'/'research'/'RQ-001'/filename).read_bytes()
 actual=hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()
 require(actual==expected,f'Historical source changed since SYNC-01B: {filename}')
p2=(dist/'research'/'p-001'/'v0.2.0'/'index.html').read_text(encoding='utf-8')
h11=(dist/'research'/'h-001'/'v0.1.1'/'index.html').read_text(encoding='utf-8')
fr=(dist/'research'/'freeze-readiness'/'index.html').read_text(encoding='utf-8')
require('NOT FROZEN, REGISTERED OR STARTED' in p2 and 'H-001 v0.1.1' in p2 and 'H-002 v0.1.0' in p2,'Candidate targets/status')
require('not adopted' in h11.lower() and 'P-001 v0.2.0' in h11,'Clarification status/back-reference')
for marker in ('FREEZE_BLOCKED','REGISTRATION_NOT_AUTHORIZED','STUDY_NOT_STARTED','CONFIRMATORY_DATA_NOT_GENERATED'):
 require(marker in fr,f'Missing readiness blocker {marker}')
require('/research/p-001/v0.2.0/' in (dist/'research'/'p-001'/'index.html').read_text(encoding='utf-8'),'Historical successor link')
require('/research/h-001/v0.1.1/' in (dist/'research'/'h-001'/'index.html').read_text(encoding='utf-8'),'Historical hypothesis successor link')
require('/research/p-001/' in p2 and '/research/h-001/' in h11,'Historical provenance links')
print('PASS protocol design: 12 historical scientific blobs preserved; 3 new documentary candidates; exact target/status links; freeze, registration and study blocked.')

prd=(dist/'research'/'prd-001'/'index.html').read_text(encoding='utf-8')
require('FREEZE BLOCKED' in prd and 'Development-only remediation' in prd,'Remediation maturity status')
for f,expected in {'FR-001-v0.1.0.md':'c0a1f39169a5d89f190d5d8ae49dacd0d8f58f69','H-001-v0.1.1.md':'b4c62ec287ff1ca44c97bd7ab2502c6e34573835','P-001-v0.2.0.md':'b587b0e24eff3731b150f5c1d2328a72bccc34ad'}.items():
 raw=(root/'docs'/'research'/'RQ-001'/f).read_bytes()
 require(hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()==expected,'Historical readiness document changed: '+f)
print('PASS remediation: prior 15 scientific blobs preserved; static candidate only; freeze remains blocked.')

peu=(dist/'research'/'peu-001'/'index.html').read_text(encoding='utf-8')
require('FREEZE BLOCKED' in peu and 'development-only' in peu.lower(),'Efficiency maturity status')
f=root/'docs'/'research'/'RQ-001'/'PRD-001-v0.1.0.md';raw=f.read_bytes()
require(hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()=='a77b0deb24b9bf51d8f8752cdb4d3baf6c2c701c','Historical PRD changed')
print('PASS efficiency: 16 historical scientific blobs preserved; static development candidate only; freeze blocked.')
