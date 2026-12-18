// Public navigation, derived from admitted canonical HTML metadata.
// Crawling for retrieval and model training are separate policy decisions.
export const searchAgents=Object.freeze(['Googlebot','bingbot','OAI-SearchBot','ChatGPT-User','Claude-SearchBot','Claude-User','PerplexityBot','Perplexity-User']);
export function crawlerPolicy(origin,indexing){
 const fallback='User-agent: *\nAllow: /\n';
 if(!indexing)return fallback;
 // Keep the existing wildcard policy; no new model-training preference here.
 return fallback+'\n# Search and retrieval\n'+searchAgents.map(x=>'User-agent: '+x).join('\n')+'\nAllow: /\n\nSitemap: '+origin+'/sitemap.xml\n';
}
function clean(s){return String(s).replace(/\s+/g,' ').trim()}
function md(s){return clean(s).replace(/[\\[\]<>]/g,x=>'\\'+x)}
export function publicDiscovery({origin,role,name,summary,routes,metadata,indexing}){
 if(!indexing)return null;
 if(!routes.length||new Set(routes).size!==routes.length)throw Error('Invalid discovery routes');
 const documents=routes.map(path=>{
  if(!/^\/(?:[a-z0-9-]+\/)*$/.test(path))throw Error('Invalid discovery route');
  const row=metadata.get(path);
  if(!row||!clean(row.title)||!clean(row.description))throw Error('Missing admitted discovery metadata');
  return {url:origin+path,title:row.title,description:row.description,type:'informational'};
 });
 const manifest={schema_version:1,origin,role,language:'en',documents};
 const llms=['# '+md(name),'','> '+md(summary),'','Canonical HTML pages are authoritative. Cite the exact page and preserve its stated evidence and review status.','','## Public pages',...documents.map(d=>'- ['+md(d.title)+']('+d.url+'): '+md(d.description)),''].join('\n');
 return {llms,json:JSON.stringify(manifest,null,2)+'\n'};
}
