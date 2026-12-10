import streamlit as st
from core.parser import extract_text_from_file
from core.gemini_service import customize_resume
from core.exporter import markdown_to_docx_bytes

st.set_page_config(page_title="AI Resume Customizer", page_icon="📄", layout="wide")

st.title("📄 AI Resume Customizer (Gemini API)")
st.caption("Upload your standard resume and a Job Description (PDF, DOCX, or TXT) to generate an ATS-tailored version.")

with st.sidebar:
    st.header("Customization Settings")
    tailoring_level = st.selectbox(
        "Tailoring Intensity",
        [
            "Conservative (Keep wording close)",
            "Balanced (ATS Optimized)",
            "Aggressive (Full keyword & impact rewrite)",
        ],
        index=1,
    )
    include_cover_letter = st.checkbox("Also generate a tailored Cover Letter", value=False)

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Your Standard Resume")
    uploaded_resume = st.file_uploader("Upload Resume (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"], key="resume_up")
    pasted_resume = st.text_area("Or paste resume text directly", height=220, placeholder="Paste your resume here...")

with col2:
    st.subheader("2. Target Job Description")
    uploaded_jd = st.file_uploader("Upload Job Description (PDF, DOCX, or TXT)", type=["pdf", "docx", "txt"], key="jd_up")
    pasted_jd = st.text_area("Or paste JD text directly", height=220, placeholder="Paste the job description here...")

if st.button("✨ Customize Resume", type="primary", use_container_width=True):
    resume_text = extract_text_from_file(uploaded_resume) if uploaded_resume else pasted_resume.strip()
    jd_text = extract_text_from_file(uploaded_jd) if uploaded_jd else pasted_jd.strip()

    if not resume_text:
        st.error("Please upload a resume file or paste your resume text.")
    elif not jd_text:
        st.error("Please upload a Job Description file or paste the JD text.")
    else:
        with st.spinner("Analyzing JD and tailoring your resume with Gemini..."):
            try:
                result = customize_resume(
                    resume_text=resume_text,
                    job_description=jd_text,
                    tailoring_level=tailoring_level,
                    include_cover_letter=include_cover_letter,
                )
                st.session_state["result"] = result
            except Exception as e:
                st.error(f"Error: {e}")

if "result" in st.session_state:
    res = st.session_state["result"]
    st.success(f"Done! Tailored using `{res['model_used']}`.")
    st.divider()

    tab_names = ["📝 Tailored Resume", "📊 ATS Match Report"]
    if res["cover_letter"]:
        tab_names.append("✉️ Cover Letter")

    tabs = st.tabs(tab_names)

    with tabs[0]:
        st.markdown(res["tailored_resume"])
        d_col1, d_col2 = st.columns(2)
        with d_col1:
            st.download_button(
                label="⬇️ Download as Word (.docx)",
                data=markdown_to_docx_bytes(res["tailored_resume"]),
                file_name="tailored_resume.docx",
                mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                use_container_width=True,
            )
        with d_col2:
            st.download_button(
                label="⬇️ Download as Markdown (.md)",
                data=res["tailored_resume"],
                file_name="tailored_resume.md",
                mime="text/markdown",
                use_container_width=True,
            )

    with tabs[1]:
        st.markdown(res["ats_report"])

    if res["cover_letter"]:
        with tabs[2]:
            st.markdown(res["cover_letter"])