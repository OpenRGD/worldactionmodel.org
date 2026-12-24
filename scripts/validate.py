"""Standalone acceptance: no network or other repository needed."""
import hashlib,json,re,sys,os
import xml.etree.ElementTree as ET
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
  if 'id' in a:
   require(a['id'] not in self.ids,f'Duplicate ID: {a["id"]}')
   self.ids.add(a['id'])
 def handle_endtag(self,tag):
  if tag=='title':self.in_title=False
 def handle_data(self,data):
  if self.in_title:self.title+=data

def route(f):return '/' + f.relative_to(dist).as_posix().removesuffix('index.html')
def local(path):
 require(not any(x=='..' for x in path.split('/')),f'Unsafe path: {path}')
 p=dist/path.lstrip('/');return (p/'index.html').is_file() if path.endswith('/') else p.is_file()
config=json.loads((root/'vercel.json').read_text())
indexing=policy['indexing'] is True and os.environ.get('VERCEL_ENV')=='production' and os.environ.get('VERCEL_GIT_COMMIT_REF')=='main'
indexable=set(policy['indexable_routes'])
require(bool(indexable) and len(indexable)==len(policy['indexable_routes']) and indexable<=set(policy['owned_routes']),'Invalid indexable allowlist')
require(config['outputDirectory']=='dist' and not config.get('redirects') and not config.get('rewrites'),'Independent static deploy')
require(any(h['key']=='X-Robots-Tag' and 'noindex' in h['value'] and rule.get('missing')==[{'type':'host','value':'^'+host.replace('.','\\.')+'$'}] for rule in config['headers'] for h in rule['headers']),'Missing noncanonical-host noindex')
required_headers={'Content-Security-Policy','X-Content-Type-Options','X-Frame-Options','Referrer-Policy','Permissions-Policy'}
require(required_headers<={h['key'] for rule in config['headers'] if not rule.get('missing') for h in rule['headers']},'Missing security headers')
require((dist/'sitemap.xml').is_file()==indexing,'Sitemap build environment mismatch')
robots=(dist/'robots.txt').read_text()
require(('Sitemap: https://'+host+'/sitemap.xml' in robots)==indexing,'Robots sitemap mismatch')
search_agents=('Googlebot','bingbot','OAI-SearchBot','ChatGPT-User','Claude-SearchBot','Claude-User','PerplexityBot','Perplexity-User')
expected_robots='User-agent: *\nAllow: /\n'+(('\n# Search and retrieval\n'+'\n'.join('User-agent: '+a for a in search_agents)+'\nAllow: /\n\nSitemap: https://'+host+'/sitemap.xml\n') if indexing else '')
require(robots==expected_robots,'Unexpected crawler policy or training preference')
require((dist/'llms.txt').is_file()==indexing and (dist/'discovery.json').is_file()==indexing,'Discovery release environment mismatch')
if indexing:
 discovery=json.loads((dist/'discovery.json').read_text())
 require(set(discovery)=={'schema_version','origin','role','language','documents'} and discovery['schema_version']==1 and discovery['origin']=='https://'+host and discovery['role']==key and discovery['language']=='en','Discovery manifest identity mismatch')
 require([d['url'] for d in discovery['documents']]==['https://'+host+p for p in policy['indexable_routes']],'Discovery route inventory mismatch')
 require(all(set(d)=={'url','title','description','type'} and d['type']=='informational' for d in discovery['documents']),'Unexpected discovery metadata')
 docs_by_url={d['url']:d for d in discovery['documents']}
 llms=(dist/'llms.txt').read_text()
 require(llms.startswith('# ') and '\n## Public pages\n' in llms,'Invalid llms format')
 require(re.findall(r'\]\((https://[^)]+)\)',llms)==['https://'+host+p for p in policy['indexable_routes']],'llms route inventory mismatch')
