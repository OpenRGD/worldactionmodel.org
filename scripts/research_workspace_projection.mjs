// Owner-local presentation only; not a shared contract, registry, receipt or data source.
const repo="https://github.com/OpenRGD/worldactionmodel.org";
export const BASE="442b56c772787ffba4cf62a89f2b909a1e47ad1e";
export const MANIFEST="46460d9189897bb9139d1480e8fec798dd0c60f10fb7d2c8af80f7ed715ec0be";
export const INVENTORY="86063fd184742ec2b0a87501785ee617b2377ddb03afde5cc48b08f0a63e8e57";
export const BUDGET=1800;
export const DOCS=Object.freeze({
  "docs/research/RQ-001/APR-001-v0.1.0.md": "4ec6bc444f96380d787873b686339305ee00b32b",
  "docs/research/RQ-001/BTR-001-v0.1.0.md": "a6830f48e0462cda7679acf33eee5699fd2681c1",
  "docs/research/RQ-001/C-001-v0.1.0.md": "b87ec66cc9db1e162df7937e20da15b884ba2e6f",
  "docs/research/RQ-001/DC-001-v0.1.0.md": "3cccf9e100606a80170440fd30da8159fab65cdd",
  "docs/research/RQ-001/DFP-001-v0.1.0.md": "575f94a69e6649c2dfa9ff14616e9ba92266828d",
  "docs/research/RQ-001/DNK-001-v0.1.0.md": "0313d18d7bcc073d2f3ce88a2bda961dd6f94b45",
  "docs/research/RQ-001/EI-001-v0.1.0.md": "2cee2383a3b18cfa4cc6d5cef5692bcf6482f536",
  "docs/research/RQ-001/FR-001-v0.1.0.md": "c0a1f39169a5d89f190d5d8ae49dacd0d8f58f69",
  "docs/research/RQ-001/H-001-v0.1.0.md": "0324b144e992cbc647dfe57bbc0d6756c2d4df2a",
  "docs/research/RQ-001/H-001-v0.1.1.md": "b4c62ec287ff1ca44c97bd7ab2502c6e34573835",
  "docs/research/RQ-001/H-002-v0.1.0.md": "0a934620be8e28b9b5b6b93a28a4a52386533fca",
  "docs/research/RQ-001/IFP-001-v0.1.0.md": "b6c5d2585b914af84cc52219806c9572e7f09cc6",
  "docs/research/RQ-001/O-001-v0.1.0.md": "2f41e4f1fff8eed1118c1dfe504e0b361bd8c350",
  "docs/research/RQ-001/P-001-v0.1.0.md": "d535a81e19db4d4a77d0d16955ef7d36ac43af91",
  "docs/research/RQ-001/P-001-v0.2.0.md": "b587b0e24eff3731b150f5c1d2328a72bccc34ad",
  "docs/research/RQ-001/PEU-001-v0.1.0.md": "bc774bb866be8464f8356ec9501cfd26d2d5c26b",
  "docs/research/RQ-001/PRD-001-v0.1.0.md": "a77b0deb24b9bf51d8f8752cdb4d3baf6c2c701c",
  "docs/research/RQ-001/PSQ-001-v0.1.0.md": "f42a5aa02b9096d6183e4d78f276aba586713888",
  "docs/research/RQ-001/RA-001-v0.1.0.md": "bd1a5fba9b65ae056ac2362116c495c230cc3016",
  "docs/research/RQ-001/RS-001-v0.1.0.md": "2c2c762c70c0d3ae796594c136f23327d995eccd",
  "docs/research/RQ-001/SOURCES-v0.1.0.md": "9c96dc77431667a765e57e7a664aba24869920d2",
  "docs/research/RQ-001/SWR-001-v0.1.0.md": "daa10c23d18044d6bb11f2a6314f329be21b0657",
  "docs/research/RQ-001/TMR-001-v0.1.0.md": "472ae18ad3bd8872ca540290f65b18b301f3cd15",
  "docs/research/RQ-001/TRQ-001-v0.1.0.md": "3c807db355466f529659698ddbc48f769aa425bd",
  "docs/research/RQ-001/VP-001-v0.1.0.md": "2cdf3ba635b07be64e50d3f0908087a903de0e6f",
  "docs/research/RQ-001/W-001-v0.1.0.md": "8f9e20e00448368f6acb31234a5c468417ef0147"
});
export function docURL(file){
  const path="docs/research/RQ-001/"+file;
  if(!Object.hasOwn(DOCS,path))throw Error("Unknown exact document");
  return repo+"/blob/"+BASE+"/"+path;
}
const source=(record,run,job)=>Object.freeze({record,owner:"OpenRGD/worldactionmodel.org",run,job,url:repo+"/actions/runs/"+run+"/job/"+job});
export const SOURCES=Object.freeze({
  peu:source("PEU-001 v0.1.0",47231689482,144700138418),
  dfpPush:source("DFP-001 v0.1.0",47378673240,145200527478),
  dfpPR:source("DFP-001 v0.1.0",47378678607,145200546019),
  swrIntel:source("SWR-001 v0.1.0",47405782527,145295829624),
  swrAMD:source("SWR-001 v0.1.0",47405797506,145295880714),
  ifp:source("IFP-001 v0.1.0",47639587010,146050664069)
});
export const METRICS=Object.freeze({
  utility:{label:"Achieved utility",unit:"normalized J",basis:"mean of five equal seed aggregates; 24 scheduled attempts per seed"},
  collision:{label:"Collision rate",unit:"percentage points",basis:"all scheduled attempts, including abstentions"},
  coverage:{label:"Decision coverage",unit:"percentage points",basis:"all scheduled attempts"},
  brier:{label:"Calibrated Brier",unit:"Brier score",basis:"all 27 candidate scores against paired branch outcomes; five seed aggregates"},
  concordance:{label:"Risk concordance",unit:"concordance",basis:"informative families; equal-family aggregation, five seed aggregates"},
  cpu:{label:"Fit CPU",unit:"CPU seconds",basis:"paired complete historical fit, same job/host, seed 0, 2592 rows"}
});
const common={class:"exploratory",phase:"development assessment",cohort:"PEU-assessment",world:"W-001/O-001 v0.1.0",fixture:MANIFEST,
  seeds:"0,1,2,3,4",denominator:"24 views x 5 seeds = 120 scheduled attempts; 12 assessment families",attempts:120,valid:120,failures:0,abstentions:4,
  source:SOURCES.peu,host:"historical CI; no timing comparison in this cohort",state:"observed",scope:"public development only; shared risk head; no confirmatory decision"};
