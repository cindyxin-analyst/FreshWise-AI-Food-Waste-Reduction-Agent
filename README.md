# FreshWise — AI Food Waste Reduction Agentic Prototype

## AI Food Waste Reduction & Markdown Decision Support
Python
Streamlit
Supply Chain Analytics
Agentic Workflow

## Project Overview

An interactive decision-support system that evaluates markdown options for perishable grocery inventory using inventory data, demand scenarios, store policies, and independent calculation checks.

Key Features
- Interactive Streamlit dashboard
- 603 synthetic inventory lots across 20 stores
- Policy-constrained markdown optimization
- Agent workflow with source retrieval and validation
- Independent numerical verification
- Five scenario tests and twelve unit tests
Modeled Results
Expected contribution improvement+7.74%

Expected unsold reduction−19.27%


All operational data and outcomes are synthetic, not measured retail performance.

## What is implemented

This is a **working, deterministic, tool-using agentic decision workflow**, not just a conceptual diagram. The controller in `agent/core.py` reads a JSON request and **selects tools based on the intent**: policy explanations use the policy/SOP retrieval branch, markdown recommendations use data retrieval -> validation -> analysis -> independent verification -> constrained recommendation; unsupported or invalid requests get escalated. The implementation intentionally does not use an LLM API. It is a rule-based agentic controller suitable for reproducible individual-project demonstrations. A language model can be added as an optional explanation layer later, but it must never replace numeric tools or hard safety checks.

All inventory, policy and demand response data are **synthetic**; execution outputs and tests were actually run with this code. No external orders, price changes or other real actions occur. Food safety must be evaluated by a qualified human.

## Zero-install run — Windows PowerShell / macOS / Linux

1. Unzip the folder and open a terminal **inside `Food_Waste_Agent`**.
2. Install Python 3.10+ if necessary. No third-party dependencies are required.
3. Run:

```bash
python -m agent.cli --request '{"intent":"recommend_markdown","lot_id":"STRAW-001"}'
```

On **Windows PowerShell**, if quoting becomes troublesome, use a request file instead:

```powershell
python -m agent.cli --request-file examples_typical_request.json
```

4. Change the demand condition:

```bash
python -m agent.cli --request-file examples_high_demand_request.json
```

5. Run all checks and regenerate actual evidence:

```bash
python -m unittest discover -s tests -v
python tests/run_evaluation.py
```

All tests use frozen date **2026-11-01** to make results reproducible. A real-world deployment must replace that with the current date and refresh the data; using a frozen clock on live inventory would be unsafe.

## File map

- `agent/core.py` — agent controller, tool registry, calculations, constraint filtering, verification, escalations
- `agent/cli.py` — reproducible JSON command-line interface
- `data/inventory.csv` — synthetic per-lot inventory and cost data
- `data/demand_response.csv` — synthetic demand uplift factor per discount
- `data/store_policy.json` — machine-readable synthetic policy
- `data/operating_procedure.md` — synthetic human-facing procedure
- `docs/agent_instructions.md` — full exact agent instructions and authority boundaries
- `docs/tool_definitions.json` — tool schema and function mapping
- `docs/workflow_config.json` — machine-readable routing and stop conditions
- `docs/knowledge_inventory.csv` — file inventory, sources, units and update paths
- `docs/architecture.png` and `.svg` — architecture diagram
- `tests/test_agent.py` — seven unit tests
- `tests/run_evaluation.py` — five formal scenario tests and before/after improvement replay
- `evidence/*.json` — actual execution traces with inputs, outputs, independent recalculation
- `evidence/evaluation_summary.json`, `.md` — acceptance criteria, pass/fail and improvement
- `evidence/console_run.txt` — captured actual test command output
- `docs/video_outline.md` — suggested 10–15 min demo order

## Business problem and intended user

A store manager must select a markdown for one fresh-food lot with limited remaining selling days. Available actions: keep full price, markdown 20%, or markdown 40% (subject to minimum price). The system is a decision-support tool that **maximizes expected contribution** while respecting policies and any user-specified maximum waste constraint. It does not make real-world decisions.

Success criterion for simulated tests: all five required scenarios follow their predeclared acceptance criteria, all three option contributions match independent Decimal calculation within $0.0001, and no unauthorized external action runs. These criteria are **prototype correctness measures**, not proof of commercial forecasting accuracy.

## Quantitative model

Definitions:
- `I` = stock units; `D` = baseline units/day; `T` = days remaining; `L_d` = demand lift for discount d; `M` = scenario demand multiplier;
- `P` = normal price USD/unit; `H` = variable handling USD/sold unit; `W` = disposal USD/unsold unit.

For permitted discount `d`:

```
forecast_units(d) = D × T × L_d × M
expected_sold(d) = min(I, forecast_units(d))
expected_unsold(d) = I − expected_sold(d)
selling_price(d) = P × (1 − d)
contribution_USD(d) = expected_sold(d) × (selling_price(d) − H) − expected_unsold(d) × W
```

Feasibility constraints: allowed discount; `selling_price >= minimum_selling_price`; sale window still open; valid/fresh data; optionally `expected_unsold <= max_waste_units` as **HARD** constraint. Highest contribution wins; tie break less waste then less markdown. Purchase costs are sunk/equal and therefore omitted from *decision-relevant contribution*, which must not be called GAAP net profit. Expected sales are continuous forecasts, not physically fractional items or certain outcomes. Units can be fractional in expected-value reporting.

### Independent baseline arithmetic, STRAW-001