if indexing:
 ns={'s':'http://www.sitemaps.org/schemas/sitemap/0.9'}
 locs=[e.text for e in ET.parse(dist/'sitemap.xml').findall('s:url/s:loc',ns)]
 require(len(locs)==len(indexable) and set(locs)=={'https://'+host+p for p in indexable},'Sitemap must match exact indexable routes')
require(all((dist/name).is_file()==indexing for name in ('rss.xml','atom.xml','distribution.json')),'Distribution release environment mismatch')
feed_docs={}
if indexing:
 inventory=json.loads((dist/'distribution.json').read_text())
 receipt=json.loads((root/'feed-observations.json').read_text())
 require(set(inventory)=={'schema_version','origin','checkpoint_at','documents'} and inventory['schema_version']==1 and inventory['origin']=='https://'+host and inventory['checkpoint_at']==receipt['checkpoint_at'],'Distribution identity')
 require([d['url'] for d in inventory['documents']]==['https://'+host+p for p in policy['indexable_routes']],'Distribution inventory differs from sitemap')
 observed={r['url']:r for r in receipt['entries']}
 for d in inventory['documents']:
  require(set(d)=={'url','content_sha256','catalogued_at'} and re.fullmatch(r'[a-f0-9]{64}',d['content_sha256']),'Invalid distribution record')
  old=observed.get(d['url'])
  require(d['catalogued_at']==(old['catalogued_at'] if old and old['content_sha256']==d['content_sha256'] else None),'Stale catalogue receipt')
  feed_docs[d['url']]=d
 atom_ns={'a':'http://www.w3.org/2005/Atom'}
 rss=ET.parse(dist/'rss.xml').getroot()
 atom=ET.parse(dist/'atom.xml').getroot()
 require(rss.tag=='rss' and rss.attrib=={'version':'2.0'} and atom.tag=='{http://www.w3.org/2005/Atom}feed','RSS or Atom format')
 require(atom.findtext('a:id',namespaces=atom_ns)=='https://'+host+'/atom.xml' and atom.findtext('a:updated',namespaces=atom_ns)==receipt['checkpoint_at'],'Atom identity/date')
 items=rss.findall('channel/item')
 entries=atom.findall('a:entry',atom_ns)
 expected_feed={u:d for u,d in feed_docs.items() if d['catalogued_at'] is not None}
 require(len(items)==len(entries)==len(expected_feed),'Feed entry count')
 require({e.findtext('link') for e in items}=={e.findtext('a:id',namespaces=atom_ns) for e in entries}==set(expected_feed),'Feed URL inventory')
 for e in items:
  u=e.findtext('link');d=docs_by_url[u]
  require(e.findtext('guid')==u and e.findtext('title')==d['title'] and e.findtext('description')==d['description'] and e.find('pubDate') is None,'RSS metadata or false publication date')
 for e in entries:
  u=e.findtext('a:id',namespaces=atom_ns);d=docs_by_url[u]
  require(e.findtext('a:title',namespaces=atom_ns)==d['title'] and e.findtext('a:summary',namespaces=atom_ns)==d['description'] and e.findtext('a:updated',namespaces=atom_ns)==expected_feed[u]['catalogued_at'] and e.find('a:published',atom_ns) is None,'Atom metadata or false publication date')
require(policy['indexing'] is True,'Missing explicit index policy')
require((dist/'favicon.svg').is_file() and (dist/'robots.txt').is_file(),'Missing local identity assets')
require(all(f.suffix in ('.html','.css','.svg','.txt','.xml','.json','.jsonld') for f in dist.rglob('*') if f.is_file()),'Unexpected public file type')
expected_assets={'styles.css','favicon.svg','robots.txt'}|({'sitemap.xml','llms.txt','discovery.json','entities.jsonld','rss.xml','atom.xml','distribution.json'} if indexing else set())
proof_key=os.environ.get('WAM_INDEXNOW_KEY','') if indexing else ''
if proof_key:
 require(re.fullmatch(r'[A-Za-z0-9-]{8,128}',proof_key) is not None,'Invalid IndexNow proof configuration')
 proof_file=proof_key+'.txt'
 expected_assets.add(proof_file)
 require((dist/proof_file).is_file() and (dist/proof_file).read_bytes()==proof_key.encode('ascii'),'Missing or incorrect IndexNow proof')