function peu(id,label,u,c){
  return Object.freeze({...common,id,label,values:Object.freeze({utility:u,collision:c,coverage:96.6666666666667,brier:.11329335517029122,concordance:.9177804232804233}),screens:"0/5"});
}
function missing(id,label){return Object.freeze({...common,id,label,state:"missing",attempts:null,valid:null,failures:null,abstentions:null,values:Object.freeze({}),screens:null});}
const engineering=[];
for(const [run,src,values] of [["push",SOURCES.dfpPush,[5.979357294,.905152226,.969437204,.205108335]],["pr",SOURCES.dfpPR,[6.013720248,.905764849,.948795433,.205625879]]]){
  for(const [j,arm] of ["A-001","B0"].entries()){
    for(const [k,impl] of ["DNK","DFP"].entries()){
      engineering.push(Object.freeze({id:"dfp-"+run+"-"+arm+"-"+impl,label:arm+" / "+impl+" ("+run.toUpperCase()+")",
        class:"engineering",phase:"historical fit",cohort:"DFP-"+run+"-"+arm,world:"W-001/O-001 v0.1.0",fixture:MANIFEST,seeds:"0",
        denominator:"2592 historical training rows; one complete seed-0 fit",attempts:1,valid:1,failures:0,abstentions:null,source:src,
        host:"AMD EPYC 7763; CPython 3.14.4 / GCC 15.2.0 / glibc 2.43; within-job pair",state:"observed",
        scope:"byte-identical artifact; no outcome scoring or full-size fit",values:Object.freeze({cpu:values[2*j+k]})}));
    }
  }
}
export const ROWS=Object.freeze([
  peu("peu-pooled","A-001 / Pooled",.2684493055555556,14.1666666666667),
  peu("peu-context","A-001 / Context",.26181944444444444,15.2083333333333),
  peu("peu-direct","B0 / Direct",.2239986111111111,13.3333333333333),
  missing("peu-b1","B1 / One-step — not comparable in PEU"),
  missing("peu-b2","B2 / Frequency — not comparable in PEU"),
  ...engineering
]);
export function comparable(left,right,metric){
  const fail=reason=>({ok:false,reason,delta:null,ratio:null});
  if(!left||!right||!Object.hasOwn(METRICS,metric))return fail("Missing observation or metric.");
  if(left.id===right.id)return fail("Choose two distinct observations.");
  if(left.state!=="observed"||right.state!=="observed")return fail("Missing, invalid, withdrawn, stale or unavailable observation; no comparison.");
  const a=left.values?.[metric],b=right.values?.[metric];
  if(typeof a!=="number"||typeof b!=="number"||!Number.isFinite(a)||!Number.isFinite(b))return fail("Metric not available for both observations; not zero.");
  for(const field of ["class","cohort","phase","world","fixture","seeds","denominator","host"]){
    if(typeof left[field]!=="string"||!left[field]||left[field]!==right[field])return fail("Incompatible cohort, scope, denominator or host; no cross-cohort ranking.");
  }
  if(left.source?.job!==right.source?.job||left.source?.record!==right.source?.record)return fail("Different source receipt or revision.");
  if(metric==="cpu"&&left.class!=="engineering"||metric!=="cpu"&&left.class!=="exploratory")return fail("Different metric meaning or unit.");
  return {ok:true,reason:"Comparable historical observations only.",delta:a-b,ratio:metric==="cpu"&&b>0?a/b:null,unit:METRICS[metric].unit};
}
export const HOSTS=Object.freeze({
  intel:{label:"Intel Xeon 6975P-C",source:SOURCES.swrIntel,A:[13.121063771,618.750558074],B:[2.721450026,101.095408016]},
  amd:{label:"AMD EPYC 7763",source:SOURCES.swrAMD,A:[20.534056219,835.31321172],B:[4.275913898,144.298371594]}
});
export function budgetProjection(host,k,reserve){
  if(!Object.hasOwn(HOSTS,host)||!Number.isInteger(k)||k<1||k>5||![0,10,20].includes(reserve))throw Error("Unsupported illustrative scenario");
  const cap=BUDGET*(1-reserve/100);
  const h=HOSTS[host],cost=x=>x[0]+k*x[1],a=cost(h.A),b=cost(h.B);
  return {cap,a,b,slackA:cap-a,slackB:cap-b,qualified:false};
}
export const PLANS=Object.freeze([
  {groups:36,phases:"12 / 12 / 6 / 6",joint20:.00011608879923200019,joint33:.006570961196634081,joint50:.08817291259778525},
  {groups:66,phases:"12 / 18 / 12 / 24",joint20:.15277661104488666,joint33:.7225942854951938,joint50:.983701667553305},
  {groups:84,phases:"12 / 30 / 12 / 30",joint20:.5529892882175859,joint33:.9753102962016179,joint50:.9999369597684733}
]);
export const PRECISION=Object.freeze([
  {n:40,a:.1875,b:.125},{n:80,a:.484375,b:.375},{n:120,a:.75,b:.6875}
]);
export function allocationProjection(groups,shifted,reuse){
  if(!PLANS.some(p=>p.groups===groups)||![40,80,120,126].includes(shifted)||![0,34].includes(reuse))throw Error("Unsupported count-only scenario");
  const remaining=278+reuse-groups-200-shifted;
  return {remaining,shortage:Math.max(0,-remaining),qualified:false};
}
export const WORKSPACE_ROUTES=Object.freeze(["/","/workspace/","/workspace/rq-001/","/workspace/benchmarks/","/workspace/resources/","/workspace/precision/","/workspace/evidence/"]);

