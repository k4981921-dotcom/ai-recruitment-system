import streamlit as st
import pandas as pd
from vectorstore.store import get_total_count, clear_collection
from web.uploader import index_uploaded_files, index_folder
from agents.hr_chat_agent import stream_hr_answer, analyze_cv_details

def render_cv_connector():
    st.subheader("📁 Connect Your CV Library")
    st.caption("Index once — only new or changed files are re-processed.")
    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("#### 📤 Upload CV Files")
        uploaded = st.file_uploader("Drop PDF or DOCX files here", type=["pdf","docx","doc"], accept_multiple_files=True, key="cv_uploader")
        if uploaded:
            if st.button("Index Uploaded Files", type="primary", key="btn_upload"):
                with st.spinner(f"Indexing {len(uploaded)} file(s)..."):
                    result = index_uploaded_files(uploaded)
                st.success(f"✅ {result['new']} new CVs indexed · {result['skipped']} unchanged/skipped")
    with col2:
        st.markdown("#### 📂 Connect a Folder")
        folder_path = st.text_input("Enter local folder path", placeholder="e.g. C:/Users/HR/CVs", key="folder_path_input")
        if folder_path:
            if st.button("Scan & Index Folder", type="primary", key="btn_folder"):
                with st.spinner("Scanning folder..."):
                    result = index_folder(folder_path)
                if result.get("error"):
                    st.error(f"❌ {result['error']}")
                else:
                    st.success(f"✅ {result['total']} files · {result['new']} newly indexed · {result['skipped']} unchanged")
    st.divider()
    total = get_total_count()
    c1, c2 = st.columns([1, 3])
    with c1:
        st.metric("CVs in System", total)
    with c2:
        if total > 0:
            if st.button("🗑️ Clear All Indexed CVs", type="secondary", key="btn_clear"):
                clear_collection()
                st.success("Cleared.")
                st.rerun()


def render_candidate_dashboard(candidates: list):
    if not candidates:
        return

    st.divider()
    st.subheader("📊 Candidate Dashboard")

    # ── Metrics row ──────────────────────────────────────────────────────────
    hire    = sum(1 for c in candidates if c["recommendation"] == "Hire")
    consider= sum(1 for c in candidates if c["recommendation"] == "Consider")
    reject  = sum(1 for c in candidates if c["recommendation"] == "Reject")
    avg     = sum(c["score"] for c in candidates) / len(candidates)

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Candidates", len(candidates))
    m2.metric("✅ Hire", hire)
    m3.metric("🟡 Consider", consider)
    m4.metric("❌ Reject", reject)
    m5.metric("Avg Score", f"{avg:.1f}")

    st.divider()

    # ── Bar chart of scores ───────────────────────────────────────────────────
    st.markdown("#### 🏆 Candidate Score Ranking")
    df_scores = pd.DataFrame([{
        "Candidate": c["filename"].replace(".pdf","").replace(".docx",""),
        "Score": c["score"],
        "Verdict": c["recommendation"]
    } for c in sorted(candidates, key=lambda x: x["score"], reverse=True)])

    st.bar_chart(df_scores.set_index("Candidate")["Score"])

    # ── Ranked table ─────────────────────────────────────────────────────────
    st.markdown("#### 📋 Ranked Candidates List")
    df_table = pd.DataFrame([{
        "Rank":           f"#{i+1}",
        "File":           c["filename"],
        "Score":          c["score"],
        "Recommendation": c["recommendation"],
        "Experience":     f"{c.get('experience_years', 0):.0f} yrs",
        "Skills Matched": ", ".join(c.get("skills_matched", [])[:5]),
        "Skills Missing": ", ".join(c.get("skills_missing", [])[:3]),
    } for i, c in enumerate(sorted(candidates, key=lambda x: x["score"], reverse=True))])
    st.dataframe(df_table, use_container_width=True, hide_index=True)

    # ── Skill frequency chart ─────────────────────────────────────────────────
    st.markdown("#### 🔧 Skill Frequency Analysis")
    skill_counts = {}
    for c in candidates:
        for skill in c.get("skills_matched", []):
            skill_counts[skill] = skill_counts.get(skill, 0) + 1

    if skill_counts:
        df_skills = pd.DataFrame(
            sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:15],
            columns=["Skill", "Count"]
        )
        st.bar_chart(df_skills.set_index("Skill")["Count"])
    else:
        st.caption("No skill data available.")

    # ── Strengths & weaknesses per candidate ─────────────────────────────────
    st.markdown("#### 🔍 Candidate Details")
    for i, c in enumerate(sorted(candidates, key=lambda x: x["score"], reverse=True)):
        rec = c["recommendation"]
        color = "🟢" if rec == "Hire" else "🟡" if rec == "Consider" else "🔴"
        with st.expander(f"{color} #{i+1} {c['filename']} — {c['score']}/100 · {rec}"):
            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**💪 Strengths**")
                for s in c.get("strengths", ["N/A"]):
                    st.markdown(f"- {s}")
            with col2:
                st.markdown("**⚠️ Weaknesses**")
                for w in c.get("weaknesses", ["N/A"]):
                    st.markdown(f"- {w}")
            if c.get("reasoning"):
                st.markdown("**🧠 AI Reasoning**")
                st.info(c["reasoning"])
            if c.get("skills_matched"):
                st.markdown("**✅ Skills Matched:** " + ", ".join(c["skills_matched"]))
            if c.get("skills_missing"):
                st.markdown("**❌ Skills Missing:** " + ", ".join(c["skills_missing"]))


def render_hr_chatbot():
    st.subheader("💬 HR Assistant")
    st.caption("Ask anything about your candidates.")
    total = get_total_count()
    if total == 0:
        st.warning("⚠️ No CVs indexed yet. Go to the Connect CVs tab first.")
        return
    st.info(f"🗂️ {total} CVs available for search", icon="📄")

    if "hr_chat_messages" not in st.session_state:
        st.session_state.hr_chat_messages = []
    if "last_candidates" not in st.session_state:
        st.session_state.last_candidates = []

    for msg in st.session_state.hr_chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    question = st.chat_input("e.g. Who has Python skills?", key="hr_chat_input")
    if question:
        st.session_state.hr_chat_messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                full_response = ""
                cvs_checked = []
                candidates = []
                history = st.session_state.hr_chat_messages[:-1]

                for token, meta in stream_hr_answer(question, history=history):
                    if token == "[NO_CVS]":
                        full_response = "No relevant CVs found."
                    elif token == "[META]":
                        cvs_checked = meta["cvs_checked"]
                        candidates  = meta.get("candidates", [])
                    else:
                        full_response += token

            if cvs_checked:
                with st.expander(f"📎 Searched {len(cvs_checked)} CVs", expanded=False):
                    for name in cvs_checked:
                        st.caption(f"• {name}")
            st.markdown(full_response)

        st.session_state.hr_chat_messages.append({"role": "assistant", "content": full_response})

        # Save candidates for dashboard
        if candidates:
            st.session_state.last_candidates = candidates

    # Show dashboard after answer
    if st.session_state.last_candidates:
        render_candidate_dashboard(st.session_state.last_candidates)

    if st.session_state.hr_chat_messages:
        if st.button("🧹 Clear Chat", key="clear_chat"):
            st.session_state.hr_chat_messages = []
            st.session_state.last_candidates = []
            st.rerun()
