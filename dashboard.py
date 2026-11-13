"""FreshWise visual interface. Calls the original, unchanged Agent engine.
Run: python -m streamlit run dashboard.py
"""
from pathlib import Path
import json
import pandas as pd
import streamlit as st
from agent.core import read_inventory, run_agent, read_policy
from agent.batch import run_portfolio

ROOT = Path(__file__).resolve().parent
FROZEN_DATE = '2026-11-01'
st.set_page_config(page_title='FreshWise | Markdown Decision Advisor', page_icon='🥬', layout='wide')
st.markdown('''<style>
.block-container {padding-top: 1.5rem; max-width: 1200px;}
[data-testid="stMetricValue"] {font-size:1.75rem;}
</style>''', unsafe_allow_html=True)
st.title('🥬 FreshWise · Food Waste Reduction Advisor')
st.caption('Agentic markdown decision support  |  20 synthetic stores · 30 products · 603 inventory lots')
st.warning('**DEMO ONLY · ENTIRELY SYNTHETIC DATA.** Results are modeled expectations, not observed sales. No price changes or external actions are performed.', icon='ℹ️')

inv = pd.DataFrame(read_inventory())
lot_ids = inv['lot_id'].tolist()
policy = read_policy()
tab1, tab2, tab3, tab4 = st.tabs(['🎯 Single-lot decision', '📊 Store portfolio', '🔧 Agent workflow', '📚 Data & assumptions'])

with tab1:
    st.subheader('Choose an inventory lot and run the real Agent')
    a,b,c = st.columns([2.6,1.2,1.2])
    with a:
        selected = st.selectbox('Inventory lot', lot_ids, index=lot_ids.index('STRAW-001') if 'STRAW-001' in lot_ids else 0, format_func=lambda lid: f"{lid} · {inv.loc[inv.lot_id==lid,'product'].iloc[0]}")
    with b:
        multiplier = st.number_input('Demand multiplier', min_value=0.0, max_value=10.0, value=1.0, step=0.25)
    with c:
        use_limit = st.checkbox('Max unsold units limit', value=False)
    max_waste = st.number_input('Max expected unsold units', min_value=0.0, value=10.0, step=1.0, disabled=not use_limit) if use_limit else None
    lot = inv[inv.lot_id == selected].iloc[0]
    st.caption(f"Store: {lot['store_id']}  |  Category: {lot['category']}  |  Stock: {lot['quantity']}  |  Days remaining: {lot['days_remaining']}  |  Temperature: {lot['temperature_check']}")
    if st.button('▶ Run Agent & verify recommendation', type='primary'):
        request={'intent':'recommend_markdown','lot_id':selected,'demand_multiplier':float(multiplier)}
        if use_limit: request['max_waste_units']=float(max_waste)
        st.session_state['last_result']=run_agent(request, today=FROZEN_DATE)
        st.session_state['last_input']=request
    r=st.session_state.get('last_result')
    if r:
        st.markdown('#### Decision result')
        if r['status']=='recommendation_pending_approval':
            best=r['recommended_option']
            orig=next((o for o in r['all_options'] if o['discount_rate']==0.0),None)
            v1,v2,v3,v4=st.columns(4)
            v1.metric('Recommended discount', f"{best['discount_rate']:.0%}")
            v2.metric('Expected contribution', f"${best['expected_contribution_usd']:,.2f}",delta=f"${best['expected_contribution_usd']-orig['expected_contribution_usd']:,.2f} vs. no discount" if orig else None)
            v3.metric('Expected unsold',f"{best['expected_unsold']:,.2f} units",delta=f"{best['expected_unsold']-orig['expected_unsold']:+,.2f} vs. baseline" if orig else None,delta_color='inverse')
            v4.metric('Independent verification','PASS' if r['independent_verification']['pass'] else 'FAIL')
            st.info('**Pending human approval:** no live pricing, procurement, supplier communication, or inventory action was executed.')
            options=pd.DataFrame(r['all_options'])
            options['Discount']=options['discount_rate'].map(lambda x:f'{x:.0%}')
            left,right=st.columns(2)
            with left:
                st.markdown('**Expected contribution by markdown**')
                st.bar_chart(options.set_index('Discount')[['expected_contribution_usd']], y_label='USD', color='#168779')
            with right:
                st.markdown('**Expected unsold units by markdown**')
                st.bar_chart(options.set_index('Discount')[['expected_unsold']], y_label='Units', color='#c28c39')
            st.markdown('**All evaluated options**')
            st.dataframe(options[['Discount','selling_price','forecast_demand','expected_sold','expected_unsold','waste_rate','expected_contribution_usd']].rename(columns={'selling_price':'Selling price ($)','forecast_demand':'Forecast demand (units)','expected_sold':'Expected sold (units)','expected_unsold':'Expected unsold (units)','waste_rate':'Waste rate','expected_contribution_usd':'Expected contribution ($)'}),hide_index=True,use_container_width=True)
            st.markdown(f"**Why this recommendation?** Of the {len(options)} policy-eligible price scenarios, a {best['discount_rate']:.0%} markdown has the highest expected contribution among those satisfying the requested constraints. This is a modeled estimate, not a guarantee.")
        else:
            st.error(f"Agent escalated: **{r.get('reason_code','unknown')}** — {r.get('message','Human review required')}")
        st.markdown('#### Actual tool execution trace')
        st.dataframe(pd.DataFrame(r.get('trace',[])),hide_index=True,use_container_width=True)
        with st.expander('Source files, independent verification, and complete JSON'):
            st.json(r)
        st.download_button('Download this Agent execution result (.json)',data=json.dumps(r,indent=2),file_name=f'freshwise_{st.session_state.get("last_input",{}).get("lot_id","result")}.json',mime='application/json')
    else:
        st.info('Click **Run Agent** to see the actual recommendation, comparisons, independent check, and execution trace. The default example is STRAW-001.')

