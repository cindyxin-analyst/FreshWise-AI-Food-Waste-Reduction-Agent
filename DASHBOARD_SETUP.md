# FreshWise Dashboard quick start

## Windows / VS Code

Open the **Food_Waste_Agent** folder. In PowerShell:

```powershell
python --version
python -m pip install -r requirements-dashboard.txt
python -m streamlit run dashboard.py
```

Navigate to http://localhost:8501. The dashboard file is located at `Food_Waste_Agent/dashboard.py`, not in `agent/` or `docs/`.

## Use

1. **Single-lot decision:** choose `STRAW-001`, demand multiplier 1.0, click **Run Agent & verify recommendation**. The underlying `run_agent()` returns a 20% recommendation.
2. Change demand multiplier to 2.0, run again. Recommendation changes to 0%.
3. Reset demand multiplier to 1.0, enable max unsold limit and enter 5 units. The Agent escalates the infeasible constraint.
4. **Store portfolio:** inspect precomputed 603-lot results, filter by store, optionally click **Re-run portfolio**. This invokes the original Python batch function and overwrites local evidence files.
5. **Agent workflow:** view tool sequence and diagram. **Data & assumptions:** inspect knowledge sources and policy.

## How dashboard calls the unchanged Agent

- `from agent.core import read_inventory, read_policy, run_agent`
- `from agent.batch import run_portfolio`
- No external API keys; all data are synthetic; no automatic pricing action.

## Reproducibility / risks

Frozen clock 2026-11-01 is only for reproducing the midterm tests. Calculations are deterministic but demand lift is synthetic and not validated against actual sales. Human approval and food safety checks are required for any practical use.

## Test in the same project root

```powershell
python -m unittest discover -s tests -v
python -m tests.run_evaluation
python -m agent.batch --output-dir evidence/portfolio
```

If `streamlit` is not found: `python -m pip install -r requirements-dashboard.txt`. If the browser does not launch, use `http://localhost:8501`. If 8501 is occupied, add `--server.port 8502`.