require({f.relative_to(dist).as_posix() for f in dist.rglob('*') if f.is_file() and f.suffix!='.html'}==expected_assets,'Unexpected public assets')
# Reconstruct the expected graph independently from the admitted inventory.
project_url='https://italiarobotica.it/ricerca/wam'
guide_url='https://worldactionmodels.org/what-is-a-world-action-model/'
website_id='https://'+host+'/#website'
site_names={'research':'World Action Model','knowledge':'World Action Models','run':'wam.run'}
project={'@id':project_url+'#project'}
concept={'@id':guide_url+'#term'}
landings=('https://worldactionmodel.org/','https://worldactionmodels.org/','https://wam.run/',project_url)
project_node={**project,'@type':'ResearchProject','name':'World Action Models','alternateName':'WAM',
 'url':project_url,'keywords':concept,'subjectOf':[{'@id':u+'#webpage'} for u in landings]}
concept_node={**concept,'@type':'DefinedTerm','name':'World Action Model','alternateName':'WAM',
 'url':guide_url,'mainEntityOfPage':{'@id':guide_url+'#webpage'}}
website_node={'@id':website_id,'@type':'WebSite','url':'https://'+host+'/','name':site_names[key],
 'inLanguage':'en','about':project if key=='research' else concept}
def expected_topics(path):
 if path=='/':return [project,concept]
 if key=='knowledge':return [concept]
 if key=='research':return [project] if path=='/governance/' else [project,concept]
 if path=='/reproducibility/':return [project,concept]
 return [concept] if path in ('/protocol/','/inference/','/benchmarking/') else [project]

def entity_graph(documents):
 nodes=[project_node,concept_node,website_node]
 for d in documents:
  url=d['url']
  page={'@id':url+'#webpage','@type':'WebPage','url':url,'name':d['title'],'description':d['description'],
        'inLanguage':'en','isPartOf':{'@id':website_id},'about':expected_topics(urlparse(url).path)}
  nodes.append(page)
 return {'@context':'https://schema.org','@graph':nodes}

entity_headers={h['key'].lower():h['value'] for rule in config['headers']
                if rule['source']=='/entities.jsonld' for h in rule['headers']}
require(entity_headers.get('x-robots-tag')=='noindex, follow' and
        entity_headers.get('content-type','').split(';')[0]=='application/ld+json','Entity headers')
require(any("script-src 'none'" in h['value'].split('; ') for rule in config['headers']
            if rule['source']=='/(.*)' and not rule.get('missing')
            for h in rule['headers'] if h['key']=='Content-Security-Policy'),'Inert scripts only')
require((dist/'entities.jsonld').is_file()==indexing,'Entity graph release environment mismatch')
if indexing:
 entities=json.loads((dist/'entities.jsonld').read_text())
 require(entities==entity_graph(discovery['documents']),'Aggregate entity graph differs from admitted metadata')
