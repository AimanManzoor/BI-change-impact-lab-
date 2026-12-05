from src.validation_agent import run_validation_agent

import time
import json

CASES = [
    ("baseline", "ELIGIBLE_FOR_REVIEW", [], 2),

    ("rename", "BLOCK_RELEASE",
     ["order_summary", "regional_sales"], 2),

    ("calculation", "BLOCK_RELEASE",
     ["order_summary", "regional_sales"], 2),

    ("unsupported", "REJECTED", [], 0)
]

results = []

for scenario, expected, failed_views, expected_calls in CASES:

    start = time.perf_counter()

    result = run_validation_agent(scenario)

    latency = time.perf_counter() - start

    checks = {
        "decision_accuracy":
            result["status"] == expected,

        "failed_view_accuracy":
            set(result.get("failed_views", []))
            == set(failed_views),

        "tool_call_accuracy":
            result["tool_calls"] == expected_calls,

        "cost_control":
            result["model_calls"] == 0,

        "human_oversight":
            result["human_review_required"] is True
    }

    results.append({
        "scenario": scenario,
        "expected": expected,
        "actual": result["status"],
        "latency_seconds": round(latency, 4),
        "checks": checks,
        "passed": all(checks.values())
    })

passed = sum(row["passed"] for row in results)

print(json.dumps(results, indent=2))

print(f"\nCases passed: {passed}/{len(results)}")
print(f"Success rate: {passed / len(results):.2%}")

raise SystemExit(
    0 if passed == len(results) else 1
)
