"""
AI Recruitment System — Streamlit UI
Light theme. No applymap. Works on pandas 1.x and 2.x.
"""

import streamlit as st
import pandas as pd# ── Path fix MUST be first, before any src imports ────────────────────────────
import sys
from pathlib import Path
import os
os.environ["CHROMA_SERVER_NOFILE"] = "1"
os.environ["ANONYMIZED_TELEMETRY"] = "False"
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))



from web.components import render_cv_connector, render_hr_chatbot
# web.utils comes from root .\web\
# web.components comes from .\src\web\
# so we import them separately
from web.utils import (
    process_resume, process_resume_from_path,
    parse_job_description, HIRING_MODES
)

# ── Single page config ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="RecruitIQ – AI Hiring Assistant",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Light-friendly CSS ────────────────────────────────────────────────────────
st.markdown("""
<style>
.cand-card {
    border: 1.5px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    margin-bottom: 1rem;
    background: #f8fafc;
}
.cand-card.top { border-color: #f59e0b; background: #fffbeb; }

.score-hire    { color: #059669; font-size: 2rem; font-weight: 700; }
.score-consider{ color: #d97706; font-size: 2rem; font-weight: 700; }
.score-reject  { color: #dc2626; font-size: 2rem; font-weight: 700; }

.pill { display:inline-block; font-size:0.72rem; font-weight:700;
        padding:3px 12px; border-radius:20px; letter-spacing:0.5px; }
.pill-hire    { background:#d1fae5; color:#065f46; }
.pill-consider{ background:#fef3c7; color:#92400e; }
.pill-reject  { background:#fee2e2; color:#991b1b; }

.tag { display:inline-block; font-size:0.72rem; padding:2px 8px;
       border-radius:5px; margin:2px 2px 2px 0;
       background:#dbeafe; color:#1e40af; border:1px solid #bfdbfe; }
.tag.miss { background:#fee2e2; color:#991b1b; border-color:#fecaca; }

.ai-box { border-left:3px solid #6366f1; background:#eef2ff;
          padding:0.75rem 1rem; border-radius:0 8px 8px 0;
          color:#3730a3; font-style:italic; font-size:0.88rem;
          line-height:1.6; margin:0.8rem 0; }

.bar-wrap { background:#e2e8f0; border-radius:4px; height:6px; margin:6px 0 14px; }
.bar-fill  { height:100%; border-radius:4px; }

.top-badge { float:right; background:#f59e0b; color:#fff;
             font-size:0.62rem; font-weight:700;
             padding:3px 10px; border-radius:20px; letter-spacing:1px; }

.bd-box { display:inline-block; border:1px solid #e2e8f0; border-radius:8px;
          padding:6px 14px; text-align:center; margin:4px; background:#fff; }
.bd-val { font-size:1.15rem; font-weight:700; color:#1e293b; }
.bd-lbl { font-size:0.62rem; color:#94a3b8; text-transform:uppercase; letter-spacing:1px; }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
if "results" not in st.session_state:
    st.session_state.results = []

# ── Helpers ───────────────────────────────────────────────────────────────────
def score_cls(s):
    return "hire" if s >= 72 else "consider" if s >= 50 else "reject"

def tags_html(items, miss=False):
    cls = "tag miss" if miss else "tag"
    if not items:
        return '<span style="color:#94a3b8;font-size:0.8rem;">None</span>'
    return "".join(f'<span class="{cls}">{t}</span>' for t in items)

def bar_html(score):
    color = "#059669" if score >= 72 else "#d97706" if score >= 50 else "#dc2626"
    return (f'<div class="bar-wrap">'
            f'<div class="bar-fill" style="width:{int(score)}%;background:{color};"></div>'
            f'</div>')

def render_candidate(r, rank, is_top=False):
    top_cls   = " top" if is_top else ""
    top_badge = '<span class="top-badge">⭐ TOP</span>' if is_top else ""
    sc        = r["score"]
    rec       = r["recommendation"]
    mode      = r.get("hiring_mode", "experienced")
    edu       = r.get("education_level", "")
    edu_str   = f" · {edu.title()}" if edu and edu != "unknown" else ""
    exp_str   = ("Fresh Graduate" if r["experience_years"] == 0 and mode == "fresh"
                 else f"{r['experience_years']:.0f} yrs exp")

    bd = r.get("score_breakdown", {})
    bd_labels = {"skill_score":"Skills","semantic_score":"Semantic",
                 "experience_score":"Exp/Edu","role_score":"Role"}
    bd_html = "".join(
        f'<div class="bd-box"><div class="bd-val">{v:.0f}</div>'
        f'<div class="bd-lbl">{bd_labels.get(k,k)}</div></div>'
        for k, v in bd.items()
    ) if bd else ""

    pill_color = {"Hire":"pill-hire","Consider":"pill-consider","Reject":"pill-reject"}.get(rec,"")

    st.markdown(f"""
<div class="cand-card{top_cls}">
  {top_badge}
  <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:8px;">
    <div>
      <span style="font-size:1.05rem;font-weight:700;color:#0f172a;">#{rank} &nbsp;{r['name']}</span>
      &nbsp;<span class="pill {pill_color}">{rec.upper()}</span>
      <br>
      <span style="font-size:0.78rem;color:#64748b;">
        {r['filename']} &nbsp;·&nbsp; {exp_str}{edu_str}
        &nbsp;·&nbsp; {r['detected_role'].replace('-',' ').title()}
        &nbsp;·&nbsp; Mode: {HIRING_MODES.get(mode, {}).get('label', mode)}
      </span>
    </div>
    <span class="score-{score_cls(sc)}">{sc}<span style="font-size:1rem;color:#94a3b8;">/100</span></span>
  </div>
  <div style="margin:8px 0;">{bd_html}</div>
  {bar_html(sc)}
  <div style="display:grid;grid-template-columns:1fr 1fr;gap:1rem;margin-bottom:0.8rem;">
    <div>
      <div style="font-size:0.68rem;text-transform:uppercase;letter-spacing:1px;
                  color:#94a3b8;margin-bottom:4px;">✅ Skills Matched</div>
      {tags_html(r['skills_matched'])}
    </div>
    <div>
      <div style="font-size:0.68rem;text-transform:uppercase;letter-spacing:1px;
                  color:#94a3b8;margin-bottom:4px;">❌ Skills Missing</div>
      {tags_html(r['skills_missing'], miss=True)}
    </div>
  </div>
  {"<div class='ai-box'>" + r['summary'] + "</div>" if r.get('summary') else ""}
</div>
""", unsafe_allow_html=True)

    with st.expander("📋 Full AI Analysis"):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**💪 Strengths**")
            for s in r.get("strengths", []): st.markdown(f"- {s}")
        with c2:
            st.markdown("**⚠️ Weaknesses**")
            for w in r.get("weaknesses", []): st.markdown(f"- {w}")
        st.markdown("**🎙️ Interview Questions**")
        for i, q in enumerate(r.get("interview_questions", []), 1):
            st.markdown(f"{i}. *{q}*")
        if r.get("raw_text_preview"):
            st.markdown("**📄 Extracted Text Preview**")
            st.code(r["raw_text_preview"][:400], language=None)


def show_results(results):
    if not results:
        st.warning("No results to display.")
        return

    hires    = sum(1 for r in results if r["recommendation"] == "Hire")
    consider = sum(1 for r in results if r["recommendation"] == "Consider")
    rejects  = sum(1 for r in results if r["recommendation"] == "Reject")
    avg      = sum(r["score"] for r in results) / len(results)

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Candidates", len(results))
    c2.metric("✅ Hire",     hires)
    c3.metric("🟡 Consider", consider)
    c4.metric("❌ Reject",   rejects)
    c5.metric("Avg Score",  f"{avg:.1f}/100")

    st.divider()
    st.subheader("🏆 Candidate Leaderboard")

    df = pd.DataFrame([{
        "Rank":            f"#{i+1}",
        "Name":            r["name"],
        "Score":           r["score"],
        "Verdict":         r["recommendation"],
        "Mode":            HIRING_MODES.get(r.get("hiring_mode",""),{}).get("label",""),
        "Experience":      ("Fresh" if r["experience_years"] == 0
                            and r.get("hiring_mode") == "fresh"
                            else f"{r['experience_years']:.0f} yrs"),
        "Education":       r.get("education_level","").title(),
        "Role":            r["detected_role"].replace("-"," ").title(),
        "Skills ✅":       len(r["skills_matched"]),
        "Skills ❌":       len(r["skills_missing"]),
    } for i, r in enumerate(results)])

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("🌟 Top Candidate")
    render_candidate(results[0], rank=1, is_top=True)

    if len(results) > 1:
        st.divider()
        st.subheader("👥 All Candidates")
        tabs = st.tabs([f"#{i+1} {r['name']}" for i, r in enumerate(results)])
        for tab, (i, r) in zip(tabs, enumerate(results)):
            with tab:
                render_candidate(r, rank=i+1, is_top=(i == 0))

    st.divider()
    export = pd.DataFrame([{
        "Name": r["name"], "Score": r["score"],
        "Recommendation": r["recommendation"],
        "Hiring Mode": r.get("hiring_mode",""),
        "Experience (yrs)": r["experience_years"],
        "Education": r.get("education_level",""),
        "Role": r["detected_role"],
        "Skills Matched": ", ".join(r["skills_matched"]),
        "Skills Missing": ", ".join(r["skills_missing"]),
        "Summary": r["summary"],
    } for r in results])
    st.download_button(
        "📥 Download Results CSV",
        export.to_csv(index=False).encode(),
        "recruitment_results.csv", "text/csv"
    )


# ═══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ═══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.header("⚙️ Configuration")

    st.subheader("📋 Job Description")
    jd_text = st.text_area(
        "Paste the full job description",
        height=200,
        placeholder=(
            "e.g. We are looking for a Database Administrator "
            "with Oracle, SQL Server, query optimization...\n\n"
            "Or: Fresh graduate position for Junior SQL Developer..."
        ),
    )

    st.subheader("👤 Candidate Type")
    hiring_mode_label = st.radio(
        "Who are you hiring?",
        ["Auto-detect from JD",
         "Fresh Graduate / Entry Level",
         "Mid-Level (1–3 yrs)",
         "Experienced (3+ yrs)"],
        index=0,
    )
    MODE_MAP = {
        "Auto-detect from JD":         "auto",
        "Fresh Graduate / Entry Level": "fresh",
        "Mid-Level (1–3 yrs)":         "mid",
        "Experienced (3+ yrs)":        "experienced",
    }
    hiring_mode = MODE_MAP[hiring_mode_label]

    if jd_text.strip():
        jd_preview = parse_job_description(jd_text, hiring_mode)
        with st.expander("📊 Parsed JD", expanded=True):
            st.write(f"**Role:** {jd_preview['preferred_role'].replace('-',' ').title()}")
            cfg = jd_preview.get("mode_cfg", {})
            st.write(f"**Mode:** {cfg.get('label', hiring_mode)}")
            min_e = jd_preview["min_experience"]
            st.write(f"**Min Exp:** {'None (fresh hire)' if min_e == 0 else str(int(min_e)) + ' yrs'}")
            if jd_preview["required_skills"]:
                st.write(f"**Skills ({len(jd_preview['required_skills'])}):**")
                st.markdown(tags_html(jd_preview["required_skills"]), unsafe_allow_html=True)
            else:
                st.caption("No specific skills detected")

    if hiring_mode != "auto":
        cfg = HIRING_MODES[hiring_mode]
        with st.expander("⚖️ Scoring Weights"):
            lbl = "Education" if hiring_mode == "fresh" else "Experience"
            st.write(f"Skills: **{int(cfg['skill_weight']*100)}%**")
            st.write(f"Semantic: **{int(cfg['sem_weight']*100)}%**")
            st.write(f"{lbl}: **{int(cfg['exp_weight']*100)}%**")
            st.write(f"Role: **{int(cfg['role_weight']*100)}%**")

    st.divider()
    st.caption("RecruitIQ v3.0")


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN TABS
# ═══════════════════════════════════════════════════════════════════════════════
st.title("🎯 RecruitIQ")
st.caption("AI Recruitment Assistant · Any Role · Any Experience Level · Batch Processing")
st.divider()

tab_upload, tab_folder, tab_connect, tab_chat = st.tabs([
    "📄 Upload Resumes",
    "📂 Process Folder",
    "📁 Connect CVs",
    "💬 HR Assistant",
])

# ── Tab 1: Upload ─────────────────────────────────────────────────────────────
with tab_upload:
    if not jd_text.strip():
        st.info("👈 Paste a job description in the sidebar first.")
    else:
        uploaded = st.file_uploader(
            "Upload PDF or DOCX resume files",
            type=["pdf", "docx"],
            accept_multiple_files=True,
        )
        if st.button("🚀 Analyze Candidates", type="primary",
                     disabled=not uploaded, key="btn_upload"):
            results = []
            prog    = st.progress(0)
            status  = st.empty()

            for i, f in enumerate(uploaded):
                prog.progress(int(i / len(uploaded) * 100), text=f"Analyzing {f.name}…")
                status.info(f"⏳ Processing **{f.name}**…")
                try:
                    results.append(process_resume(f.read(), f.name, jd_text, hiring_mode))
                except Exception as e:
                    results.append({
                        "name": Path(f.name).stem, "filename": f.name,
                        "score": 0, "recommendation": "Reject",
                        "skills_matched": [], "skills_missing": [],
                        "experience_years": 0, "education_level": "unknown",
                        "detected_role": "unknown", "hiring_mode": hiring_mode,
                        "score_breakdown": {}, "strengths": [], "weaknesses": [str(e)],
                        "interview_questions": [], "summary": f"Error: {e}",
                        "raw_text_preview": "", "error": str(e),
                    })

            prog.progress(100, text="Done!")
            status.empty()
            prog.empty()
            st.session_state.results = sorted(results, key=lambda x: x["score"], reverse=True)
            st.rerun()

        if st.session_state.results:
            show_results(st.session_state.results)
        elif not uploaded:
            st.info("Upload one or more resumes above, then click **Analyze Candidates**.")

# ── Tab 2: Folder ─────────────────────────────────────────────────────────────
with tab_folder:
    st.markdown("### 📂 Batch Process a Folder")
    st.markdown("Enter a folder path — RecruitIQ scans all PDF and DOCX files inside it automatically.")

    if not jd_text.strip():
        st.info("👈 Paste a job description in the sidebar first.")
    else:
        folder_path = st.text_input(
            "Folder path",
            placeholder=r"e.g.  C:\Users\HR\New CVs   or   /home/hr/resumes",
        )

        if folder_path.strip():
            p = Path(folder_path.strip())
            if p.exists() and p.is_dir():
                found = list(p.glob("*.pdf")) + list(p.glob("*.docx")) + list(p.glob("*.doc"))
                st.success(f"✅ {len(found)} resume file(s) found in folder")
            elif p.exists():
                st.error("That path is a file, not a folder.")
                found = []
            else:
                st.error("Folder not found — check the path.")
                found = []

            if st.button("📂 Process Folder", type="primary",
                         disabled=not (folder_path.strip() and found), key="btn_folder"):
                results = []
                prog   = st.progress(0)
                status = st.empty()

                for i, f in enumerate(found):
                    prog.progress(int(i / len(found) * 100), text=f"Analyzing {f.name}…")
                    status.info(f"⏳ Processing **{f.name}**…")
                    try:
                        results.append(process_resume_from_path(str(f), jd_text, hiring_mode))
                    except Exception as e:
                        results.append({
                            "name": f.stem, "filename": f.name,
                            "score": 0, "recommendation": "Reject",
                            "skills_matched": [], "skills_missing": [],
                            "experience_years": 0, "education_level": "unknown",
                            "detected_role": "unknown", "hiring_mode": hiring_mode,
                            "score_breakdown": {}, "strengths": [], "weaknesses": [str(e)],
                            "interview_questions": [], "summary": f"Error: {e}",
                            "raw_text_preview": "", "error": str(e),
                        })

                prog.progress(100, text="Done!")
                status.empty()
                prog.empty()
                show_results(sorted(results, key=lambda x: x["score"], reverse=True))
        else:
            st.markdown("""
**Tips for folder processing:**
- Windows path: `C:\\HR\\Resumes\\New CVs`
- Mac/Linux path: `/home/hr/resumes`
- New CVs dropped into the folder are picked up on next click
- Supports PDF and DOCX
            """)

# ── Tab 3: Connect CVs ────────────────────────────────────────────────────────
with tab_connect:
    render_cv_connector()

# ── Tab 4: HR Assistant ───────────────────────────────────────────────────────
with tab_chat:
    render_hr_chatbot()