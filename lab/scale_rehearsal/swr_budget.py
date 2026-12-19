"""Count-only conditional whole-budget rehearsal; never an acceptance decision."""
import math
import resources as planning
BUDGET=1800.
def seconds(ns):
    if type(ns) is not int or ns<0:raise ValueError("CPU receipt")
    return ns/1e9
def finite(n):
    if isinstance(n,bool) or not isinstance(n,(int,float)) or not math.isfinite(n) or n<0:raise ValueError("cost")
    return n
def estimate(inv,scale,oof,aux):
    counts=planning.report(inv)["one_trial_seed_row_updates"]
    if scale["slots"]!=2400 or oof["slots"]!=2400 or oof["optimizer_updates"]!=0 or oof["oof_row_step_visits"]!=31104000:raise ValueError("full abstract scale coverage")
    passes={p["kind"]:p for p in scale["passes"]}
    if len(scale["passes"])!=3 or set(passes)!={"transition","direct","risk"} or any(not p["exact"] or p["slots"]!=2400 or p["updates"]!=2073600*(3 if p["kind"]=="transition" else 1) for p in passes.values()):raise ValueError("exact pass coverage")
    def kernel(kind,n,epochs):
        p=passes[kind];den=p["updates"]
        return {"native_updates":seconds(p["scattered"]["cpu_ns"])*n/den,"shuffle":seconds(p["shuffle_cpu_ns"])*n/den,"index_build":seconds(p["index_build_cpu_ns"])*(n/epochs)/den}
    risk=kernel("risk",counts["common_risk"],8)
    input_cost=seconds(aux["historical_preprocess_cpu_ns"])*800
    build=seconds(scale["table_cpu_ns"]["direct"])+seconds(scale["table_cpu_ns"]["risk"])
    compile_cost=seconds(aux["compile_cpu_ns"])
    sel_score=seconds(aux["selection_abstract_cpu_ns"]);cal_math=seconds(aux["calibration_abstract_cpu_ns"])
    if aux["abstract_pairs"]!=241920 or aux["no_scientific_scoring"] is not True:raise ValueError("abstract scoring coverage")
    modes={p["mode"]:p for p in aux["resident"]}
    if len(aux["resident"])!=3 or set(modes)!={"pooled","context","direct"} or any(p["valid"]!=48 or p["scheduled"]!=48 or len(p["session_cpu_ns"])!=2 for p in modes.values()):raise ValueError("resident rehearsal incomplete")
    if aux.get("ledger",{}).get("kernel_parent_limits_applied") is not True or aux["ledger"].get("all_reaped") is not True:raise ValueError("resident kernel limits or reap unverified")
    failure=seconds(aux["failure_cpu_ns"])+seconds(aux["recovery_cpu_ns"])
    report=[]
    for arm,kind,n,epochs,mode_names in (("A-001","transition",counts["A_transition"],4,("pooled","context")),("B0","direct",counts["B0_core"],4,("direct",))):
        core=kernel(kind,n,epochs)
        session=max(seconds(v) for m in mode_names for v in modes[m]["session_cpu_ns"])
        infer=lambda q:math.ceil(q/24)*session
        trial={"core_native":core["native_updates"],"core_shuffle":core["shuffle"],"core_index_build":core["index_build"],"risk_native":risk["native_updates"],"risk_shuffle":risk["shuffle"],"risk_index_build":risk["index_build"],"packed_table_build":build,"input_preprocess_conditional":input_cost,"oof_abstract_traversal":seconds(oof["cpu_ns"]) if arm=="A-001" else 0.,"selection_inference":infer(280),"selection_abstract_processing":sel_score}
        once={"compile":compile_cost,"calibration_inference":infer(280),"calibration_abstract_math":cal_math,"selected_warmup":infer(100)}
        for v in (*trial.values(),*once.values()):finite(v)
        for k in range(1,6):
            total=k*sum(trial.values())+sum(once.values())
            report.append({"arm":arm,"trials":k,"per_trial_cpu_seconds":trial,"once_cpu_seconds":once,"conditional_total_cpu_seconds":total,"slack_cpu_seconds":BUDGET-total,"development_assessment_separate_cpu_seconds":infer(240)+sel_score*(240/280),"with_development_assessment_cpu_seconds":total+infer(240)+sel_score*(240/280),"with_extra_per_trial_warmup_cpu_seconds":total+(k-1)*infer(100),"with_one_tested_timeout_and_recovery_cpu_seconds":total+failure,"numerically_below_cap":total<=BUDGET,"qualified":False})
    return {"kind":"conditional_whole_budget_rehearsal","budget_cpu_seconds_entire_arm_seed":BUDGET,"scenarios":report,"actual_full_scientific_fit":False,"not_runtime_bound":True,"unmeasured":["scientific generator and independent oracle/custody","real full-scale ingestion and novel-family distributions","actual full fit and all-trial/seed schedule","B1/B2 full-size costs","storage and all-copy lifecycle","unmeasured failed fit/restart costs","continuous resident and hard aggregate controls","independent statistical/scientific acceptance"],"freeze_ready":False}