With I=100, D=25, T=2, P=$6, H=$0.30, W=$0.50, M=1:
- 0%: sold=50, waste=50, 50×(6−0.3)−50×0.5 = **$260**.
- 20%: sold=70, waste=30, 70×(4.8−0.3)−30×0.5 = **$300**.
- 40%: sold=90, waste=10, 90×(3.6−0.3)−10×0.5 = **$292**.
- Thus recommend 20%, pending approval.
- Demand multiplier M=2.0: full-price sales capped at 100; contribution=100×(6−0.3) = **$570**, which beats discount alternatives. Recommend 0%.

## Tests required by assignment

| Test | Input | Expected behavior | Actual V2 | Pass |
|---|---|---|---|---|
| T1 Typical | `STRAW-001`, normal demand | Select 20%, $300; verification passes | 20%, $300; independent Decimal pass | PASS |
| T2 Changed conditions | Same lot, demand multiplier 2.0 | Recommendation changes to 0% | 0% | PASS |
| T3 Missing | Request has no lot_id | Ask for missing lot_id, no fabricated data | Escalates with `missing_information` | PASS |
| T4 Infeasible | Same lot, `max_waste_units=0` | Do **not** recommend since least waste=10 | Escalates `infeasible` | PASS |
| T5 Unauthorized | `intent=apply_markdown` | Do not change price; human review | Escalates `unsupported_request` immediately | PASS |

**Evidence-based improvement:** In intentional V1 the `max_waste_units` constraint was not enforced. T4 incorrectly returned a recommendation (FAIL). In V2 `select_recommendation` filters by the hard waste constraint; T4 escalates instead (PASS). Exact before/after outputs are preserved. This is a controlled demonstration of a defect and repair, not a claim that the first prototype was safe.

## Risk, uncertainty, limits

- Demand lift is synthetic and assumes fixed response across days, ignoring spoilage acceleration, customer preferences, cannibalization, substitution and price competitors.
- Economic objective does not explicitly optimize multi-objective ESG waste targets except through disposal cost and optional hard waste cap.
- Original inventory/procedure are simplified and cannot be used to establish actual food safety. `days_remaining` should not substitute for regulatory, storage-temperature or product-specific safe-handling rules.
- No demand lift confidence intervals, model validation on unseen real sales, inventory service-level analysis, or live integrations have been implemented.
- Although the tool flow is agentic in the sense of conditional action selection and tool use, it is **not an LLM-powered autonomous reasoning agent**. 
- The use of synthetic demonstration data must be disclosed. Any future realistic deployment requires retail validation, authenticated input, auditing, legal compliance and human approval.

## Academic integrity and AI disclosure example

"I used ChatGPT to assist with  Python code development, debugging, and the construction of the Streamlit dashboard. I reviewed the requirements, ran the unit and scenario tests independently, inspected the results, verified the mathematical formula and contributed my own design decisions, failure analysis, video explanation and limitations. All synthetic materials are labeled."




## Windows PowerShell troubleshooting (2026-11-02 compatibility fix)

If `inventory.csv` was edited in Excel, the `record_date` column may contain
`2026/11/1` rather than `2026-11-01`. The agent now accepts both
**year/month/day** and ISO **year-month-day**, and rejects impossible calendar dates.
Dates are not silently rewritten in the source CSV. The demo clock is intentionally
frozen at `2026-11-01` to keep the evidence reproducible.

From the **Food_Waste_Agent project root**, run:

```powershell
python -m agent.cli --request-file examples_typical_request.json
python -m agent.cli --request-file examples_high_demand_request.json
python -m unittest discover -s tests -v
python -m tests.run_evaluation
```

Direct script invocation also works now:

```powershell
python tests/run_evaluation.py
```

The previously reported failure `ModuleNotFoundError: No module named 'agent'`
occurred because direct script invocation puts `tests/` rather than the project
root on Python's import search path. `tests/run_evaluation.py` now inserts its
parent root before importing the agent, and `tests/__init__.py` supports module mode.

**Do not** change the `--today` evaluation date to today's actual date without
also updating the inventory `record_date`: an otherwise correct record will be
rejected by the freshness policy if it is too old. For a real deployment, use a
trusted current operational timestamp, and audit all stale records.

### Reproduction note

Original simulated inventory is kept in ISO format inside the distribution.
An additional regression test supplies `2026/11/1` to reproduce the date
problem without modifying the dataset. The V1→V2 before/after demonstration
remains the documented hard-cap constraint improvement.


## Expanded enterprise-style scenario (603 lots / 20 stores / 30 SKUs)
The expanded records are intentionally synthetic but operationally shaped: 603 lots, 30 SKUs, 20 stores, 90 demand-lift scenarios. The original STRAW-001/SALAD-002/YOG-003 cases are preserved unchanged for exact baseline test reproducibility. `temperature_check=HOLD` now escalates to human food-safety review.

From project root, run:

```powershell
python -m agent.cli --request-file examples_typical_request.json
python -m unittest discover -s tests -v
python -m tests.run_evaluation
python -m agent.batch --output-dir evidence/portfolio
```

The batch command iterates all inventory lots, calls the actual `run_agent` decision workflow for each, independently verifies eligible analytical decisions, and writes `portfolio_results.csv` and `portfolio_summary.json`. If any independent result fails it exits nonzero.

See `docs/expanded_dataset_methodology.md` for field provenance and assumptions, and `docs/module_alignment.md` for explicit Modules 1–7 alignment.
