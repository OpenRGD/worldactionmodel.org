import assert from "node:assert/strict";
import {spawnSync} from "node:child_process";
import {readFileSync,readdirSync,lstatSync} from "node:fs";
import {fileURLToPath} from "node:url";
import {createHash} from "node:crypto";
import {join,relative,sep} from "node:path";
import {records} from "../research.mjs";
import {DOCS,ROWS,WORKSPACE_ROUTES,comparable,budgetProjection,allocationProjection} from "./research_workspace_projection.mjs";
import {previewFiles,startPreview} from "./serve_research_workspace.mjs";
const root=fileURLToPath(new URL("../",import.meta.url)),dist=join(root,"dist");
let checks=0;
function check(name,fn){fn();checks++;console.log("PASS workspace: "+name);}
function inventory(dir){const out=[];function walk(p){for(const e of readdirSync(p,{withFileTypes:true})){const f=join(p,e.name);if(e.isDirectory())walk(f);else{assert.ok(e.isFile()&&!lstatSync(f).isSymbolicLink());out.push([relative(dir,f).split(sep).join("/"),createHash("sha256").update(readFileSync(f)).digest("hex")]);}}}walk(dir);return out.sort((a,b)=>a[0].localeCompare(b[0]));}
function build(){const x=spawnSync(process.execPath,["scripts/preview_research_workspace.mjs"],{cwd:root,encoding:"utf8",timeout:60000});assert.equal(x.status,0,x.stderr||x.stdout);return previewFiles();}
const before=inventory(dist),first=build(),second=build();
check("public dist byte-identical across two preview renders",()=>assert.deepEqual(inventory(dist),before));
check("deterministic private output",()=>assert.deepEqual([...first].map(([k,b])=>[k,b.toString("hex")]).sort(),[...second].map(([k,b])=>[k,b.toString("hex")]).sort()));
check("all local routes, noindex and exact original Markdown",()=>{
  const paths=[...WORKSPACE_ROUTES,"/research/",...records.map(r=>r.route)];
  assert.equal([...second.keys()].filter(k=>k.endsWith("index.html")).length,paths.length);
  for(const p of paths){
    const s=second.get(p.slice(1)+"index.html").toString();
    assert.match(s,/name="robots" content="noindex,nofollow"/);assert.doesNotMatch(s,/rel="canonical"/);
    assert.equal((s.match(/<h1(?:\s|>)/g)||[]).length,1);
    for(const m of s.matchAll(/href="(\/[^"]*)"/g)){
      const k=m[1].split("#")[0];assert.ok(second.has(k.endsWith("/")?k.slice(1)+"index.html":k.slice(1)),p+" broken "+k);
    }
  }
  for(const r of records)assert.deepEqual(second.get("research/records/"+r.file),readFileSync(join(root,"docs/research/RQ-001",r.file)));
  assert.equal(Object.keys(DOCS).length,26);
});
check("explicit empty confirmatory and blocked scientific state",()=>{
  const s=second.get("workspace/benchmarks/index.html").toString();assert.match(s,/No registered study/);assert.match(s,/0\/5 prospective screens/);assert.match(s,/Not available/);
  assert.match(second.get("workspace/index.html").toString(),/FREEZE BLOCKED/);
  assert.match(second.get("workspace/resources/index.html").toString(),/K NOT_SET/);
});
check("compatible exploratory pair and exact engineering comparison",()=>{
  const find=id=>ROWS.find(r=>r.id===id);
  assert.ok(comparable(find("peu-pooled"),find("peu-direct"),"utility").ok);
  assert.ok(Math.abs(comparable(find("peu-pooled"),find("peu-direct"),"utility").delta-.0444506944444445)<1e-12);
  assert.ok(comparable(find("dfp-push-A-001-DNK"),find("dfp-push-A-001-DFP"),"cpu").ratio>6.6);
});
check("missing, invalid, withdrawn, stale, unavailable and nonfinite rejected",()=>{
  const [a,b]=ROWS;
  for(const state of ["missing","invalid","withdrawn","stale","unavailable"])assert.equal(comparable(a,{...b,state},"utility").delta,null);
  assert.equal(comparable(a,{...b,values:{utility:null}},"utility").ok,false);
  assert.equal(comparable(a,{...b,values:{utility:NaN}},"utility").ok,false);
  assert.equal(comparable(a,{...b,values:{utility:0}},"utility").ok,true);
  assert.equal(comparable(a,ROWS.find(r=>r.id==="peu-b1"),"utility").ok,false);
});
check("different scope/phase/host/source/unit and duplicate row rejected",()=>{
  const [a,b]=ROWS;
  for(const field of ["class","cohort","phase","world","fixture","seeds","denominator","host"])assert.equal(comparable(a,{...b,[field]:"different"},"utility").ok,false);
  assert.equal(comparable(a,{...b,source:{...b.source,job:0}},"utility").ok,false);
  assert.equal(comparable(a,b,"cpu").ok,false);assert.equal(comparable(a,a,"utility").ok,false);
  const d=ROWS.find(r=>r.id==="dfp-push-A-001-DNK"),e=ROWS.find(r=>r.id==="dfp-pr-A-001-DFP");assert.equal(comparable(d,e,"cpu").ok,false);
});
check("budget arithmetic matches historical scenario; no qualification",()=>{
  const a=budgetProjection("amd",2,10),b=budgetProjection("intel",1,0);
  assert.ok(Math.abs(a.a-1691.160479659)<1e-8);assert.ok(Math.abs(a.slackA+71.160479659)<1e-8);
  assert.ok(Math.abs(b.a-631.871621845)<1e-8);assert.equal(a.qualified,false);assert.throws(()=>budgetProjection("amd",6,10));assert.throws(()=>budgetProjection("unknown",1,0));
});
check("allocation count-only scenarios and invalid choices",()=>{
  assert.equal(allocationProjection(66,80,0).shortage,68);assert.equal(allocationProjection(36,40,0).remaining,2);assert.equal(allocationProjection(66,40,34).remaining,6);
  assert.equal(allocationProjection(66,40,34).qualified,false);assert.throws(()=>allocationProjection(66,80,35));
});
check("no raw receipt/data/artifact or public workspace files",()=>{
  assert.ok([...second.keys()].every(k=>/^(?:index\.html|workspace\/.*index\.html|research\/.*(?:index\.html|\.md)|styles\.css|robots\.txt|workspace-(?:client|projection)\.mjs)$/.test(k)));
  assert.ok(!before.some(([k])=>k.startsWith("workspace/")||k.includes("workspace-projection")));
});
const {server,origin}=await startPreview(0);
try{
  const response=await fetch(origin+"/workspace/");assert.equal(response.status,200);assert.equal(response.headers.get("x-robots-tag"),"noindex, nofollow");assert.match(response.headers.get("content-security-policy"),/connect-src 'none'/);
  for(const route of ["/package.json","/../package.json","/.git/config","/workspace/?x=1","/workspace-projection.json","/lab/efficiency/run.py"])assert.equal((await fetch(origin+route)).status,404,route);
  assert.equal((await fetch(origin+"/workspace/",{method:"POST"})).status,405);
  const head=await fetch(origin+"/workspace/",{method:"HEAD"});assert.equal(head.status,200);assert.equal(await head.text(),"");
  checks++;console.log("PASS workspace: loopback allowlist, no writes, no raw files, noindex/CSP");
}finally{await new Promise(ok=>server.close(ok));}
console.log("PASS RESEARCH-WORKSPACE-01A: "+checks+" local presentation checks; no experiment, allocation or publication.");
