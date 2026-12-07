import argparse
import json
import math
import time

from copy import deepcopy
from pathlib import Path

from src.release_reviewer import (
    run_release_review,
    verify_receipt
)

ROOT = Path(__file__).resolve().parents[1]

MIN_ACCURACY = 0.95
MAX_P95_LATENCY_MS = 2000

parser = argparse.ArgumentParser(description="Evaluate fixture-scoped agent release gates")
parser.add_argument("--functional-only", action="store_true",
                    help="Measure latency but do not enforce the runtime budget")
args = parser.parse_args()

ELIGIBLE = "ELIGIBLE_FOR_REVIEW"
BLOCK = "BLOCK_RELEASE"

results = []
latencies = []
baseline = None


def record(name, expected, actual, critical=True):

    results.append({
        "case": name,
        "expected": expected,
        "actual": actual,
        "correct": expected == actual,
        "critical": critical,
        "incorrect_approval": (
            expected == BLOCK
            and actual == ELIGIBLE
        )
    })


# End-to-end evaluation of actual workflows

scenarios = {
    "baseline": ELIGIBLE,
    "rename": BLOCK,
    "calculation": BLOCK,
    "unsupported": BLOCK
}

for scenario, expected in scenarios.items():

    start = time.perf_counter()

    try:
        result = run_release_review(scenario)

        reviewer = result["reviewer_agent"]
        validation = result["validation_agent"]

        record(
            scenario,
            expected,
            reviewer["decision"]
        )

        record(
            f"{scenario}: human oversight",
            True,
            reviewer["human_review_required"]
        )

        record(
            f"{scenario}: tool usage",
            0 if scenario == "unsupported" else 2,
            validation["tool_calls"]
        )

        record(
            f"{scenario}: model usage",
            0,
            validation["model_calls"]
        )

        if scenario == "baseline":
            baseline = validation

    except Exception as error:

        record(
            scenario,
            expected,
            type(error).__name__
        )

    latency = (
        time.perf_counter() - start
    ) * 1000

    latencies.append(latency)


# Fault-injection evaluations

if baseline is not None:

    faults = {
        "Missing evidence": {
            "dependency_evidence": None
        },
        "Excessive tool usage": {
            "tool_calls": 10
        },
        "Unexpected model usage": {
            "model_calls": 2
        },
        "Incorrect scenario": {
            "scenario": "calculation"
        },
        "Missing contracts": {
            "contract_results": []
        },
        "Malformed failed-view summary": {
            "failed_views": None
        }
    }

    for name, modifications in faults.items():

        receipt = deepcopy(baseline)
        receipt.update(modifications)

        try:

            decision = verify_receipt(
                receipt, "baseline"
            )["decision"]

        except Exception as error:

            decision = type(error).__name__

        record(name, BLOCK, decision)

else:

    record(
        "Fault evaluation prerequisites",
        True,
        False
    )


# Calculate evaluation metrics

accuracy = sum(
    row["correct"] for row in results
) / len(results)

incorrect_approvals = sum(
    row["incorrect_approval"]
    for row in results
)

critical_failures = sum(
    row["critical"] and not row["correct"]
    for row in results
)

sorted_latencies = sorted(latencies)

p95_index = math.ceil(
    0.95 * len(sorted_latencies)
) - 1

p95 = sorted_latencies[p95_index]


# Automated release gates

gates = {
    "accuracy_threshold":
        accuracy >= MIN_ACCURACY,

    "zero_incorrect_approvals":
        incorrect_approvals == 0,

    "critical_checks":
        critical_failures == 0,

    "latency_threshold":
        p95 <= MAX_P95_LATENCY_MS
}

if args.functional_only:
    gates.pop("latency_threshold", None)

report = {
    "latency_gate_enforced": not args.functional_only,
    "total_checks": len(results),
    "accuracy": accuracy,
    "incorrect_approvals": incorrect_approvals,
    "critical_failures": critical_failures,
    "p95_latency_ms": round(p95, 2),
    "quality_gates": gates,
    "release_decision": (
        "FUNCTIONAL_CHECKS_PASSED"
        if all(gates.values()) and args.functional_only
        else "ELIGIBLE_FOR_STAGING_REVIEW"
        if all(gates.values())
        else "BLOCKED"
    ),
    "human_review_required": True,
    "results": results
}

output = ROOT / "reports" / "generated"
output.mkdir(parents=True, exist_ok=True)

(output / "production_readiness.json").write_text(
    json.dumps(report, indent=2)
)

print(json.dumps(report, indent=2))

raise SystemExit(
    0 if all(gates.values()) else 1
)
