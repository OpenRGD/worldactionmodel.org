// Isolated offline preview. Reuse original site/research renderer; never write public dist.
import {readFileSync,writeFileSync,mkdirSync,lstatSync,existsSync,readdirSync} from "node:fs";
import {createHash} from "node:crypto";
import {site,esc} from "../site.mjs";
import {records,researchPages} from "../research.mjs";
import {BASE,DOCS,MANIFEST,INVENTORY,ROWS,SOURCES,HOSTS,METRICS,PLANS,PRECISION,budgetProjection,allocationProjection,docURL,WORKSPACE_ROUTES,sourceAnchor,documentAnchor,COMPARE_PRESETS} from "./research_workspace_projection.mjs";

const root=new URL("../",import.meta.url),preview=new URL(".research-workspace-preview/",root),out=new URL("dist/",preview);
const E=esc,num=(n,d=3)=>typeof n==="number"?n.toFixed(d):"Not available";
export function verifyBlob(raw,pin){return createHash("sha1").update("blob "+raw.length+"\0").update(raw).digest("hex")===pin;}
export function verifyDocuments(){
  for(const [path,pin] of Object.entries(DOCS)){
    const raw=readFileSync(new URL(path,root));
    if(!verifyBlob(raw,pin))throw Error("Exact documentary source drift: "+path);
  }
}
function dirSafe(url){
  if(existsSync(url)){const st=lstatSync(url);if(st.isSymbolicLink()||!st.isDirectory())throw Error("Unsafe local preview directory");}
}
function link(url,label){return '<a href="'+E(url)+'"'+(url.startsWith("https:")?' rel="noreferrer"':'')+'>'+E(label)+'</a>';}
function doc(file,label=file){return link(docURL(file),label);}
function source(x){return link(x.url,x.record+" · run "+x.run+" / job "+x.job);}
function evidenceJump(x){return link("/workspace/evidence/#"+sourceAnchor(x),"View evidence");}
function sourceWithEvidence(x){return source(x)+" · "+evidenceJump(x);}
const navigation=[["/workspace/","Overview"],["/workspace/rq-001/","Research question"],["/workspace/benchmarks/","Benchmarks"],["/workspace/resources/","Resources"],["/workspace/precision/","Precision"],["/workspace/evidence/","Evidence"]];
const banner='<div class="workspace-banner"><strong>Offline, read-only design preview</strong><span>Historical public-fixture observations and conditional planning only. No study registered or started. No allocation, execution or publication authority. Local loopback is not authenticated protection.</span></div>';
const hold='<p class="status-word">FREEZE BLOCKED · APR-H: defer allocation · K NOT_SET</p>';
function breadcrumb(title,archive=false){return '<nav class="workspace-breadcrumb" aria-label="Breadcrumb">'+link("/workspace/","Workspace")+(archive?' <span aria-hidden="true">/</span> '+link("/research/","Research archive"):'')+' <span aria-hidden="true">/</span> <span aria-current="page">'+E(title)+'</span></nav>';}
function shell(path,kicker,title,lead,body){return '<p class="workspace-local">WAM / Research workspace / 01B</p>'+(path==="/workspace/"?"":breadcrumb(title))+'<p class="workspace-kicker">'+E(kicker)+'</p><h1>'+E(title)+'</h1><p class="lead">'+E(lead)+'</p>'+banner+body;}
function table(caption,headers,rows,labels="Comparison table",rowMeta=[]){
  return '<div class="table-scroll" tabindex="0" role="region" aria-label="'+E(labels)+'"><table><caption>'+E(caption)+'</caption><thead><tr>'+headers.map(h=>'<th scope="col">'+E(h)+'</th>').join("")+'</tr></thead><tbody>'+rows.map((r,j)=>{const meta=rowMeta[j]||{},attrs=Object.entries(meta).map(([k,v])=>{if(!/^(?:id|data-[a-z-]+|aria-current)$/.test(k))throw Error("Unsupported row metadata");return ' '+k+'="'+E(v)+'"';}).join("");return '<tr'+attrs+'>'+r.map((v,i)=>i===0?'<th scope="row">'+v+'</th>':'<td>'+v+'</td>').join("")+'</tr>';}).join("")+'</tbody></table></div>';
}
const stat=(value,label)=>'<div class="stat"><strong>'+E(value)+'</strong><span>'+E(label)+'</span></div>';
const card=(url,title,body)=>'<article class="card"><h2><a class="workspace-card-link" href="'+E(url)+'">'+E(title)+'</a></h2><p>'+E(body)+'</p></article>';
const opt=(value,label,selected=false)=>'<option value="'+E(value)+'"'+(selected?' selected':'')+'>'+E(label)+'</option>';
const script='<script type="module" src="/workspace-client.mjs"></script>';
function choices(id,label,opts){return '<div><label for="'+id+'">'+E(label)+'</label><select id="'+id+'">'+opts.join("")+'</select></div>';}
const overview=shell("/workspace/","RQ-001 / Program R0","Research workspace","Review the research question, historical measurements and prospective constraints without changing the research plan.",hold+
  '<div class="stat-grid">'+stat("26","Versioned research documents")+stat("0/5","PEU readiness screens per mode")+stat("≤278","Potential remaining geometry groups")+stat("1,800 s","CPU cap per arm and seed")+'</div>'+
  '<div class="grid">'+card("/workspace/rq-001/","Hypotheses & protocols","One research question, competing hypotheses, exact versions and a separate protocol lifecycle.")+
  card("/workspace/benchmarks/","Benchmark explorer","Exploratory quality metrics and paired engineering measurements; incompatible comparisons are refused.")+
  card("/workspace/resources/","Resource planning","Historical host scenarios, trial sensitivity and unqualified budget reservations.")+
  card("/workspace/precision/","Dataset & precision","Exposure inventory, family count constraints and hypothetical directional rule fractions.")+
  card("/workspace/evidence/","Evidence & review","Exact source links, data limitations and owner decisions.")+'</div>'+
  '<section><h2>Confirmatory evidence</h2><p>No confirmatory observations or assessments exist. The study has not started. An empty evidence state is not a result of zero.</p></section>');
