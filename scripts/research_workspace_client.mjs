// Browser-side read-only presentation arithmetic. No fetch, storage, writes or execution.
import {ROWS,METRICS,HOSTS,comparable,budgetProjection,allocationProjection} from "./workspace-projection.mjs";
const $=id=>document.getElementById(id);
const fmt=(x,n=1)=>x.toFixed(n);
function on(ids,fn){for(const id of ids)$(id).addEventListener("change",fn);fn();}
if($("compare-result")){
  on(["compare-left","compare-right","compare-metric"],()=>{
    const a=ROWS.find(r=>r.id===$("compare-left").value),b=ROWS.find(r=>r.id===$("compare-right").value),metric=$("compare-metric").value;
    const c=comparable(a,b,metric),out=$("compare-result");
    out.dataset.status=c.ok?"comparable":"blocked";
    out.textContent=c.ok?METRICS[metric].label+": left − right = "+fmt(c.delta,6)+" "+c.unit+(c.ratio!==null?"; left / right = "+fmt(c.ratio,3)+"×":"")+". Historical comparison only. "+METRICS[metric].basis+".":c.reason;
  });
}
if($("budget-result")){
  on(["budget-host","budget-trials","budget-reserve"],()=>{
    const host=$("budget-host").value,p=budgetProjection(host,Number($("budget-trials").value),Number($("budget-reserve").value));
    $("budget-cap").textContent=fmt(p.cap);$("budget-a").textContent=fmt(p.a);$("budget-b").textContent=fmt(p.b);
    for(const [key,cost,slack] of [["a",p.a,p.slackA],["b",p.b,p.slackB]]){
      const meter=$("meter-"+key);meter.max=p.cap;meter.value=Math.min(p.cap,cost);
      $("slack-"+key).textContent=slack<0?"Exceeds illustrative availability by "+fmt(-slack)+" s":"Conditional margin "+fmt(slack)+" s";
    }
    const a=document.createElement("a"),s=HOSTS[host].source;a.href=s.url;a.rel="noreferrer";a.textContent=s.record+" · run "+s.run+" / job "+s.job;
    $("budget-source").replaceChildren(a);
    $("budget-result").dataset.status="conditional";
  });
}
if($("alloc-result")){
  on(["alloc-groups","alloc-shifted","alloc-reuse"],()=>{
    const q=allocationProjection(Number($("alloc-groups").value),Number($("alloc-shifted").value),Number($("alloc-reuse").value));
    const out=$("alloc-result");out.textContent=(q.remaining<0?"Count shortage: "+q.shortage+" groups.":"Optimistic count slack: "+q.remaining+" groups.")+" Not an allocation approval. Independent eligibility and precision remain unqualified.";out.dataset.status="conditional";
  });
}
document.documentElement.dataset.workspaceReady="true";