// 01B presentation helpers; the 01A aggregates and comparison semantics above are unchanged.
export function sourceAnchor(source){
  if(!Object.values(SOURCES).some(s=>s.job===source?.job&&s.run===source?.run&&s.record===source?.record&&s.url===source?.url))throw Error("Unknown historical source");
  return "source-"+source.job;
}
export function documentAnchor(file){
  docURL(file);return "doc-"+file.replace(/\.md$/,"");
}
export function comparisonFragment(left,right,metric){
  if(!ROWS.some(r=>r.id===left)||!ROWS.some(r=>r.id===right)||!Object.hasOwn(METRICS,metric))throw Error("Unknown comparison selection");
  return "#compare/"+left+"/"+right+"/"+metric;
}
export function parseComparisonFragment(hash){
  if(typeof hash!=="string"||!hash.startsWith("#compare"))return null;
  const bits=hash.split("/");
  if(bits.length!==4||bits[0]!=="#compare")return false;
  try{if(comparisonFragment(bits[1],bits[2],bits[3])!==hash)return false;}catch{return false;}
  return {left:bits[1],right:bits[2],metric:bits[3]};
}
export const COMPARE_PRESETS=Object.freeze([
  Object.freeze({id:"peu",label:"PEU · Pooled vs B0",left:"peu-pooled",right:"peu-direct",metric:"utility"}),
  ...["push","pr"].flatMap(run=>["A-001","B0"].map(arm=>Object.freeze({id:"dfp-"+run+"-"+arm,label:"DFP · "+arm+" / "+run.toUpperCase()+" CPU",left:"dfp-"+run+"-"+arm+"-DNK",right:"dfp-"+run+"-"+arm+"-DFP",metric:"cpu"})))
]);
export function chartDomain(metric,a,b){
  if(!Object.hasOwn(METRICS,metric)||![a,b].every(Number.isFinite))throw Error("Invalid plot input");
  const bounds=metric==="utility"?[-1.1,1]:metric==="collision"||metric==="coverage"?[0,100]:metric==="cpu"?[0,Math.max(a,b,1e-12)]:[0,1];
  if(a<bounds[0]||a>bounds[1]||b<bounds[0]||b>bounds[1])throw Error("Metric outside domain");
  return bounds;
}
export function documentMatches(file,blob,scope,query,filter){
  if(!["all","local","pinned"].includes(filter)||!["local","pinned"].includes(scope)||typeof query!=="string"||typeof file!=="string"||typeof blob!=="string")return false;
  const q=query.trim().toLowerCase().slice(0,160);
  return (filter==="all"||scope===filter)&&(!q||(file+" "+blob).toLowerCase().includes(q));
}
