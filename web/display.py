import streamlit as st
import pandas as pd
import plotly.express as px

COLORS = {
    "Hire": "🟢",
    "Consider": "🟡",
    "Reject": "🔴"
}

def show_summary_chart(results):
    df = pd.DataFrame([
        {
            "Candidate": r["name"],
            "Score": r["score"],
            "Recommendation": r["recommendation"]
        }
        for r in results
    ])
    fig = px.bar(
        df,
        x="Candidate",
        y="Score",
        color="Recommendation",
        color_discrete_map={
            "Hire": "#22c55e",
            "Consider": "#f59e0b",
            "Reject": "#ef4444"
        },
        title="📊 Candidate Score Overview",
        text="Score"
    )
    fig.update_layout(yaxis_range=[0, 100])
    st.plotly_chart(fig, use_container_width=True)

def show_results_table(results):
    df = pd.DataFrame([
        {
            "Rank": i + 1,
            "Candidate": r["name"],
            "Score": r["score"],
            "Recommendation": r["recommendation"]
        }
        for i, r in enumerate(results)
    ])
    st.dataframe(df, use_container_width=True, hide_index=True)

def show_candidate_card(result, rank):
    emoji = COLORS.get(result["recommendation"], "⚪")
    with st.expander(
        f"#{rank}  {result['name']}  —  Score: {result['score']}/100  "
        f"{emoji} {result['recommendation']}",
        expanded=(rank == 1)
    ):
        st.progress(result["score"] / 100)

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**✅ Strengths**")
            strengths = result["strengths"]
            if isinstance(strengths, list) and strengths:
                for s in strengths:
                    st.markdown(f"- {s}")
            else:
                st.write(strengths or "None listed")

        with col2:
            st.markdown("**❌ Weaknesses**")
            weaknesses = result["weaknesses"]
            if isinstance(weaknesses, list) and weaknesses:
                for w in weaknesses:
                    st.markdown(f"- {w}")
            else:
                st.write(weaknesses or "None listed")

        st.markdown("**🧠 AI Reasoning**")
        st.info(result["reasoning"] or "No reasoning provided.")