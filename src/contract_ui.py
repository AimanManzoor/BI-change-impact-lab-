import json
import streamlit as st

from src.contract_check import validate


def render_contract_validation():

    st.divider()
    st.header("BI Regression Testing and Data Contracts")

    st.caption(
        "Evaluate controlled SQL changes against "
        "expected schemas and business calculations."
    )

    scenarios = {
        "Baseline - No change": "baseline",
        "Rename revenue column": "rename",
        "Modify revenue calculation": "calculation"
    }

    selection = st.selectbox(
        "Select a proposed SQL change",
        list(scenarios),
        key="contract_scenario"
    )

    scenario = scenarios[selection]

    run = st.button(
        "Validate Proposed Change",
        key="run_contract_validation"
    )

    if run:

        try:
            results = validate(scenario)

        except Exception as error:
            st.error(f"Validation could not complete: {error}")
            return

        passed = sum(
            row["status"] == "PASS"
            for row in results
        )

        failed = len(results) - passed

        c1, c2, c3 = st.columns(3)

        c1.metric("Views Tested", len(results))
        c2.metric("Passed", passed)
        c3.metric("Failed", failed)

        for row in results:

            with st.expander(row["view"]):

                if row["status"] == "PASS":
                    st.success("Data contract passed")
                else:
                    st.error("Data contract failed")

                st.json(row)

        st.dataframe(results, hide_index=True)

        if failed == 0:
            st.success("Change eligible for further review.")
        else:
            st.error(
                "Release gate failed: downstream "
                "data contracts were violated."
            )

        st.download_button(
            "Download Validation Report",
            json.dumps({
                "scenario": scenario,
                "results": results
            }, indent=2),
            file_name="contract_validation.json",
            mime="application/json"
        )