function question(){
  return shell("/workspace/rq-001/","Question & method","When does prediction help?","RQ-001 compares action-conditioned future representations with a serious direct selector under common information and finite resources.",hold+
  '<div class="grid"><article class="card"><p class="tag">H-001 / unadopted clarification</p><h2>Predictive advantage</h2><p>Proposed lower bound of the paired 95% utility difference at least 0.05; directional collision guard ≤ 0.01; both arms meet resource caps and calibrated Brier no worse than training-frequency reference.</p><p>'+link("/research/h-001/","Historical v0.1.0")+' · '+link("/research/h-001/v0.1.1/","Candidate v0.1.1")+'</p></article>'+
  '<article class="card"><p class="tag">H-002 / v0.1.0</p><h2>Direct selection sufficiency</h2><p>Proposed upper bound of the paired utility difference below 0.05; opposite directional collision guard ≤ 0.01; B0 meets resource caps. Both hypotheses may remain unsupported.</p><p>'+link("/research/h-002/","Exact H-002 record")+'</p></article></div>'+
  '<h2>Protocol and design choices</h2><p>'+link("/research/p-001/","P-001 v0.1.0 historical")+' · '+link("/research/p-001/v0.2.0/","P-001 v0.2.0 candidate (not adopted)")+' · '+link("/research/freeze-readiness/","FR-001")+'</p>'+
  table("Prospective decisions — none adopted",["Design","Disposition"],[["E", "Exact numerical reference"],["S-F","Priority for independent review; matched search opportunity, strong B0"],["S-B","Separate operational estimand; budget-admitted prefix"],["M","Conditional scientific method alternative"],["APR-H","Defer allocation pending independent review"],["K","NOT_SET; five is a ceiling"]].map(r=>r.map(E)))+
  '<p>'+doc("TMR-001-v0.1.0.md","TMR-001")+' · '+doc("PSQ-001-v0.1.0.md","PSQ-001")+' · '+doc("APR-001-v0.1.0.md","APR-001")+'</p>'+
  '<p>Risk threshold 0.10, abstention J = −1.10, 27 open-loop symbolic sequences, five paired seeds. These are candidate scientific criteria, not physical safety or execution authority.</p>');
}
function benchmarks(){
  const p=ROWS.filter(r=>r.class==="exploratory"),eng=ROWS.filter(r=>r.class==="engineering");
  const rows=p.map(r=>[E(r.label),E(num(r.values.utility,6)),E(typeof r.values.collision==="number"?num(r.values.collision,2)+"%":"Not available"),E(typeof r.values.coverage==="number"?num(r.values.coverage,2)+"%":"Not available"),E(r.valid===null?"Not available":r.valid+"/"+r.attempts),E(r.abstentions??"Not available"),E(r.screens??"Not available")]);
  const eRows=eng.filter((r,i)=>i%2===0).map(r=>{const q=eng[eng.indexOf(r)+1];return [E(r.label.split(" / ")[0]),E(r.source.job===SOURCES.dfpPush.job?"Push":"PR"),E(num(r.values.cpu,3)),E(num(q.values.cpu,3)),E(num(r.values.cpu/q.values.cpu,2)+"×"),sourceWithEvidence(r.source)];});
  const all=ROWS.map(r=>opt(r.id,r.label,r.id==="peu-pooled")),right=ROWS.map(r=>opt(r.id,r.label,r.id==="peu-direct"));
  return shell("/workspace/benchmarks/","Historical observations","Benchmark explorer","Compare only compatible observations: same cohort, source, phase, fixture, seed scope, units and denominator.", 
  '<section id="peu"><p class="workspace-kicker">Exploratory development</p><h2>PEU-001 · paired assessment</h2><p>Five paired seeds, 24 assessment views each (12 families); 120 scheduled attempts per mode. 120/120 valid score vectors, four abstentions, zero invalid/timeouts in each reported mode. Two informative selection families; six informative assessment families. All modes passed 0/5 prospective screens.</p>'+
  table("Historical mean across five seed aggregates, no confirmatory assessment",["Comparator / mode","Utility (J)","Collisions","Coverage","Valid / expected","Abstentions","Readiness"],rows,"Exploratory benchmark table")+
  '<p class="small-note">Common calibrated risk head: mean Brier 0.113293 vs training-frequency baseline Brier 0.141860; concordance 0.917780. Pooled and Context are modes of A-001, not independent families. B1/B2 have no comparable PEU result.</p><p>'+sourceWithEvidence(SOURCES.peu)+' · '+link("/research/peu-001/","Protocol and scope")+'</p></section>'+
  '<section id="dfp"><p class="workspace-kicker">Observed engineering</p><h2>DFP-001 · exact historical fit</h2><p>2592 historical training rows, seed 0, AMD EPYC 7763, CPython 3.14.4 / GCC 15.2.0 / glibc 2.43. Same host and input within each job, identical artifacts. Not a full-size fit.</p>'+
  table("CPU seconds per complete paired historical fit",["Arm","Runner","DNK (s)","DFP (s)","Ratio","Source"],eRows,"Engineering benchmark table")+
  '<p>12960 exact feature/target/norm checks and 36 prediction comparisons in each run, no outcome scoring. '+doc("DFP-001-v0.1.0.md","DFP method")+'</p></section>'+
  '<section class="card" id="compare"><h2>Compare two historical observations</h2><p class="small-note">Left minus right; CPU ratio is left / right. No ranking across incompatible cohorts. Not available is never zero. Local URL fragments retain the chosen pair; no plan is changed.</p><div class="compare-toolbar">'+choices("compare-preset","Guided comparison",[opt("custom","Custom pair"),...COMPARE_PRESETS.map(p=>opt(p.id,p.label,p.id==="peu"))])+'<div class="button-row"><button type="button" id="compare-swap">Swap observations</button><button type="button" id="compare-reset">Reset</button></div></div><div class="comp-controls">'+choices("compare-left","Left observation",all)+choices("compare-right","Right observation",right)+choices("compare-metric","Metric",Object.entries(METRICS).map(([k,v])=>opt(k,v.label,k==="utility")))+'</div>'+
  '<div id="compare-result" class="result-panel" role="status" aria-live="polite" data-status="waiting">Interactive comparison requires JavaScript. Historical tables remain available.</div>'+
  '<figure class="comparison-figure" id="compare-figure" hidden><figcaption id="compare-chart-title">Comparable historical values</figcaption><div class="pair-legend"><div><span class="legend-key left-key" aria-hidden="true"></span><span id="compare-left-label">Left</span><strong id="compare-left-value"></strong></div><div><span class="legend-key right-key" aria-hidden="true"></span><span id="compare-right-label">Right</span><strong id="compare-right-value"></strong></div></div><svg id="compare-svg" role="img" aria-labelledby="compare-plot-title compare-plot-desc" viewBox="0 0 360 108"><title id="compare-plot-title">Two comparable historical values</title><desc id="compare-plot-desc"></desc><line x1="30" x2="330" y1="83" y2="83" class="axis"/><line id="compare-zero" y1="7" y2="83" class="zero-axis"/><rect id="compare-bar-left" y="12" height="24" rx="3" class="left-bar"/><rect id="compare-bar-right" y="46" height="24" rx="3" class="right-bar"/><text id="compare-min" x="30" y="101" text-anchor="start"></text><text id="compare-max" x="330" y="101" text-anchor="end"></text></svg><p class="small-note">Common metric domain and zero baseline; no inferred scientific preference.</p></figure>'+
  '<div class="grid provenance-grid" id="compare-provenance" hidden><article class="card"><h3>Left provenance</h3><dl id="compare-left-context"></dl><p id="compare-left-source"></p></article><article class="card"><h3>Right provenance</h3><dl id="compare-right-context"></dl><p id="compare-right-source"></p></article></div></section>'+
  '<section><p class="workspace-kicker">Conditional planning</p><h2>Not measured model performance</h2><p>Explore '+link("/workspace/resources/","resource scenarios")+' and '+link("/workspace/precision/","precision assumptions")+' separately.</p></section>'+
  '<section><p class="workspace-kicker">Confirmatory evidence</p><h2>Not generated</h2><p>No registered study, admitted confirmatory evidence, conclusions or third-party model ranking. No comparable external-model results.</p></section>'+script);
}
function resources(){
  const q=budgetProjection("amd",2,10);
  return shell("/workspace/resources/","Conditional projection / SWR-001","Whole-budget explorer","Explore the existing whole-arm/seed rehearsal. These calculations are not a measured full-size training run or an approved schedule.",hold+
  '<div class="card" id="swr"><div class="comp-controls">'+choices("budget-host","Historical host",Object.entries(HOSTS).map(([k,v])=>opt(k,v.label,k==="amd")))+choices("budget-trials","Equivalent configurations",[1,2,3,4,5].map(k=>opt(k,String(k),k===2)))+choices("budget-reserve","Illustrative reserve",[0,10,20].map(k=>opt(k,k+"%",k===10)))+'</div>'+
  '<p class="small-note">T(k) = F₀ + k × t. Available = 1800 × (1 − reserve/100). Includes conditional SWR stage costs; excludes still unqualified full pipeline and host costs. K NOT_SET.</p>'+
  '<div id="budget-result" class="result-panel" role="status" aria-live="polite"><p>Scenario available: <strong id="budget-cap">'+num(q.cap,1)+'</strong> CPU-s</p><div class="stat-grid"><div class="stat"><strong id="budget-a">'+num(q.a,1)+'</strong><span>A-001 CPU-s</span><meter id="meter-a" class="meter" min="0" max="'+q.cap+'" value="'+Math.min(q.cap,q.a)+'" aria-label="A-001 conditional cost relative to available budget"></meter><span id="slack-a">Exceeds illustrative availability by '+num(-q.slackA,1)+' s</span></div><div class="stat"><strong id="budget-b">'+num(q.b,1)+'</strong><span>B0 CPU-s</span><meter id="meter-b" class="meter" min="0" max="'+q.cap+'" value="'+Math.min(q.cap,q.b)+'" aria-label="B0 conditional cost relative to available budget"></meter><span id="slack-b">Conditional margin '+num(q.slackB,1)+' s</span></div></div><p id="budget-source">'+source(HOSTS.amd.source)+' · '+evidenceJump(HOSTS.amd.source)+'</p><p class="status-word">Not qualified. No configuration or reserve is adopted.</p></div></div>'+
  '<h2>All five conditional trial counts</h2>'+table("Same host and reserve; one arm and seed, CPU seconds",["Equivalent trials","A-001 estimate","A-001 slack","B0 estimate","B0 slack"],[1,2,3,4,5].map(k=>{const x=budgetProjection("amd",k,10);return [E(k),E(num(x.a,1)),E(num(x.slackA,1)),E(num(x.b,1)),E(num(x.slackB,1))];}),"Whole-budget sensitivity matrix",[1,2,3,4,5].map(k=>({id:"budget-row-"+k,"aria-current":k===2?"true":"false"})))+
  '<p class="small-note">Negative slack means a conditional excess; none of these scenarios is qualified or adopted.</p><h2>Measured vs projected</h2><p>SWR traversed 2,073,600 copied physical records, not independent families. Host timings differ; the two scenarios are not confidence limits. Training, independent oracle/generator, real ingestion, B1/B2, failures and dedicated aggregate control remain unqualified.</p>'+
  '<p>'+sourceWithEvidence(SOURCES.swrIntel)+' · '+sourceWithEvidence(SOURCES.swrAMD)+' · '+doc("SWR-001-v0.1.0.md","SWR specification")+' · '+doc("PSQ-001-v0.1.0.md","PSQ review")+'</p>'+script);
}
function precision(){
  const q=allocationProjection(66,80,0);
  return shell("/workspace/precision/","Conditional planning / IFP & APR","Dataset and precision","Count-only family capacity and previously computed statistical sensitivities. No selection of group IDs, new simulation or allocation.",hold+
  '<div class="stat-grid" id="ifp">'+stat("400","Public geometry identities")+stat("102","Generated union")+stat("122","Excluded union")+stat("≤278","Remaining optimistic upper bound")+'</div><p>Independent audit pending. Historical training-only nonproxy reuse ceiling ≤34, not authorized. Copies, seeds and branch draws do not increase independent families.</p>'+
  table("Joint selection/assessment informativeness under assumed independent phase families",["New groups","Train / select / cal / assess","p=20%","p=1/3","p=50%"],PLANS.map(p=>[E(p.groups),E(p.phases),E(num(p.joint20*100,3)+"%"),E(num(p.joint33*100,3)+"%"),E(num(p.joint50*100,3)+"%")]),"Informative-family scenarios")+
  '<section class="card"><h2>Count compatibility</h2><p>Necessary condition D + 200 + N ≤ 278 + R. Fixed other study count 200; no support extension in this view. R is hypothetical historical training-only reuse, never authorization.</p><div class="comp-controls">'+choices("alloc-groups","Future development groups",PLANS.map(p=>opt(p.groups,String(p.groups),p.groups===66)))+choices("alloc-shifted","Shifted families",[40,80,120,126].map(n=>opt(n,String(n),n===80)))+choices("alloc-reuse","Hypothetical historical reuse",[opt(0,"0 — strict freshness",true),opt(34,"34 — optimistic ceiling")])+'</div><div id="alloc-result" class="result-panel" role="status" aria-live="polite">Count shortage: '+q.shortage+' groups. Not an allocation approval.</div></section>'+
  '<h2>Hypothetical directional rule fractions</h2>'+table("IFP mid-variance scenarios: separate assumed truths, 64 simulated replicates, not empirical power",["Shifted families","H-001 assumed U=.10, C=0","H-002 assumed U=0, C=0"],PRECISION.map(p=>[E(p.n),E(num(p.a*100,2)+"%"),E(num(p.b*100,2)+"%")]),"Conditional statistical scenarios")+
  '<p>Conditional on all other guards and validity. Utility margin 0.05, collision difference guard 0.01 unchanged. No sample size adopted. '+sourceWithEvidence(SOURCES.ifp)+' · '+doc("IFP-001-v0.1.0.md","IFP-001")+' · '+doc("APR-001-v0.1.0.md","APR-001")+'</p>'+script);
}
function evidence(){
  const rendered=new Set(records.map(r=>r.file));
  const entries=Object.entries(DOCS).map(([path,sha])=>{const file=path.split("/").at(-1);return {file,sha,record:records.find(r=>r.file===file)};});
  const rows=entries.map(({file,sha,record})=>[record?link(record.route,file):doc(file,file),E(record?"Local exact version":"Pinned repository document"),'<code>'+E(sha)+'</code>',doc(file,"Exact source")]);
  const returns={peu:["/workspace/benchmarks/#peu","PEU benchmark"],dfpPush:["/workspace/benchmarks/#dfp","DFP benchmark"],dfpPR:["/workspace/benchmarks/#dfp","DFP benchmark"],swrIntel:["/workspace/resources/#swr","Resource scenarios"],swrAMD:["/workspace/resources/#swr","Resource scenarios"],ifp:["/workspace/precision/#ifp","Precision scenarios"]};
  return shell("/workspace/evidence/","Provenance and review","Evidence and review","Every displayed aggregate retains an exact historical source. These observations are documentary, not admitted RunEvidence or scientific conclusions.",hold+
  '<h2>Source evidence</h2><p>Open the historical receipt or return to its local analysis. Browser Back preserves a comparison fragment. No raw receipts are served.</p>'+
  table("Reviewed aggregate source links (no raw receipts or logs served)",["Record","Owner","Workflow evidence","Local view"],Object.entries(SOURCES).map(([key,v])=>[E(v.record),E(v.owner),source(v),link(...returns[key])]),"Historical workflow sources",Object.values(SOURCES).map(v=>({id:sourceAnchor(v)})))+
  '<p>Exact Research baseline <code>'+E(BASE)+'</code>; PEU manifest <code>'+E(MANIFEST)+'</code>; IFP inventory <code>'+E(INVENTORY)+'</code>.</p>'+
  '<h2>Versioned research records</h2><p>'+rendered.size+' documents reuse the existing renderer and exact Markdown bytes. The remaining records link to exact repository versions. No latest fallback or new catalog.</p>'+
  '<div class="evidence-tools"><div><label for="doc-search">Find document or Git blob</label><input id="doc-search" type="search" maxlength="160" placeholder="e.g. APR-001 or v0.2.0" autocomplete="off"></div>'+choices("doc-scope","Document location",[opt("all","All records",true),opt("local","Rendered locally"),opt("pinned","Pinned repository only")])+'<button type="button" id="doc-reset">Clear filters</button></div>'+
  '<p id="doc-count" role="status" aria-live="polite">26 of 26 records</p><p id="doc-empty" hidden>No matching documents. Clear filters to restore the complete index.</p>'+
  table("Exact document identity (local presentation pins, not adopted shared contracts)",["Document","View","Git blob","Provenance"],rows,"Versioned source records",entries.map(({file,sha,record})=>({id:documentAnchor(file),"data-doc-file":file,"data-doc-blob":sha,"data-doc-scope":record?"local":"pinned"})))+
  '<h2>Review boundaries</h2><p>G03/G04/G05/G07/G08 BLOCKED; G11 NOT AUTHORIZED. Independent methodology, allocation, rights, actual resource/host and custody qualification pending. Corrected, invalid, withdrawn, stale or unavailable observations must not enter comparable cohorts. Purge or unavailability does not erase scientific exposure or establish hypothesis refutation.</p>'+
  '<p>Research owns interpretations. Knowledge owns ModelRef and catalog; Execution owns RunEvidence and runtime; regia owns authorized database views, identity, custody and lifecycle. No live adapter or public Data API. '+link("/research/","Existing research archive")+'</p>'+script);
}
verifyDocuments();dirSafe(preview);mkdirSync(preview,{recursive:true});dirSafe(out);
const {page,put,finish}=site({key:"research",dir:new URL("local.mjs",preview),nav:[...navigation,["/research/","Archive"]]});
page("/","Offline research preview","Entry to the isolated research workspace.",shell("/","Local preview","World Action Model research","Open the offline workspace. Public routes and production output remain unchanged.",hold+'<p>'+link("/workspace/","Open Research Workspace →")+'</p>'));
page("/workspace/","Research workspace","Local research overview and unresolved decisions.",overview);
page("/workspace/rq-001/","Research question","Exact competing hypotheses and unadopted protocols.",question());
page("/workspace/benchmarks/","Benchmark explorer","Scoped exploratory and engineering observations.",benchmarks());
page("/workspace/resources/","Resource planning","Conditional historical resource sensitivity.",resources());
page("/workspace/precision/","Dataset and precision","Count-only allocation and hypothetical precision scenarios.",precision());
page("/workspace/evidence/","Evidence and review","Exact document and workflow provenance.",evidence());
// Reuse exact original renderer and Markdown. Add navigation in private HTML only.
researchPages({put,page:(path,title,description,body)=>{
  const record=records.find(r=>r.route===path);
  if(path==="/research/")body=breadcrumb("Research archive")+body.replace('href="/program/"','href="/workspace/"').replace('href="/governance/"','href="/workspace/evidence/"')+'<p>'+link("/workspace/evidence/","Search all 26 exact document records")+'</p>';
  else if(record)body=breadcrumb(record.id+" / "+(record.version||"v0.1.0"),true)+'<p class="small-note">'+link("/workspace/evidence/#"+documentAnchor(record.file),"View exact evidence entry")+'</p>'+body;
  page(path,title,description,body);
}});
finish();
const css=readFileSync(new URL("styles.css",out),"utf8")+ "\n"+readFileSync(new URL("./research_workspace.css",import.meta.url),"utf8");
put("styles.css",css);
put("robots.txt","User-agent: *\nDisallow: /\n");
put("workspace-client.mjs",readFileSync(new URL("./research_workspace_client.mjs",import.meta.url),"utf8"));
put("workspace-projection.mjs",readFileSync(new URL("./research_workspace_projection.mjs",import.meta.url),"utf8"));
// The existing shell has a production canonical URL and inline footer style.
// Remove only in private output, preserve original renderer and public routes.
function rewrite(dir){for(const e of readdirSync(dir,{withFileTypes:true})){const url=new URL(e.name+(e.isDirectory()?"/":""),dir);if(e.isDirectory())rewrite(url);else if(e.name==="index.html"){let html=readFileSync(url,"utf8");html=html.replace('aria-label="Main navigation"','aria-label="Workspace navigation"').replace('content="noindex,follow"','content="noindex,nofollow"').replace(/<link rel="canonical" href="[^"]+">/,"").replace(' style="padding:0"',"");html=html.replace("</head>",'<meta name="referrer" content="no-referrer"></head>');writeFileSync(url,html);}}}
rewrite(out);
console.log("PASS local preview: "+(WORKSPACE_ROUTES.length+records.length+1)+" HTML routes, "+records.length+" original exact records; public dist untouched.");
