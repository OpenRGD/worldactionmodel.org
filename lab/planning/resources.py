"""Count-only feasibility; does not allocate data or run inference."""
from math import ceil
def design_options(inventory):
    remaining=inventory["remaining_upper_bound"];dev=inventory["remaining_development_upper_bound"]
    options=[]
    for name,counts in (("small",(12,12,6,6)),("balanced",(12,18,12,24)),("expanded",(12,30,12,30))):
        n=sum(counts)
        options.append({"name":name,"phase_families":dict(zip(("train","selection","calibration","assessment"),counts)),"development_groups":n,"snapshots":n*2,"branch_rows":n*2*27*4,"fits_count_only_development_pool":n<=dev,"remaining_after_hypothetical_exposure":remaining-n,"all_fresh_240_count_slack":remaining-n-240,"assigned":False})
    return {"options":options,"max_new_development_if_all_240_fresh":max(0,remaining-240),"original_iid_available_upper":inventory["remaining_original_split"]["iid"],"original_shifted_available_upper":inventory["remaining_original_split"]["shifted"],"not_allocation":True}
def volume(shifted=40):
    if shifted not in (40,80,120):raise ValueError("planning scenario")
    counts={"train":120,"validation":40,"iid":40,"shifted":shifted}
    snaps={k:v*20 for k,v in counts.items()}
    branches={k:v*27*(32 if k in ("train","validation") else 128) for k,v in snaps.items()}
    rows=sum(branches.values())
    return {"families":sum(counts.values()),"snapshots":sum(snaps.values()),"branch_rows":branches,"total_branch_rows":rows,"optional_equal_draw_oracle_selection_extra":branches["iid"]+branches["shifted"],"illustrative_storage_bytes":{str(n):rows*n for n in (64,128,256)}}
def report(inv):
    v=volume();train=v["branch_rows"]["train"];armseeds=4*5
    decisions={"selection_max_five_trials":14*20*armseeds*5,"calibration":14*20*armseeds,"assessment":12*20*armseeds,"iid_shifted":80*20*armseeds,"selected_warmups":100*armseeds}
    calls=sum(decisions.values())
    return {"kind":"count_only_resource_planning","design":design_options(inv),"volume_scenarios":[volume(n) for n in (40,80,120)],"train_scale_vs_PEU":train//2592,"one_trial_seed_row_updates":{"A_transition":5*3*3*4*train,"B0_core":5*4*train,"common_risk":5*8*train},"dense_numeric_feature_bytes_lower_bound":{"A":train*3*108*8,"B0":train*99*8,"risk":train*118*8},"linear_work_stress_seconds_not_prediction":{"A":[13.8*train/2592,14.2*train/2592],"B0":[2.1*train/2592,2.2*train/2592]},"decision_schedule":decisions,"decision_calls":calls,"nominal_100ms_serial_decision_seconds":calls*.1,"illustrative_fresh_cold_40ms_seconds":calls*.04,"fresh_example_artifact_bytes":calls*256*1024,"resident_example_artifact_bytes":armseeds*256*1024,"example_response_bytes":calls*128*1024,"all_main_arm_seed_training_cap_cpu_seconds":2*5*1800,"all_four_arm_seed_training_cap_cpu_seconds":armseeds*1800,"fixture_envelope_bytes":2*1024**2,"study_artifact_cap_bytes":256*1024**2,"inference_rss_cap_bytes":512*1024**2,"full_scale_qualified":False}
