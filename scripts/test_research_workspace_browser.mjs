// Actual installed Chromium/Chrome through CDP pipe. No browser download or external site.
import assert from "node:assert/strict";
import {spawn} from "node:child_process";
import {existsSync} from "node:fs";
import {mkdtemp,rm} from "node:fs/promises";
import {tmpdir} from "node:os";
import {join} from "node:path";
import {startPreview} from "./serve_research_workspace.mjs";
import {records} from "../research.mjs";
import {WORKSPACE_ROUTES} from "./research_workspace_projection.mjs";
const binary=(process.env.CHROME_BIN?[process.env.CHROME_BIN]:["/usr/bin/google-chrome","/usr/bin/google-chrome-stable","/usr/bin/chromium","/usr/bin/chromium-browser"]).find(existsSync);
assert.ok(binary,"Installed browser required; no download fallback.");
const {server,origin}=await startPreview(0),temp=await mkdtemp(join(tmpdir(),"wam-research-browser-"));
let chrome,session,counter=0,buffer=Buffer.alloc(0),checks=0;
const pending=new Map(),errors=[],external=[];
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
function check(label,ok){assert.ok(ok,label);checks++;console.log("PASS browser: "+label);}
function fail(error){for(const p of pending.values()){clearTimeout(p.timer);p.reject(error);}pending.clear();}
function call(method,params={},sid=session){return new Promise((resolve,reject)=>{
  const id=++counter,m={id,method,params};if(sid)m.sessionId=sid;
  const timer=setTimeout(()=>{pending.delete(id);reject(Error("CDP timeout: "+method));},12000);
  pending.set(id,{resolve,reject,timer});chrome.stdio[3].write(JSON.stringify(m)+"\0",err=>{if(err){clearTimeout(timer);pending.delete(id);reject(err);}});
});}
async function value(expression){const r=await call("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error("Browser evaluation: "+expression);return r.result.value;}
async function wait(expr){for(let i=0;i<100;i++){if(await value(expr))return;await sleep(60);}throw Error("Browser condition timeout: "+expr);}
async function go(path,interactive=false){const nav=await call("Page.navigate",{url:origin+path});assert.ok(!nav.errorText,nav.errorText);await wait("location.pathname==="+JSON.stringify(path)+" && document.readyState==='complete'"+(interactive?" && document.documentElement.dataset.workspaceReady==='true'":""));}
async function change(id,v){await value("(()=>{const e=document.getElementById("+JSON.stringify(id)+");e.value="+JSON.stringify(String(v))+";e.dispatchEvent(new Event('change',{bubbles:true}));return true;})()");}
async function viewport(w,h){await call("Emulation.setDeviceMetricsOverride",{width:w,height:h,deviceScaleFactor:1,mobile:w<600});}
try{
  chrome=spawn(binary,["--headless=new","--no-sandbox","--disable-dev-shm-usage","--disable-background-networking","--disable-component-update","--disable-sync","--disable-extensions","--no-first-run","--no-default-browser-check","--metrics-recording-only","--no-proxy-server","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost","--user-data-dir="+temp,"--remote-debugging-pipe","about:blank"],{stdio:["ignore","ignore","pipe","pipe","pipe"]});
  chrome.stderr.resume();chrome.on("error",fail);chrome.on("exit",()=>fail(Error("Browser exited")));
  chrome.stdio[4].on("data",chunk=>{buffer=Buffer.concat([buffer,chunk]);let i;while((i=buffer.indexOf(0))>=0){const raw=buffer.subarray(0,i).toString();buffer=buffer.subarray(i+1);if(!raw)continue;const m=JSON.parse(raw);
    if(m.id&&pending.has(m.id)){const p=pending.get(m.id);pending.delete(m.id);clearTimeout(p.timer);m.error?p.reject(Error(m.error.message)):p.resolve(m.result??{});}
    else if(m.method==="Fetch.requestPaused"){const allow=m.params.request.url.startsWith(origin+"/");if(!allow)external.push(m.params.request.url);call(allow?"Fetch.continueRequest":"Fetch.failRequest",allow?{requestId:m.params.requestId}:{requestId:m.params.requestId,errorReason:"BlockedByClient"},m.sessionId).catch(e=>errors.push(e.message));}
    else if(m.method==="Runtime.exceptionThrown")errors.push(m.params.exceptionDetails.text);
    else if(m.method==="Network.requestWillBeSent"){const u=m.params.request.url;if(!u.startsWith(origin+"/")&&!u.startsWith("data:")&&!u.startsWith("about:"))external.push(u);}
  }});
  const ver=await call("Browser.getVersion",{},null);console.log("Browser engine: "+ver.product);
  const target=await call("Target.createTarget",{url:"about:blank"},null);session=(await call("Target.attachToTarget",{targetId:target.targetId,flatten:true},null)).sessionId;
  await call("Page.enable");await call("Runtime.enable");await call("Network.enable");await call("Fetch.enable",{patterns:[{urlPattern:"http://*"},{urlPattern:"https://*"}]});
  const routes=[...WORKSPACE_ROUTES,"/research/",...records.map(r=>r.route)];
  const active=p=>["/workspace/benchmarks/","/workspace/resources/","/workspace/precision/","/workspace/evidence/"].includes(p);
  for(const [w,h] of [[1440,900],[390,844],[320,720]]){
    await viewport(w,h);
    for(const p of routes){await go(p,active(p));const detail=await value("({scroll:document.documentElement.scrollWidth,width:innerWidth,h1:document.querySelectorAll('h1').length,robots:document.querySelector('meta[name=robots]').content})");assert.ok(detail.scroll<=detail.width+1,p+" overflow "+w+" "+JSON.stringify(detail));assert.equal(detail.h1,1);assert.equal(detail.robots,"noindex,nofollow");}
    check("25 local routes reflow at "+w+"×"+h,true);
  }
  await viewport(1440,900);await go("/");
  await value("document.querySelector('main a[href=\"/workspace/\"]').click()");await wait("location.pathname==='/workspace/' && document.readyState==='complete'");
  check("entry navigation reaches workspace",await value("document.querySelector('h1').textContent==='Research workspace'"));
  await go("/workspace/benchmarks/",true);
  check("default paired PEU comparison",await value("document.getElementById('compare-result').dataset.status==='comparable' && document.getElementById('compare-result').textContent.includes('0.044451')"));
  await change("compare-right","peu-b1");check("missing control refused",await value("document.getElementById('compare-result').dataset.status==='blocked'"));
  await change("compare-right","dfp-push-A-001-DNK");check("cross-cohort/metric refused",await value("document.getElementById('compare-result').dataset.status==='blocked'"));
  await change("compare-left","dfp-push-A-001-DNK");await change("compare-right","dfp-push-A-001-DFP");await change("compare-metric","cpu");
  check("paired engineering CPU comparison",await value("document.getElementById('compare-result').dataset.status==='comparable' && document.getElementById('compare-result').textContent.includes('6.606')"));
  await change("compare-right","dfp-pr-A-001-DFP");check("cross-run timing refused",await value("document.getElementById('compare-result').dataset.status==='blocked'"));
  await go("/workspace/resources/",true);
  check("AMD initial budget and reserve",await value("document.getElementById('budget-a').textContent==='1691.2' && document.getElementById('slack-a').textContent.includes('71.2')"));
  await change("budget-host","intel");await change("budget-trials",1);await change("budget-reserve",0);
  check("interactive budget source and values",await value("document.getElementById('budget-a').textContent==='631.9' && document.getElementById('budget-cap').textContent==='1800.0' && document.querySelector('#budget-source a').href.includes('145295829624')"));
  await go("/workspace/precision/",true);
  check("default balanced strict count shortage",await value("document.getElementById('alloc-result').textContent.includes('68 groups')"));
  await change("alloc-groups",36);await change("alloc-shifted",40);
  check("count sensitivity is not allocation",await value("document.getElementById('alloc-result').textContent.includes('2 groups') && document.getElementById('alloc-result').textContent.includes('Not an allocation approval')"));
  await go("/workspace/evidence/");
  check("exact source navigation present",await value("document.querySelector('a[href=\"/research/p-001/v0.2.0/\"]')!==null && document.body.textContent.includes('442b56c772787ffba4cf62a89f2b909a1e47ad1e')"));
  await go("/workspace/benchmarks/",true);
  check("comparable chart and exact provenance",await value("!document.getElementById('compare-figure').hidden && document.getElementById('compare-left-value').textContent.includes('0.268449') && document.querySelector('#compare-left-source a[href^=\"/workspace/evidence/#source-\"]')!==null"));
  await change("compare-preset","dfp-pr-B0");
  check("guided cohort and metric selection",await value("document.getElementById('compare-left').value==='dfp-pr-B0-DNK' && document.getElementById('compare-right').value==='dfp-pr-B0-DFP' && document.getElementById('compare-metric').value==='cpu' && location.hash==='#compare/dfp-pr-B0-DNK/dfp-pr-B0-DFP/cpu'"));
  await value("document.getElementById('compare-swap').click()");
  check("swap preserves same cohort and reverses delta",await value("document.getElementById('compare-result').textContent.includes('-0.743170') && document.getElementById('compare-left').value==='dfp-pr-B0-DFP'"));
  await value("document.querySelector('#compare-left-source a[href^=\"/workspace/evidence/\"]').click()");await wait("location.pathname==='/workspace/evidence/' && location.hash==='#source-145200546019' && document.readyState==='complete'");
  check("comparison jumps to exact source row",await value("document.querySelector('tr:target')?.id==='source-145200546019'"));
  await value("history.back()");await wait("location.pathname==='/workspace/benchmarks/' && document.getElementById('compare-left')?.value==='dfp-pr-B0-DFP' && !document.getElementById('compare-figure').hidden");
  check("Back restores exact comparison fragment",await value("location.hash==='#compare/dfp-pr-B0-DFP/dfp-pr-B0-DNK/cpu' && document.getElementById('compare-result').dataset.status==='comparable'"));
  await value("location.hash='#compare/not-found/peu-direct/utility'");await wait("document.getElementById('compare-result').dataset.status==='blocked'");
  check("malformed fragment never displays stale plot",await value("document.getElementById('compare-figure').hidden && document.getElementById('compare-provenance').hidden"));
  await value("document.getElementById('compare-reset').click()");check("reset restores default paired comparison",await value("document.getElementById('compare-left').value==='peu-pooled' && !document.getElementById('compare-figure').hidden"));
  await change("compare-right","peu-b2");check("missing selection clears chart and values",await value("document.getElementById('compare-figure').hidden && document.getElementById('compare-right-value').textContent==='' && document.getElementById('compare-result').dataset.status==='blocked'"));
  await go("/workspace/resources/",true);await change("budget-host","intel");await change("budget-trials",3);await change("budget-reserve",20);
  check("all budget rows update with same host and reserve",await value("document.querySelector('#budget-row-3[aria-current=true]').cells[1].textContent==='1869.4' && document.getElementById('budget-row-5').cells[1].textContent==='3106.9' && document.querySelectorAll('tr[aria-current=true]').length===1 && document.querySelector('#budget-source a[href^=\"/workspace/evidence/\"]').hash==='#source-145295829624'"));
  await go("/workspace/evidence/",true);
  await value("(()=>{const e=document.getElementById('doc-search');e.value='APR-001';e.dispatchEvent(new Event('input',{bubbles:true}));})()");
  check("exact document search",await value("document.getElementById('doc-count').textContent==='1 of 26 records' && !document.getElementById('doc-APR-001-v0.1.0').hidden"));
  await change("doc-scope","local");check("search and scope empty state",await value("document.getElementById('doc-count').textContent==='0 of 26 records' && !document.getElementById('doc-empty').hidden"));
  await value("location.hash='#doc-P-001-v0.2.0'");await wait("document.getElementById('doc-count').textContent==='26 of 26 records'");
  check("exact deep link reveals a filtered source",await value("!document.getElementById('doc-P-001-v0.2.0').hidden && document.getElementById('doc-scope').value==='all'"));
  await value("document.querySelector('#doc-P-001-v0\\.2\\.0 a[href=\"/research/p-001/v0.2.0/\"]')?.click()").catch(()=>{});
  // The actual ID contains dots; getElementById avoids CSS escaping ambiguity.
  if(await value("location.pathname==='/workspace/evidence/'"))await value("document.getElementById('doc-P-001-v0.2.0').querySelector('a').click()");
  await wait("location.pathname==='/research/p-001/v0.2.0/' && document.readyState==='complete'");
  check("version detail retains local evidence return link",await value("document.querySelector('a[href=\"/workspace/evidence/#doc-P-001-v0.2.0\"]')!==null"));
  await value("document.querySelector('a[href=\"/workspace/evidence/#doc-P-001-v0.2.0\"]').click()");await wait("location.pathname==='/workspace/evidence/' && location.hash==='#doc-P-001-v0.2.0' && document.readyState==='complete'");
  check("evidence-document-evidence round trip",await value("document.getElementById('doc-P-001-v0.2.0')!==null"));
  await viewport(390,844);
  await go("/workspace/benchmarks/",true);await value("document.getElementById('compare-preset').focus()");
  check("mobile keyboard focus reaches comparison control",await value("document.activeElement.id==='compare-preset' && document.documentElement.scrollWidth<=innerWidth+1"));
  await go("/workspace/evidence/",true);await value("document.getElementById('doc-search').focus()");
  check("mobile keyboard focus reaches document filter",await value("document.activeElement.id==='doc-search' && document.documentElement.scrollWidth<=innerWidth+1"));
  await call("Emulation.setScriptExecutionDisabled",{value:true});await go("/workspace/benchmarks/");
  check("no-JS fallback retains historical tables and no false plot",await value("document.querySelectorAll('table').length>=2 && document.getElementById('compare-figure').hidden && document.body.textContent.includes('0/5 prospective screens')"));
  await call("Emulation.setScriptExecutionDisabled",{value:false});
  check("no external page requests",external.length===0);check("no browser runtime exceptions",errors.length===0);
  console.log("PASS WORKSPACE_BROWSER "+checks+" checks; no live service, no scientific operation.");
}finally{
  if(chrome){if(chrome.exitCode===null){chrome.kill("SIGTERM");await Promise.race([new Promise(ok=>chrome.once("exit",ok)),sleep(2000)]);if(chrome.exitCode===null)chrome.kill("SIGKILL");}}
  await new Promise(ok=>server.close(ok));await rm(temp,{recursive:true,force:true,maxRetries:3});
}
