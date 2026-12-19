import {readFileSync} from 'node:fs';
import {esc} from './site.mjs';
export const records = [
 {id:'H-001',route:'/research/h-001/',file:'H-001-v0.1.0.md',title:'Predictive decision advantage',description:'H-001 v0.1.0: a bounded, falsifiable hypothesis about future-state representations.',status:'Hypothesis and architecture candidate',related:[['/research/h-001/v0.1.1/','Proposed clarification v0.1.1 (not adopted)']]},
 {id:'H-001',route:'/research/h-001/v0.1.1/',file:'H-001-v0.1.1.md',title:'Predictive decision advantage — clarification candidate',description:'H-001 v0.1.1: proposed documentary clarification of protocol reference and action semantics, unchanged scientific claim.',status:'Documentary successor candidate — not adopted',version:'v0.1.1',related:[['/research/h-001/','H-001 v0.1.0 (historical)'],['/research/p-001/v0.2.0/','P-001 v0.2.0 (candidate)']]},
 {id:'H-002',route:'/research/h-002/',file:'H-002-v0.1.0.md',title:'Direct selection sufficiency',description:'H-002 v0.1.0: competing direct-selection hypothesis under matched conditions.',status:'Competing hypothesis candidate'},
 {id:'P-001',route:'/research/p-001/',file:'P-001-v0.1.0.md',title:'Offline branching study',description:'P-001 v0.1.0: proposed offline study, resource accounting and preregistration gates.',status:'Preregistration candidate — not registered',related:[['/research/p-001/v0.2.0/','Proposed revision v0.2.0 (not frozen)']]},
 {id:'P-001',route:'/research/p-001/v0.2.0/',file:'P-001-v0.2.0.md',title:'Offline branching study — revision candidate',description:'P-001 v0.2.0: paired hypothesis targets, prospective protocol and unresolved freeze prerequisites.',status:'Design-only revision — NOT FROZEN, REGISTERED OR STARTED',version:'v0.2.0',related:[['/research/p-001/','P-001 v0.1.0 (historical)'],['/research/freeze-readiness/','FR-001 freeze readiness'],['/research/h-001/v0.1.1/','H-001 v0.1.1 (candidate)'],['/research/h-002/','H-002 v0.1.0']]},
 {id:'FR-001',route:'/research/freeze-readiness/',file:'FR-001-v0.1.0.md',title:'Protocol freeze readiness',description:'FR-001 v0.1.0: baseline reconciliation, observed pilot limitations and unresolved readiness gates.',status:'FREEZE BLOCKED — no registration or study start',related:[['/research/p-001/v0.2.0/','P-001 v0.2.0 (candidate)'],['/research/vp-001/','VP-001 historical development pilot']]},
 {id:'W-001',route:'/research/w-001/',file:'W-001-v0.1.0.md',title:'Synthetic branching world',description:'W-001 v0.1.0: candidate integer-lattice world, partial observations and proposed scenario support.',status:'World specification and public fixture reference'},
 {id:'O-001',route:'/research/o-001/',file:'O-001-v0.1.0.md',title:'Reference oracle and evaluator',description:'O-001 v0.1.0: separated oracle, branch coverage and evaluator boundaries.',status:'Reference conformance candidate — independent review pending'},
 {id:'C-001',route:'/research/c-001/',file:'C-001-v0.1.0.md',title:'Comparator architecture candidates',description:'C-001 v0.1.0: structured predictive, direct score, one-step and statistical public-fixture prototypes.',status:'Architecture and fixture implementation candidate'},
 {id:'RA-001',route:'/research/ra-001/',file:'RA-001-v0.1.0.md',title:'Resource accounting',description:'RA-001 v0.1.0: phase-separated engineering resource accounting and candidate budget gates.',status:'Public-fixture accounting only — not study evidence'},
 {id:'DC-001',route:'/research/dc-001/',file:'DC-001-v0.1.0.md',title:'Dataset custody and leakage audit',description:'DC-001 v0.1.0: public fixture generation, provenance, split and byte commitment controls.',status:'Public-fixture custody reference — no sealed study dataset'},
 {id:'EI-001',route:'/research/ei-001/',file:'EI-001-v0.1.0.md',title:'Evaluator isolation and commitments',description:'EI-001 v0.1.0: bounded Linux fixture isolation and commit-before-score.',status:'Isolation conformance candidate — independent review pending'},
 {id:'VP-001',route:'/research/vp-001/',file:'VP-001-v0.1.0.md',title:'Development-only validation pilot',description:'VP-001 v0.1.0: capacity selection, family cross-fitting, calibration and exploratory assessment.',status:'Development pilot candidate — not confirmatory evidence'},
 {id:'RS-001',route:'/research/rs-001/',file:'RS-001-v0.1.0.md',title:'External decision deadline',description:'RS-001 v0.1.0: isolated decision supervision and pilot resource accounting.',status:'Supervisor fixture candidate — no real-time certification'},
 {id:'PRD-001',route:'/research/prd-001/',file:'PRD-001-v0.1.0.md',title:'Predictive risk discrimination remediation',description:'PRD-001 v0.1.0: matched learned risk heads, fresh development families, monotone calibration and prospective readiness gates.',status:'Development-only remediation — FREEZE BLOCKED',related:[['/research/vp-001/','VP-001 historical pilot'],['/research/freeze-readiness/','FR-001 freeze readiness'],['/research/p-001/v0.2.0/','P-001 candidate']]},
 {id:'PEU-001',route:'/research/peu-001/',file:'PEU-001-v0.1.0.md',title:'Predictive efficiency and contextual uncertainty',description:'PEU-001 v0.1.0: exact prefix reuse, observed-context uncertainty and paired development-only resource screens.',status:'Development-only candidate — FREEZE BLOCKED',related:[['/research/prd-001/','PRD-001 risk remediation'],['/research/freeze-readiness/','FR-001 readiness'],['/research/p-001/v0.2.0/','P-001 candidate']]},
 {id:'SOURCES',route:'/research/sources/',file:'SOURCES-v0.1.0.md',title:'Scientific context and provenance',description:'Primary scientific context and boundaries of original design claims.',status:'Background only — not experiment evidence'}
];
// Narrow renderer for our local versioned plain-text Markdown. Escape before inserting HTML.
// Only headings, paragraphs and HTTPS reference URLs; no raw HTML or remote fetching.
function inline(value){
 return value.split(/(https:\/\/[^\s<>()]+(?:\([^\s<>()]*\)[^\s<>()]*)?)/g).map((part,i)=>{
  if(i%2===0)return esc(part);
  const u=part.replace(/[.,;:]$/,'');return '<a href="'+esc(u)+'">'+esc(u)+'</a>'+esc(part.slice(u.length));
 }).join('');
}
function render(md){
 return md.trim().split(/\n\s*\n/).map((block,i)=>{
  const lines=block.split('\n');if(i===0&&lines[0].startsWith('# '))return lines.slice(1).length?'<p>'+inline(lines.slice(1).join(' '))+'</p>':'';
  if(lines[0].startsWith('## '))return '<section><h2>'+esc(lines[0].slice(3))+'</h2>'+ (lines.length>1?'<p>'+inline(lines.slice(1).join(' '))+'</p>':'')+'</section>';
  if(lines.every(l=>l.startsWith('- ')))return '<ul>'+lines.map(l=>'<li>'+inline(l.slice(2))+'</li>').join('')+'</ul>';
  return '<p>'+inline(lines.join(' '))+'</p>';
 }).join('');
}
export function researchPages({page,put}){
 page('/research/','Original research records','Versioned original hypotheses, architecture candidates and offline protocol proposals.',`<p class="eyebrow">R0 / RQ-001 / protocol revision candidate</p><h1>Research questions, not model claims.</h1><p class="lead">When does representing possible futures improve action selection under a finite resource budget?</p><p class="notice"><strong>Candidate research only.</strong> Public-fixture world, oracle, comparator, custody/isolation and development pilot reference code only. No trained or validated research WAM; no study registered or started, no confirmatory hypothesis results, conclusions or accepted owner reviews. Protocol freeze blocked.</p><div class="grid">${records.map(r=>'<article class="card"><p class="tag">'+esc(r.id)+' / '+esc(r.version||'v0.1.0')+ '</p><h2><a href="'+esc(r.route)+'">'+esc(r.title)+'</a></h2><p>'+esc(r.status)+'</p><p>'+esc(r.description)+'</p></article>').join('')}</div><p><a href="/program/">Research program R0–R3</a> · <a href="/governance/">Evidence and review boundaries</a></p>`);
 for(const r of records){
  const md=readFileSync(new URL('./docs/research/RQ-001/'+r.file,import.meta.url),'utf8');
  page(r.route,r.title,r.description,`<p class="eyebrow">RQ-001 / ${esc(r.id)} / ${esc(r.version||'v0.1.0')}</p><h1>${esc(r.title)}</h1><p class="notice"><strong>${esc(r.status)}.</strong> No execution authority, validated model or experimental result.</p><p><a href="/research/">All research records</a> · <a href="/research/records/${esc(r.file)}">Versioned source (Markdown)</a></p>${r.related?'<p>'+r.related.map(([url,label])=>'<a href="'+esc(url)+'">'+esc(label)+'</a>').join(' · ')+'</p>':''}${render(md)}`);
  put('research/records/'+r.file,md);
 }
}
