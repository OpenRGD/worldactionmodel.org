import {createHash} from 'node:crypto';
export const sha256=value=>createHash('sha256').update(value,'utf8').digest('hex');
export const contentRevision=(title,description,body)=>sha256(JSON.stringify([title,description,body]));
const hex=value=>typeof value==='string'&&/^[a-f0-9]{64}$/.test(value);
const instant=value=>typeof value==='string'&&/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$/.test(value)&&Number.isFinite(Date.parse(value))&&new Date(value).toISOString()===value.replace('Z','.000Z');
function canonical(origin,url){
 if(typeof url!=='string')throw Error('Missing canonical URL');
 const u=new URL(url);
 if(u.origin!==origin||u.protocol!=='https:'||u.href!==url||u.username||u.password||u.search||u.hash||!/^\/(?:[a-z0-9-]+\/)*[a-z0-9-]*$/.test(u.pathname)||/(?:^|\/)(?:admin|api|auth|preview|drafts?)(?:\/|$)/.test(u.pathname))throw Error('Invalid public distribution URL');
 return url;
}
function xml(value){
 const s=String(value);
 if(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/.test(s))throw Error('Invalid XML character');
 return s.replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&apos;'})[c]);
}
export function renderDistribution({origin,home,name,language,documents,receipt,indexing}){
 if(!indexing)return null;
 if(!receipt||receipt.schema_version!==1||receipt.origin!==origin||!instant(receipt.checkpoint_at)||!Array.isArray(receipt.entries))throw Error('Invalid catalogue receipt');
 canonical(origin,home);
 const observed=new Map();
 for(const r of receipt.entries){
  canonical(origin,r.url);
  if(observed.has(r.url)||!hex(r.content_sha256)||!instant(r.catalogued_at)||r.catalogued_at>receipt.checkpoint_at)throw Error('Invalid catalogue entry');
  observed.set(r.url,r);
 }
 const seen=new Set(),entries=[],inventory=[];
 for(const d of documents){
  canonical(origin,d.url);
  if(seen.has(d.url)||!hex(d.content_sha256)||typeof d.title!=='string'||!d.title.trim()||typeof d.description!=='string'||!d.description.trim())throw Error('Invalid distribution document');
  seen.add(d.url);
  const old=observed.get(d.url);
  const date=old?.content_sha256===d.content_sha256?old.catalogued_at:null;
  inventory.push({url:d.url,content_sha256:d.content_sha256,catalogued_at:date});
  if(date)entries.push({...d,catalogued_at:date});
 }
 // Catalogue entries describe public informational pages, not article publication dates.
 entries.sort((a,b)=>b.catalogued_at.localeCompare(a.catalogued_at)||a.url.localeCompare(b.url));
 const root=home.replace(/\/$/,'');
 const rssUrl=root+'/rss.xml',atomUrl=root+'/atom.xml';
 const title=name+' — Public reference updates';
 const summary='Public informational references; dates record catalogue admission, not scientific publication.';
 const decl='<?xml version="1.0" encoding="UTF-8"?>\n';
 const rss=decl+'<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel><title>'+xml(title)+'</title><link>'+xml(home)+'</link><description>'+xml(summary)+'</description><language>'+xml(language)+'</language><lastBuildDate>'+new Date(receipt.checkpoint_at).toUTCString()+'</lastBuildDate><atom:link href="'+xml(rssUrl)+'" rel="self" type="application/rss+xml"/>'+entries.map(e=>'<item><title>'+xml(e.title)+'</title><link>'+xml(e.url)+'</link><guid isPermaLink="true">'+xml(e.url)+'</guid><description>'+xml(e.description)+'</description><category>Informational reference</category></item>').join('')+'</channel></rss>\n';
 const atom=decl+'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="'+xml(language)+'"><id>'+xml(atomUrl)+'</id><title>'+xml(title)+'</title><subtitle>'+xml(summary)+'</subtitle><updated>'+receipt.checkpoint_at+'</updated><author><name>'+xml(name+' reference catalogue')+'</name></author><link rel="self" href="'+xml(atomUrl)+'" type="application/atom+xml"/><link rel="alternate" href="'+xml(home)+'" type="text/html"/>'+entries.map(e=>'<entry><id>'+xml(e.url)+'</id><title>'+xml(e.title)+'</title><updated>'+e.catalogued_at+'</updated><link rel="alternate" href="'+xml(e.url)+'"/><summary>'+xml(e.description)+'</summary><category term="informational-reference"/></entry>').join('')+'</feed>\n';
 return {rss,atom,json:JSON.stringify({schema_version:1,origin,checkpoint_at:receipt.checkpoint_at,documents:inventory},null,2)+'\n',count:entries.length};
}
