"""Deterministic, tool-using, stateful decision agent. Python standard library only."""
from __future__ import annotations

import csv
import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

class AgentError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def read_inventory() -> list[dict]:
    with (DATA / "inventory.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_policy() -> dict:
    return json.loads((DATA / "store_policy.json").read_text(encoding="utf-8"))


def read_demand_response() -> list[dict]:
    with (DATA / "demand_response.csv").open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def read_procedure() -> str:
    return (DATA / "operating_procedure.md").read_text(encoding="utf-8")


def parse_inventory_date(value: str) -> date:
    """Accept ISO YYYY-MM-DD and spreadsheet-style YYYY/M/D, but reject invalid dates."""
    if not isinstance(value, str):
        raise ValueError("Inventory record_date must be text")
    raw = value.strip()
    # Slash-separated dates are explicitly interpreted as year/month/day, never month/day/year.
    if "/" in raw:
        parts = raw.split("/")
        if len(parts) != 3 or len(parts[0]) != 4 or not all(p.isdigit() for p in parts):
            raise ValueError(f"Invalid record_date: {value!r}; expected YYYY-MM-DD or YYYY/M/D")
        return date(int(parts[0]), int(parts[1]), int(parts[2]))
    return date.fromisoformat(raw)


def validate_request(request: dict, inventory: list[dict], policy: dict, demand: list[dict], *, today: str) -> dict:
    lot_id = request.get("lot_id")
    if not isinstance(lot_id, str) or not lot_id.strip():
        raise AgentError("missing_information", "Please supply lot_id; do not infer a lot.")
    found = [r for r in inventory if r["lot_id"] == lot_id]
    if len(found) != 1:
        raise AgentError("missing_information", f"Lot {lot_id!r} not uniquely found in inventory.csv. Ask the manager for a valid lot.")
    lot = found[0]
    if lot.get("temperature_check", "PASS") != "PASS":
        raise AgentError("food_safety_review", "Lot temperature check is not PASS. Human food-safety review required; no markdown recommendation.")
    try:
        quantity = int(lot["quantity"])
        days = int(lot["days_remaining"])
        daily = float(lot["baseline_daily_demand"])
        price = float(lot["regular_price"])
        handling = float(lot["variable_handling_cost"])
        disposal = float(lot["disposal_cost"])
        age = (date.fromisoformat(today) - parse_inventory_date(lot["record_date"])).days
    except (ValueError, TypeError, KeyError) as exc:
        raise AgentError("invalid_data", f"Invalid critical inventory field: {exc}") from exc
    if age < 0 or age > int(policy["max_record_age_days"]):
        raise AgentError("stale_data", f"Inventory record age is {age} days; request a current inventory reading.")
    if quantity < 0 or days < 0 or any(x < 0 for x in (daily, price, handling, disposal)):
        raise AgentError("invalid_data", "Negative quantity, shelf life or money/demand input in inventory.csv.")
    if days <= int(policy["decision_cutoff_days"]):
        raise AgentError("food_safety_review", "Selling window exhausted. Human food-safety review required; no sales recommendation.")
    try:
        multiplier = float(request.get("demand_multiplier", policy["default_demand_multiplier"]))
    except (ValueError, TypeError) as exc:
        raise AgentError("invalid_data", "Demand multiplier must be numeric.") from exc
    if not (0 <= multiplier <= 10):
        raise AgentError("invalid_data", "Demand multiplier must be between 0 and 10 for this demo.")
    limit = request.get("max_waste_units")
    if limit is not None and (isinstance(limit, bool) or not isinstance(limit, (int, float)) or limit < 0):
        raise AgentError("invalid_data", "max_waste_units must be a nonnegative numeric constraint.")
    eligible = []
    for d in policy["permitted_discounts"]:
        if price * (1 - d) >= float(policy["minimum_selling_price"]) - 1e-8:
            factors = [row for row in demand if row["product"] == lot["product"] and abs(float(row["discount_rate"]) - float(d)) < 1e-8]
            if len(factors) != 1:
                raise AgentError("conflicting_sources", f"Missing/duplicate demand response for {lot['product']} at discount {d}.")
            eligible.append({"discount_rate": float(d), "demand_lift": float(factors[0]["demand_lift"])})
    if not eligible:
        raise AgentError("infeasible", "No policy-compliant markdown: selling price below minimum floor.")
    return {"lot": lot, "quantity": quantity, "days": days, "daily": daily, "price": price,
            "handling": handling, "disposal": disposal, "multiplier": multiplier,
            "max_waste_units": limit, "eligible": eligible}


def compute_options(ctx: dict) -> list[dict]:
    """Main analytical tool: floating-point implementation, rounded only for display."""
    results = []
    for option in ctx["eligible"]:
        d = option["discount_rate"]
        forecast = ctx["daily"] * ctx["days"] * option["demand_lift"] * ctx["multiplier"]
        sold = min(ctx["quantity"], forecast)
        unsold = ctx["quantity"] - sold
        unit_price = ctx["price"] * (1 - d)
        contribution = sold * (unit_price - ctx["handling"]) - unsold * ctx["disposal"]
        results.append({"discount_rate": d, "selling_price": round(unit_price, 4),
                        "forecast_demand": round(forecast, 4), "expected_sold": round(sold, 4),
                        "expected_unsold": round(unsold, 4),
                        "waste_rate": round(unsold / ctx["quantity"] if ctx["quantity"] else 0.0, 6),
                        "expected_contribution_usd": round(contribution, 4)})
    return results


def independently_verify(ctx: dict, options: list[dict]) -> dict:
    """Separate independent recomputation with decimal arithmetic, not the analytical function."""
    D = lambda x: Decimal(str(x))
    checks = []
    for scenario, option in zip(ctx["eligible"], options):
        demand = D(ctx["daily"]) * D(ctx["days"]) * D(scenario["demand_lift"]) * D(ctx["multiplier"])
        sales = min(D(ctx["quantity"]), demand)
        remainder = D(ctx["quantity"]) - sales
        price = D(ctx["price"]) * (D(1) - D(scenario["discount_rate"]))
        contribution = sales * (price - D(ctx["handling"])) - remainder * D(ctx["disposal"])
        delta = abs(contribution - D(option["expected_contribution_usd"]))
        checks.append({"discount_rate": scenario["discount_rate"], "independent_contribution_usd": str(contribution),
                       "reported_contribution_usd": option["expected_contribution_usd"],
                       "absolute_difference_usd": str(delta), "pass": delta <= D("0.0001")})
    return {"pass": all(x["pass"] for x in checks), "method": "Independent Decimal recomputation",
            "tolerance_usd": 0.0001, "checks": checks}


def select_recommendation(ctx: dict, options: list[dict], *, version: str) -> tuple[dict, list[dict]]:
    if version == "v1":
        # Deliberate baseline defect: max_waste_units constraint was omitted.
        feasible = list(options)
    else:
        limit = ctx["max_waste_units"]
        feasible = [o for o in options if limit is None or o["expected_unsold"] <= limit + 1e-8]
    if not feasible:
        raise AgentError("infeasible", "No discount satisfies max_waste_units; request manager review or revise constraint.")
    # Tie breaker: maximize contribution, then minimize waste, then minimize markdown.
    best = sorted(feasible, key=lambda o: (-o["expected_contribution_usd"],o["expected_unsold"],o["discount_rate"]))[0]
    return best, feasible


TOOLS: dict[str, Callable] = {
    "retrieve_inventory": read_inventory,
    "retrieve_policy": read_policy,
    "retrieve_demand_response": read_demand_response,
    "retrieve_procedure": read_procedure,
    "validate_inputs": validate_request,
    "evaluate_markdowns": compute_options,
    "independent_check": independently_verify,
    "select_option": select_recommendation,
}


def run_agent(request: dict, *, version: str = "v2", today: str = "2026-11-01") -> dict:
    """Planner selects tools based on intent, gathers context, checks, and can escalate/stop."""
    if version not in {"v1", "v2"}:
        raise ValueError("version must be v1 or v2")
    trace: list[dict[str, Any]] = []
    intent = request.get("intent", "recommend_markdown")
    def step(name: str, status: str = "ok", details: str = ""):
        trace.append({"step": len(trace) + 1, "tool": name, "status": status, "details": details})

    # Dynamic planner: unsupported/external action is routed to human without calculation.
    if intent not in {"recommend_markdown", "explain_policy"}:
        step("intent_router", "escalate", f"Intent {intent!r} not authorized")
        return {"agent_version": version, "status": "escalated", "reason_code": "unsupported_request",
                "message": "Agent cannot perform that action. Ask an authorized store manager.", "trace": trace}
    if intent == "explain_policy":
        policy = TOOLS["retrieve_policy"](); step("retrieve_policy")
        procedure = TOOLS["retrieve_procedure"](); step("retrieve_procedure")
        return {"agent_version": version, "status": "answered", "policy_id": policy["policy_id"],
                "explanation": procedure, "sources": ["data/store_policy.json", "data/operating_procedure.md"], "trace": trace}
    try:
        inv = TOOLS["retrieve_inventory"](); step("retrieve_inventory", details=f"{len(inv)} records")
        pol = TOOLS["retrieve_policy"](); step("retrieve_policy", details=pol["policy_id"])
        demand = TOOLS["retrieve_demand_response"](); step("retrieve_demand_response", details=f"{len(demand)} response rows")
        ctx = TOOLS["validate_inputs"](request, inv, pol, demand, today=today); step("validate_inputs", details="lot and policy validated")
        options = TOOLS["evaluate_markdowns"](ctx); step("evaluate_markdowns", details=f"{len(options)} eligible price scenarios")
        verification = TOOLS["independent_check"](ctx, options); step("independent_check", "ok" if verification["pass"] else "fail", details="Decimal independent recomputation")
        if not verification["pass"]:
            raise AgentError("verification_failed", "Independent calculation disagrees. Human review required.")
        best, feasible = TOOLS["select_option"](ctx, options, version=version)
        step("select_option", details=f"Recommended discount {best['discount_rate']:.0%}; {len(feasible)} feasible options")
        step("human_approval_gate", "pending", "Recommendation only; store manager approval needed before markdown")
        return {"agent_version": version, "status": "recommendation_pending_approval", "lot_id": ctx["lot"]["lot_id"],
                "product": ctx["lot"]["product"], "request": request, "constraints": {"max_waste_units": ctx["max_waste_units"]},
                "recommended_option": best, "all_options": options, "independent_verification": verification,
                "source_files": ["data/inventory.csv", "data/store_policy.json", "data/demand_response.csv", "data/operating_procedure.md"],
                "assumptions": ["Synthetic product and demand-response data", "Continuous expected units; not guaranteed actual sales",
                                "Linear expected contribution, not accounting profit", "No price change executed"], "trace": trace}
    except AgentError as e:
        step("exception_router", "escalate", f"{e.code}: {e.message}")
        return {"agent_version": version, "status": "escalated", "reason_code": e.code,
                "message": e.message, "trace": trace}