with tab2:
    st.subheader('Portfolio-wide decision overview')
    st.caption('Precomputed outputs from the original Agent batch run. The scope of monetary comparisons is eligible lots only.')
    sp=ROOT/'evidence/portfolio/portfolio_summary.json'
    rp=ROOT/'evidence/portfolio/portfolio_results.csv'
    if sp.exists() and rp.exists():
        summary=json.loads(sp.read_text(encoding='utf-8'))
        results=pd.read_csv(rp)
        store_choices=['All stores']+sorted(results['store_id'].dropna().unique().tolist())
        store=st.selectbox('Filter by store',store_choices)
        subset=results if store=='All stores' else results[results.store_id==store]
        ok=subset[subset.status=='recommendation_pending_approval'].copy()
        escalated=subset[subset.status=='escalated']
        total_baseline=float(ok['baseline_contribution_usd'].sum())
        total_reco=float(ok['recommended_contribution_usd'].sum())
        unsold_baseline=float(ok['baseline_unsold_units'].sum())
        unsold_rec=float(ok['recommended_unsold_units'].sum())
        cs=st.columns(4)
        cs[0].metric('Inventory lots',f'{len(subset):,}')
        cs[1].metric('Recommendations',f'{len(ok):,}')
        cs[2].metric('Escalated for review',f'{len(escalated):,}')
        cs[3].metric('Independent verification failures',f'{summary["independent_verification_failures"]:,}' if store=='All stores' else 'see per-lot trace')
        x,y=st.columns(2)
        with x:
            st.markdown('**Modeled expected contribution ($)**')
            st.bar_chart(pd.DataFrame({'Contribution ($)':[total_baseline,total_reco]},index=['No-discount baseline','Agent recommendation']),color='#168779')
            st.metric('Modeled contribution difference',f'${total_reco-total_baseline:,.2f}')
        with y:
            st.markdown('**Modeled expected unsold units**')
            st.bar_chart(pd.DataFrame({'Unsold (units)':[unsold_baseline,unsold_rec]},index=['No-discount baseline','Agent recommendation']),color='#c28c39')
            st.metric('Modeled change in unsold units',f'{unsold_rec-unsold_baseline:+,.2f}')
        if len(ok):
            st.markdown('**Recommended markdown distribution**')
            dist=ok.assign(discount=ok.recommended_discount.map(lambda d:f'{d:.0%}')).groupby('discount').size().rename('Lots')
            st.bar_chart(dist,color='#168779')
        st.markdown('**Batch-level evidence**')
        st.dataframe(subset,use_container_width=True,hide_index=True)
        st.download_button('Download displayed results CSV', data=subset.to_csv(index=False).encode('utf-8'),file_name='freshwise_portfolio_filtered.csv',mime='text/csv')
        with st.expander('View batch summary JSON'):
            st.json(summary)
        if st.button('Re-run portfolio using current unchanged Agent code'):
            with st.spinner('Running 603-lot verification…'):
                new_summary=run_portfolio(ROOT/'evidence/portfolio',today=FROZEN_DATE)
            st.success(f"Finished: {new_summary['eligible_decisions']} recommendations, {new_summary['independent_verification_failures']} verification failures. Refresh the page to view refreshed files.")
    else:
        st.warning('Portfolio evidence not found. Run: python -m agent.batch --output-dir evidence/portfolio')

with tab3:
    st.subheader('Tool-using Agent architecture')
    st.code('''User Request → Intent Router
  ├─ Unsupported action → Escalate to human (STOP)
  ├─ Explain policy → Retrieve policy + procedure → Answer
  └─ Recommend markdown
       → Retrieve inventory, policy, demand-response
       → Validate inputs & food-safety rules
       → Evaluate 0%, 20%, 40% scenarios (as permitted)
       → Independent Decimal recomputation
       → Select best feasible option / escalate if none
       → Recommendation pending manager approval (STOP)''',language='text')
    diagram=ROOT/'docs/architecture_dashboard.png'
    if diagram.exists(): st.image(str(diagram),caption='Updated architecture: Streamlit dashboard, deterministic Agent, batch analysis and human oversight')
    st.markdown('**What this demonstrates:** Intent-based tool selection, sequenced retrieval and analytics, explicit checking, and human-in-the-loop escalation. The planner is deterministic and not a connected LLM.')

with tab4:
    st.subheader('Synthetic knowledge base and assumptions')
    st.dataframe(pd.DataFrame([
        {'File':'data/inventory.csv','Type':'Structured inventory','Purpose':'Lot identifiers, stock, prices, days remaining, store, temperature check'},
        {'File':'data/demand_response.csv','Type':'Structured scenario response','Purpose':'Demand lift by product and permitted discount'},
        {'File':'data/store_policy.json','Type':'Synthetic operational policy','Purpose':'Discount choices, price floor, snapshot recency and safety constraints'},
        {'File':'data/operating_procedure.md','Type':'Synthetic procedure','Purpose':'Escalation rules, manager review, authorization boundaries'},
    ]),hide_index=True,use_container_width=True)
    st.markdown('**Decision assumptions:** Fixed demonstration date 2026-11-01; deterministic demand lift; continuous expected units; linear contribution rather than accounting net profit; no actual sales/food-safety or financial performance claims.')
    st.markdown('**How to use responsibly:** Store managers must approve pricing decisions. Do not upload sensitive company information or deploy as an autonomous repricing/ordering tool.')
    with st.expander('Store policy used by the engine'): st.json(policy)
