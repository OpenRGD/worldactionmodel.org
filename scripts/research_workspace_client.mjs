// Browser-side read-only presentation arithmetic. No fetch, storage, writes or execution.
import {ROWS,METRICS,HOSTS,comparable,budgetProjection,allocationProjection,sourceAnchor,comparisonFragment,parseComparisonFragment,COMPARE_PRESETS,chartDomain,documentMatches} from "./workspace-projection.mjs";
const $=id=>document.getElementById(id);
const fmt=(x,n=1)=>x.toFixed(n);
function on(ids,fn){for(const id of ids)$(id).addEventListener("change",fn);fn();}
function anchor(href,text){const a=document.createElement("a");a.href=href;a.textContent=text;if(href.startsWith("https:"))a.rel="noreferrer";return a;}
function sourceLinks(container,source){
  container.replaceChildren(anchor(source.url,source.record+" · run "+source.run+" / job "+source.job),document.createTextNode(" · "),anchor("/workspace/evidence/#"+sourceAnchor(source),"View evidence"));
}
if($("compare-result")){
  const defaults=COMPARE_PRESETS[0],left=$("compare-left"),right=$("compare-right"),metric=$("compare-metric"),preset=$("compare-preset"),out=$("compare-result"),figure=$("compare-figure"),provenance=$("compare-provenance");
  const selection=()=>({left:left.value,right:right.value,metric:metric.value});
  function set(x){left.value=x.left;right.value=x.right;metric.value=x.metric;}
  function setPreset(){const x=selection();preset.value=COMPARE_PRESETS.find(p=>p.left===x.left&&p.right===x.right&&p.metric===x.metric)?.id??"custom";}
  function context(key,row){
    const dl=$("compare-"+key+"-context"),source=$("compare-"+key+"-source");
    dl.replaceChildren();source.replaceChildren();
    for(const [name,v] of [["Observation",row?.label],["Availability",row?.state],["Evidence class",row?.class],["Phase",row?.phase],["Cohort",row?.cohort],["World / evaluator",row?.world],["Fixture manifest",row?.fixture],["Seed scope",row?.seeds],["Denominator",row?.state==="observed"?row.denominator:null],["Valid / expected",row?.valid==null?null:row.valid+" / "+row.attempts],["Failures",row?.failures],["Abstentions",row?.abstentions],["Host",row?.host],["Limit",row?.scope]]){
      const dt=document.createElement("dt"),dd=document.createElement("dd");dt.textContent=name;dd.textContent=v??"Not available";dl.append(dt,dd);
    }
    if(row?.state==="observed")sourceLinks(source,row.source);
    else source.textContent="No comparable observation for this control; no result source asserted.";
  }
  function hidePlot(){figure.hidden=true;$("compare-left-value").textContent="";$("compare-right-value").textContent="";$("compare-plot-desc").textContent="";for(const key of ["left","right"]){$("compare-bar-"+key).setAttribute("width","0");}}
  function draw(a,b,key){
    const av=a.values[key],bv=b.values[key],[min,max]=chartDomain(key,av,bv),x=v=>30+300*(v-min)/(max-min),zero=x(0);
    const unit=key==="collision"||key==="coverage"?"%":METRICS[key].unit;
    const label=v=>fmt(v,key==="utility"||key==="brier"||key==="concordance"?6:3)+" "+unit;
    $("compare-left-label").textContent=a.label;$("compare-right-label").textContent=b.label;
    $("compare-left-value").textContent=label(av);$("compare-right-value").textContent=label(bv);
    $("compare-chart-title").textContent=METRICS[key].label+" · common scale";
    $("compare-plot-title").textContent=METRICS[key].label;
    $("compare-plot-desc").textContent=a.label+": "+label(av)+"; "+b.label+": "+label(bv)+". Shared axis from "+min+" to "+max+".";
    $("compare-min").textContent=String(min);$("compare-max").textContent=String(Number(max.toFixed(3)));
    $("compare-zero").setAttribute("x1",String(zero));$("compare-zero").setAttribute("x2",String(zero));
    for(const [k,v] of [["left",av],["right",bv]]){const rect=$("compare-bar-"+k);rect.setAttribute("x",String(Math.min(x(v),zero)));rect.setAttribute("width",String(Math.abs(x(v)-zero)));}
    figure.hidden=false;
  }
  function render(){
    const a=ROWS.find(r=>r.id===left.value),b=ROWS.find(r=>r.id===right.value),key=metric.value,c=comparable(a,b,key);
    setPreset();hidePlot();context("left",a);context("right",b);provenance.hidden=false;
    out.dataset.status=c.ok?"comparable":"blocked";
    out.textContent=c.ok?METRICS[key].label+": left − right = "+fmt(c.delta,6)+" "+c.unit+(c.ratio!==null?"; left / right = "+fmt(c.ratio,3)+"×":"")+". Historical comparison only. "+METRICS[key].basis+".":c.reason;
    if(c.ok){try{draw(a,b,key);}catch{out.dataset.status="blocked";out.textContent="Metric domain invalid; no comparative chart.";hidePlot();}}
  }
  function remember(){const x=selection();history.replaceState(null,"",comparisonFragment(x.left,x.right,x.metric));render();}
  function restore(){
    const x=parseComparisonFragment(location.hash);
    if(x===false){hidePlot();provenance.hidden=true;out.dataset.status="blocked";out.textContent="Invalid comparison fragment. Choose a valid pair or Reset; no fallback comparison.";return;}
    set(x??defaults);render();
  }
  for(const node of [left,right,metric])node.addEventListener("change",remember);
  preset.addEventListener("change",()=>{const p=COMPARE_PRESETS.find(v=>v.id===preset.value);if(p){set(p);remember();}else remember();});
  $("compare-swap").addEventListener("click",()=>{const x=selection();set({left:x.right,right:x.left,metric:x.metric});remember();});
  $("compare-reset").addEventListener("click",()=>{set(defaults);remember();});
  window.addEventListener("hashchange",restore);window.addEventListener("pageshow",restore);
  restore();
}
if($("budget-result")){
  on(["budget-host","budget-trials","budget-reserve"],()=>{
    const host=$("budget-host").value,k=Number($("budget-trials").value),reserve=Number($("budget-reserve").value),p=budgetProjection(host,k,reserve);
    $("budget-cap").textContent=fmt(p.cap);$("budget-a").textContent=fmt(p.a);$("budget-b").textContent=fmt(p.b);
    for(const [key,cost,slack] of [["a",p.a,p.slackA],["b",p.b,p.slackB]]){
      const meter=$("meter-"+key);meter.max=p.cap;meter.value=Math.min(p.cap,cost);
      $("slack-"+key).textContent=slack<0?"Exceeds illustrative availability by "+fmt(-slack)+" s":"Conditional margin "+fmt(slack)+" s";
    }
    sourceLinks($("budget-source"),HOSTS[host].source);$("budget-result").dataset.status="conditional";
    for(let i=1;i<=5;i++){const row=$("budget-row-"+i),q=budgetProjection(host,i,reserve);row.setAttribute("aria-current",String(i===k));[q.a,q.slackA,q.b,q.slackB].forEach((n,j)=>{row.cells[j+1].textContent=fmt(n);});}
  });
}
if($("alloc-result")){
  on(["alloc-groups","alloc-shifted","alloc-reuse"],()=>{
    const q=allocationProjection(Number($("alloc-groups").value),Number($("alloc-shifted").value),Number($("alloc-reuse").value));
    const out=$("alloc-result");out.textContent=(q.remaining<0?"Count shortage: "+q.shortage+" groups.":"Optimistic count slack: "+q.remaining+" groups.")+" Not an allocation approval. Independent eligibility and precision remain unqualified.";out.dataset.status="conditional";
  });
}
if($("doc-count")){
  const search=$("doc-search"),scope=$("doc-scope"),rows=[...document.querySelectorAll("tr[data-doc-file]")];
  function filter(){let count=0;for(const row of rows){const show=documentMatches(row.dataset.docFile,row.dataset.docBlob,row.dataset.docScope,search.value,scope.value);row.hidden=!show;if(show)count++;}$("doc-count").textContent=count+" of "+rows.length+" records";$("doc-empty").hidden=count!==0;}
  function reset(){search.value="";scope.value="all";filter();}
  function target(){const id=location.hash.slice(1),row=rows.find(r=>r.id===id);if(row){reset();row.scrollIntoView({block:"center"});}}
  search.addEventListener("input",filter);scope.addEventListener("change",filter);$("doc-reset").addEventListener("click",reset);window.addEventListener("hashchange",target);filter();target();
}
document.documentElement.dataset.workspaceReady="true";
