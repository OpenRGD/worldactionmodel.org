// Semantic description of the existing public WAM programme. No authority or rights grant.
const projectUrl='https://italiarobotica.it/ricerca/wam';
export const projectId=projectUrl+'#project';
const sites=Object.freeze({
 research:{origin:'https://worldactionmodel.org',name:'World Action Model',language:'en'},
 knowledge:{origin:'https://worldactionmodels.org',name:'World Action Models',language:'en'},
 run:{origin:'https://wam.run',name:'wam.run',language:'en'},
 institutional:{origin:'https://italiarobotica.it',name:'Italia Robotica',language:'it-IT'}
});
export function wamProject(){
 return {'@id':projectId,'@type':'ResearchProject',name:'World Action Models',alternateName:'WAM',url:projectUrl,
  subjectOf:[sites.research.origin+'/#webpage',sites.knowledge.origin+'/#webpage',sites.run.origin+'/#webpage',projectUrl+'#webpage'].map(id=>({'@id':id}))};
}
export function entityGraph(role,documents){
 const site=sites[role];
 if(!site||!Array.isArray(documents)||!documents.length)throw Error('Invalid public entity inventory');
 const websiteId=site.origin+'/#website';
 const graph=[wamProject()];
 // Italia Robotica already describes its WebSite in the layout.
 if(role!=='institutional')graph.push({'@id':websiteId,'@type':'WebSite',url:site.origin+'/',name:site.name,inLanguage:site.language,about:{'@id':projectId}});
 const seen=new Set();
 for(const d of documents){
  const u=new URL(d.url);
  if(u.origin!==site.origin||u.href!==d.url||u.username||u.password||u.search||u.hash||
     (role==='institutional'?u.href!==projectUrl:!/^\/(?:[a-z0-9-]+\/)*$/.test(u.pathname))||
     seen.has(d.url)||typeof d.title!=='string'||!d.title.trim()||typeof d.description!=='string'||!d.description.trim())throw Error('Invalid public entity page');
  seen.add(d.url);
  const page={'@id':d.url+'#webpage','@type':'WebPage',url:d.url,name:d.title,description:d.description,inLanguage:site.language,isPartOf:{'@id':websiteId},about:{'@id':projectId}};
  if(role==='institutional')page.mainEntity={'@id':projectId};
  graph.push(page);
 }
 return {'@context':'https://schema.org','@graph':graph};
}
// JSON-LD is inert data, not executable JS. Escape HTML-breaking characters.
export function safeJsonLd(graph){return JSON.stringify(graph).replace(/</g,'\\u003c').replace(/\u2028/g,'\\u2028').replace(/\u2029/g,'\\u2029')}
