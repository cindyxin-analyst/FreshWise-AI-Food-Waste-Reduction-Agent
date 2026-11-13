"""Batch tool using the exact same agent workflow for every inventory lot."""
from __future__ import annotations
import argparse,csv,json
from collections import Counter
from pathlib import Path
from .core import read_inventory,run_agent

def run_portfolio(output_dir: Path, today: str="2026-11-01") -> dict:
    output_dir.mkdir(parents=True,exist_ok=True)
    rows=[];statuses=Counter();failure_codes=Counter();verification_failures=0; baseline_contrib=0.; best_contrib=0.; baseline_unsold=0.; best_unsold=0.; positive_delta_count=0
    for lot in read_inventory():
        result=run_agent({"intent":"recommend_markdown","lot_id":lot["lot_id"]},today=today)
        statuses[result["status"]]+=1
        if result["status"]=="recommendation_pending_approval":
            if not result["independent_verification"]["pass"]:
                verification_failures+=1
            best=result["recommended_option"]
            options=result["all_options"]
            baseline=next(x for x in options if x["discount_rate"]==0.0)
            diff=best["expected_contribution_usd"]-baseline["expected_contribution_usd"]
            baseline_contrib+=baseline["expected_contribution_usd"]
            best_contrib+=best["expected_contribution_usd"]
            baseline_unsold+=baseline["expected_unsold"]
            best_unsold+=best["expected_unsold"]
            positive_delta_count+=diff>0.0001
            rows.append({"lot_id":lot["lot_id"],"store_id":lot.get("store_id",""),"product":lot["product"],"category":lot.get("category",""),"status":result["status"],"reason_code":"","recommended_discount":best["discount_rate"],"recommended_contribution_usd":best["expected_contribution_usd"],"baseline_contribution_usd":baseline["expected_contribution_usd"],"improvement_usd":round(diff,4),"baseline_unsold_units":baseline["expected_unsold"],"recommended_unsold_units":best["expected_unsold"],"verification_pass":result["independent_verification"]["pass"]})
        else:
            code=result.get("reason_code","unknown")
            failure_codes[code]+=1
            rows.append({"lot_id":lot["lot_id"],"store_id":lot.get("store_id",""),"product":lot["product"],"category":lot.get("category",""),"status":result["status"],"reason_code":code,"recommended_discount":"","recommended_contribution_usd":"","baseline_contribution_usd":"","improvement_usd":"","baseline_unsold_units":"","recommended_unsold_units":"","verification_pass":""})
    path=output_dir/'portfolio_results.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    summary={"frozen_date":today,"data_provenance":"ENTIRELY SYNTHETIC - scenario analysis only","inventory_rows":len(rows),"store_count":len({r.get("store_id","") for r in read_inventory()}),"unique_products":len({r["product"] for r in read_inventory()}),"statuses":dict(statuses),"escalation_reasons":dict(failure_codes),"independent_verification_failures":verification_failures,"eligible_decisions":statuses["recommendation_pending_approval"],"recommendations_better_than_no_discount":positive_delta_count,"baseline_expected_contribution_usd":round(baseline_contrib,2),"recommended_expected_contribution_usd":round(best_contrib,2),"modeled_contribution_difference_usd":round(best_contrib-baseline_contrib,2),"baseline_expected_unsold_units":round(baseline_unsold,2),"recommended_expected_unsold_units":round(best_unsold,2),"modeled_unsold_difference_units":round(best_unsold-baseline_unsold,2),"comparison_scope":"Only lots passing policy/food-safety checks and having a recommendation; no real-world measured savings"}
    (output_dir/'portfolio_summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    if verification_failures: raise RuntimeError(f"Independent verification failed for {verification_failures} lot(s)")
    return summary

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-dir',default='evidence/portfolio');parser.add_argument('--today',default='2026-11-01');a=parser.parse_args();print(json.dumps(run_portfolio(Path(a.output_dir),today=a.today),indent=2))
if __name__=='__main__':main()
