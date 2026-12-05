"""Independently review the fixed synthetic BI validation receipt."""
import argparse
import json

from src.validation_agent import run_validation_agent

EXPECTED_VIEWS = {"order_summary", "regional_sales", "customer_directory"}
ALLOWED_SCENARIOS = {"baseline", "rename", "calculation"}


def verify_receipt(receipt, scenario):
    def reject(reason):
        return {
            "decision": "BLOCK_RELEASE",
            "reason": reason,
            "human_review_required": True,
        }

    if not isinstance(receipt, dict) or scenario not in ALLOWED_SCENARIOS:
        return reject("Unsupported or malformed request")
    if receipt.get("scenario") != scenario:
        return reject("Scenario mismatch")
    if receipt.get("status") not in {"ELIGIBLE_FOR_REVIEW", "BLOCK_RELEASE"}:
        return reject("Upstream validation unsuccessful")
    if receipt.get("tool_calls") != 2 or receipt.get("model_calls") != 0:
        return reject("Unexpected tool or model usage")

    evidence = receipt.get("dependency_evidence")
    if not isinstance(evidence, dict):
        return reject("Missing dependency evidence")
    if (
        evidence.get("status") != "reference_verified"
        or evidence.get("changed_object") != "order_summary"
    ):
        return reject("Unverified dependency evidence")
    impacts = evidence.get("potentially_affected")
    if not isinstance(impacts, list) or len(impacts) != 1:
        return reject("Incomplete dependency evidence")
    hit = impacts[0]
    if (
        not isinstance(hit, dict)
        or hit.get("object") != "regional_sales"
        or hit.get("depth") != 1
        or not hit.get("evidence_path")
    ):
        return reject("Unexpected dependency path")

    contracts = receipt.get("contract_results")
    if not isinstance(contracts, list) or len(contracts) != len(EXPECTED_VIEWS):
        return reject("Incomplete contract coverage")
    if not all(isinstance(row, dict) for row in contracts):
        return reject("Malformed contract records")
    if {row.get("view") for row in contracts} != EXPECTED_VIEWS:
        return reject("Unexpected or missing views")

    failed = []
    for row in contracts:
        if row.get("status") not in {"PASS", "FAIL"}:
            return reject("Invalid contract status")
        if row["status"] == "PASS":
            if row.get("schema_pass") is not True or row.get("calculation_pass") is not True:
                return reject("Inconsistent contract status")
        else:
            failed.append(row["view"])

    summary = receipt.get("failed_views")
    if not isinstance(summary, list) or not all(isinstance(x, str) for x in summary):
        return reject("Malformed failed-view summary")
    if sorted(failed) != sorted(summary):
        return reject("Inconsistent failed-view summary")
    if failed:
        return reject(f"Failed contracts: {', '.join(failed)}")
    if receipt["status"] != "ELIGIBLE_FOR_REVIEW":
        return reject("Inconsistent release recommendation")
    return {
        "decision": "ELIGIBLE_FOR_REVIEW",
        "reason": "All required checks passed",
        "human_review_required": True,
    }


def run_release_review(scenario):
    receipt = run_validation_agent(scenario)
    return {
        "scenario": scenario,
        "validation_agent": receipt,
        "reviewer_agent": verify_receipt(receipt, scenario),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario", required=True)
    args = parser.parse_args()
    result = run_release_review(args.scenario)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