entity_block=re.compile(r'<script type="application/ld\+json">([^<]*)</script>')
require(all('property="og:url"' in f.read_text() for f in dist.rglob('*.html')),'Missing canonical social metadata')
require(all(not any(marker in x.read_text() for marker in ('public frontend candidate','candidate public surface','this preview','shared editorial CMS','candidate information only')) for x in dist.rglob('*.html')),'Internal release wording in public output')
require((dist/'styles.css').is_file(),'Local styles missing')
require(not (root/'apps').exists() and not (root/'packages').exists(),'Old monorepo structure')
pkg=json.loads((root/'package.json').read_text());require(not pkg.get('dependencies') and not pkg.get('devDependencies') and not pkg.get('workspaces'),'No npm workspace or package dependency')
files=sorted(dist.rglob('*.html'));seen=set();titles=set();descriptions=set();bodies=set();cross=set()
for f in files:
 raw=f.read_text();p=Page();p.feed(raw);path=route(f);canonical='https://'+host+path
 require(p.canonical==[canonical],f'Wrong canonical {f}: {p.canonical}')
 require(('<link rel="alternate" type="application/rss+xml" href="/rss.xml">' in raw)==(indexing and path in indexable) and ('<link rel="alternate" type="application/atom+xml" href="/atom.xml">' in raw)==(indexing and path in indexable),'Feed autodiscovery mismatch')
 if indexing and path in indexable:
  main_body=re.search(r'<main id="content"(?: tabindex="-1")?>([\s\S]*?)</main>',raw).group(1)
  digest=hashlib.sha256(json.dumps([p.title,p.desc[0],main_body],ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest()
  require(feed_docs[canonical]['content_sha256']==digest,'Distribution content digest mismatch')
 blocks=entity_block.findall(raw)
 admitted=indexing and path in indexable
 require(len(blocks)==int(admitted),'Unexpected or missing JSON-LD')
 require(('<link rel="describedby" type="application/ld+json" href="/entities.jsonld">' in raw)==admitted,'Entity graph link mismatch')
 if admitted:
  require(entity_block.search(raw.split('</head>',1)[0]) is not None,'JSON-LD not in head')
  inline=json.loads(blocks[0])
  require(inline==entity_graph([{'url':canonical,'title':p.title,'description':p.desc[0]}]),'Page graph differs from visible metadata')
 require(not re.search(r'<(?:script|iframe|object|embed|form)\b|<[^>]+\s(?:on[a-z]+|style)\s*=',entity_block.sub('',raw),re.I),'Executable or inline content not admitted')
 require(('<link rel="describedby" href="/llms.txt">' in raw)==(indexing and path in indexable),'llms discovery link mismatch')
 if indexing and path in indexable:
  require(docs_by_url[canonical]['title']==p.title and docs_by_url[canonical]['description']==p.desc[0],'Discovery metadata differs from HTML')
 require(p.robots==['index,follow' if indexing and path in indexable else 'noindex,follow'] and p.h1==1 and len(p.desc)==1 and bool(p.desc[0]) and bool(p.title),f'Page metadata {f}')
 require('content' in p.ids and 'lang="en"' in raw and p.css==['/styles.css'],f'Shell {f}')
 body=hashlib.sha256(raw.split('<main id="content">',1)[1].split('</main>',1)[0].encode()).hexdigest()
 require(path not in seen and p.title not in titles and p.desc[0] not in descriptions and body not in bodies,f'Duplicate page {f}')
 seen.add(path);titles.add(p.title);descriptions.add(p.desc[0]);bodies.add(body)
 for link in p.links:
  u=urlparse(link)
  if link.startswith('#'):require(link[1:] in p.ids,f'Broken fragment {link} in {f}')
  elif link.startswith('/') and not link.startswith('//'):
   require(local(u.path),f'Broken local link {link} in {f}')
   if u.fragment:
    target=dist/u.path.lstrip('/')
    if u.path.endswith('/'):target=target/'index.html'
    target_page=Page();target_page.feed(target.read_text())
    require(u.fragment in target_page.ids,f'Broken cross-page fragment {link} in {f}')
  elif u.hostname==host:require(u.scheme=='https' and local(u.path or '/'),f'Broken same-site URL {link}')
  else:
   require(u.scheme=='https' and bool(u.hostname),f'Unsupported link {link}')
   if u.hostname in policy['peer_hosts']:cross.add(u.hostname)
require(seen==set(policy['owned_routes']),f'Route mismatch: {seen ^ set(policy["owned_routes"])}')
require(cross==set(policy['peer_hosts']),'Missing peer reference')
require('Not a released model' in (dist/'index.html').read_text(),'Research disclaimer missing')
require(not (root/'contracts').exists() and not (root/'registry.json').exists(),'Foreign ownership')
print(f'PASS {host}: {len(seen)} owned pages, {len(indexable) if indexing else 0} indexable, exact sitemap, security policy, valid links, role boundaries.')

# PUBLIC-02A: the informational frontend does not contain manuscript editions or private workspace output.
expected_sections={
 '/architecture/':{'information','future-representations','formalization','comparators','uncertainty','prior-work','execution-boundary'},
 '/program/':{'question','hypotheses','comparators','methodology','evidence','status'},
 '/publications/':{'published-editions','versions','review','corrections','contributions'},
 '/governance/':{'claims','evidence','independence','corrections','contributions','ownership'},
}
for path,ids in expected_sections.items():
 f=dist/path.strip('/')/'index.html';parsed=Page();raw=f.read_text();parsed.feed(raw)
 require(ids<=parsed.ids,f'Missing scientific navigation: {path}')
 require('Programme overview v0.1. Not a scientific article edition.' in raw,f'Missing edition boundary: {path}')
home=(dist/'index.html').read_text()
require('Prediction is not the same as decision quality.' in home and 'the confirmatory study has not started' in home,'Homepage scientific scope')
architecture=(dist/'architecture'/'index.html').read_text()
require('pθ(z | h, g, a)' in architecture and 'Conceptual notation' in architecture and 'estimated risk is not a guarantee of safety' in architecture.lower(),'Conceptual mathematical scope')
for primary in ('https://proceedings.mlr.press/v97/hafner19a.html','https://proceedings.mlr.press/v97/malik19a.html','https://arxiv.org/abs/2004.07219v4'):
 require(primary in architecture,f'Missing exact primary reference {primary}')
program=(dist/'program'/'index.html').read_text()
require(all(x in program for x in ('Predictive advantage','Direct selection sufficiency','the study has not started','no confirmatory findings are available','inconclusive')),'RQ-001 hypothesis/state boundary')
publications=(dist/'publications'/'index.html').read_text()
require('No published research articles yet.' in publications and 'No public manuscript submission or review intake is open' in publications,'Publication and intake state')
require('/publications/' not in indexable,'Empty publication index must remain noindex')
for f in files:
 raw=f.read_text()
 require(not any(x in raw for x in ('/workspace/','docs/research/RQ-001','/actions/runs/','WAM-SYNC-','WAM-ED-','/pull/8','RunEvidence','<meta name="citation_','"ScholarlyArticle"','"Dataset"','"Person"')),'Unadmitted technical or scholarly metadata in public output')
print('PASS PUBLIC-02A: five retained routes, scientific section navigation, conceptual notation, primary references, competing hypotheses, publication/review boundaries, no private workspace or article metadata.')

# Scoped ecosystem context: one existing admitted page, existing footer, no route promotion.
ecosystem_target = '/governance/'
ecosystem_destinations = ["https://openrgd.org/ecosystem","https://italiarobotica.it/ecosistema-openrgd","https://bodyschema.org/","https://github.com/OpenRGD/vlapolicies.org"]
for f in files:
 raw = f.read_text(); parsed = Page(); parsed.feed(raw); path = route(f)
 require(('openrgd-ecosystem' in parsed.ids)==(path==ecosystem_target),'Unexpected ecosystem section scope')
 require((ecosystem_target+'#openrgd-ecosystem' in parsed.links)==(path in indexable),'Ecosystem footer scope')
 if path==ecosystem_target:
  require(set(ecosystem_destinations)<=set(parsed.links),'Missing contextual ecosystem references')
print('PASS ecosystem context: retained route inventory, contextual resources and footer link')
