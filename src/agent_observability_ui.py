import time

import streamlit as st

from src.release_reviewer import run_release_review


def render_agent_observability():

    st.divider()
    st.header("Agent Observability and Release Review")

    scenario = st.selectbox(
        "Select validation scenario",
        ["baseline", "rename", "calculation"],
        key="agent_observability_scenario"
    )

    if st.button("Execute Agent Workflow"):

        start = time.perf_counter()

        try:
            result = run_release_review(scenario)

        except Exception as error:
            st.error(
                f"Agent execution failed: "
                f"{type(error).__name__}"
            )
            return

        latency = (
            time.perf_counter() - start
        ) * 1000

        validation = result["validation_agent"]
        reviewer = result["reviewer_agent"]

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Tool Calls",
            validation["tool_calls"]
        )

        c2.metric(
            "Model Calls",
            validation["model_calls"]
        )

        c3.metric(
            "Workflow Latency",
            f"{latency:.2f} ms"
        )

        st.subheader("Release Recommendation")

        if reviewer["decision"] == "ELIGIBLE_FOR_REVIEW":
            st.success(reviewer["decision"])
        else:
            st.error(reviewer["decision"])

        st.write(reviewer["reason"])

        st.caption(
            "Human approval remains required."
        )

        with st.expander("Validation Agent Trace"):
            st.json(validation)

        with st.expander("Independent Reviewer Trace"):
            st.json(reviewer)

        if validation.get("contract_results"):
            st.dataframe(
                validation["contract_results"],
                hide_index=True
            )
