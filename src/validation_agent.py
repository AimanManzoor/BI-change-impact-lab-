import json
import argparse

from src.review_agent import run_review
from src.contract_check import validate


ALLOWED_SCENARIOS = {
    "baseline",
    "rename",
    "calculation"
}

EXPECTED_VIEWS = {
    "order_summary",
    "regional_sales",
    "customer_directory"
}


def run_validation_agent(scenario):

    receipt = {
        "scenario": scenario,
        "status": "REJECTED",
        "tool_calls": 0,
        "model_calls": 0,
        "human_review_required": True
    }

    if scenario not in ALLOWED_SCENARIOS:
        return receipt

    try:

        review = run_review(
            "Which views depend on order_summary?"
        )

        receipt["tool_calls"] += review["tool_calls"]
        receipt["model_calls"] += review["model_calls"]

        if review["status"] != "completed":
            receipt["status"] = "EVIDENCE_FAILURE"
            return receipt

        receipt["tool_calls"] += 1

        contracts = validate(scenario)

        actual_views = {
            row["view"] for row in contracts
        }

        if (
            actual_views != EXPECTED_VIEWS
            or len(contracts) != len(EXPECTED_VIEWS)
            or any(
                row["status"] not in {"PASS", "FAIL"}
                for row in contracts
            )
        ):
            receipt["status"] = "VALIDATION_FAILURE"
            return receipt

        failed_views = [
            row["view"]
            for row in contracts
            if row["status"] == "FAIL"
        ]

        receipt.update({
            "status": (
                "BLOCK_RELEASE"
                if failed_views
                else "ELIGIBLE_FOR_REVIEW"
            ),
            "dependency_evidence": review["report"],
            "contract_results": contracts,
            "failed_views": failed_views
        })

    except Exception as error:

        receipt["status"] = "EXECUTION_FAILURE"
        receipt["error_type"] = type(error).__name__

    return receipt


if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--scenario",
        required=True
    )

    args = parser.parse_args()

    print(json.dumps(
        run_validation_agent(args.scenario),
        indent=2
    ))
