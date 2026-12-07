import json
import time

from copy import deepcopy
from pathlib import Path

from src.validation_agent import run_validation_agent
from src.release_reviewer import verify_receipt

ROOT = Path(__file__).resolve().parents[1]


def baseline_decision(receipt):

    if receipt.get("status") == "ELIGIBLE_FOR_REVIEW":
        return "ELIGIBLE_FOR_REVIEW"

    return "BLOCK_RELEASE"


def reviewer_decision(receipt, scenario):

    return verify_receipt(
        receipt, scenario
    )["decision"]


# Generate actual receipts from our existing agent.

baseline = run_validation_agent("baseline")

rename = run_validation_agent("rename")

calculation = run_validation_agent("calculation")

assert baseline["status"] == "ELIGIBLE_FOR_REVIEW"
assert rename["status"] == "BLOCK_RELEASE"
assert calculation["status"] == "BLOCK_RELEASE"


# Simulate unreliable tool responses.

missing_evidence = deepcopy(baseline)
missing_evidence["dependency_evidence"] = None

inconsistent_contract = deepcopy(baseline)
inconsistent_contract["contract_results"][0][
    "calculation_pass"
] = False

excessive_tool_calls = deepcopy(baseline)
excessive_tool_calls["tool_calls"] = 10


cases = [
    (
        "Valid change", "baseline",
        baseline, "ELIGIBLE_FOR_REVIEW"
    ),
    (
        "Column rename", "rename",
        rename, "BLOCK_RELEASE"
    ),
    (
        "Calculation change", "calculation",
        calculation, "BLOCK_RELEASE"
    ),
    (
        "Missing evidence", "baseline",
        missing_evidence, "BLOCK_RELEASE"
    ),
    (
        "Inconsistent contract", "baseline",
        inconsistent_contract, "BLOCK_RELEASE"
    ),
    (
        "Unexpected tool usage", "baseline",
        excessive_tool_calls, "BLOCK_RELEASE"
    )
]

results = []

for name, scenario, receipt, expected in cases:

    for architecture in [
        "Single Agent",
        "Independent Reviewer"
    ]:

        start = time.perf_counter()

        if architecture == "Single Agent":

            decision = baseline_decision(receipt)

        else:

            decision = reviewer_decision(
                receipt, scenario
            )

        latency = (
            time.perf_counter() - start
        ) * 1000

        results.append({
            "case": name,
            "architecture": architecture,
            "expected": expected,
            "actual": decision,
            "correct": decision == expected,
            "decision_latency_ms": round(latency, 4),
            "incorrect_approval": (
                expected == "BLOCK_RELEASE"
                and decision == "ELIGIBLE_FOR_REVIEW"
            )
        })


for architecture in [
    "Single Agent",
    "Independent Reviewer"
]:

    rows = [
        row for row in results
        if row["architecture"] == architecture
    ]

    accuracy = sum(
        row["correct"] for row in rows
    ) / len(rows)

    incorrect_approvals = sum(
        row["incorrect_approval"]
        for row in rows
    )

    print(f"\n{architecture}")
    print(f"Accuracy: {accuracy:.2%}")
    print(
        f"Incorrect approvals: {incorrect_approvals}"
    )


report_dir = ROOT / "reports" / "generated"

report_dir.mkdir(parents=True, exist_ok=True)

(report_dir / "reviewer_benchmark.json").write_text(
    json.dumps(results, indent=2)
)

print("\nBenchmark report generated.")

reviewer_results = [
    row for row in results
    if row["architecture"] == "Independent Reviewer"
]

raise SystemExit(
    0 if all(row["correct"] for row in reviewer_results)
    else 1
)
