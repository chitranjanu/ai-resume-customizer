import gradio as gr
from core.parser import extract_text_from_file
from core.gemini_service import customize_resume
from core.exporter import markdown_to_docx_file


def run_customizer(resume_file, pasted_resume, jd_file, pasted_jd, tailoring_level, include_cover_letter):
    try:
        resume_text = extract_text_from_file(resume_file) if resume_file else (pasted_resume or "").strip()
        jd_text = extract_text_from_file(jd_file) if jd_file else (pasted_jd or "").strip()

        if not resume_text:
            raise gr.Error("Please upload a resume file or paste your resume text.")
        if not jd_text:
            raise gr.Error("Please upload a Job Description file or paste the JD text.")

        result = customize_resume(
            resume_text=resume_text,
            job_description=jd_text,
            tailoring_level=tailoring_level,
            include_cover_letter=include_cover_letter,
        )

        docx_path = markdown_to_docx_file(result["tailored_resume"])
        cover_letter_out = result["cover_letter"] or "*Cover letter generation was not enabled.*"
        status_msg = f"**Completed using:** `{result['model_used']}`"

        return status_msg, result["tailored_resume"], result["ats_report"], cover_letter_out, docx_path

    except Exception as e:
        raise gr.Error(str(e))


with gr.Blocks(title="AI Resume Customizer", theme=gr.themes.Soft()) as demo:
    gr.Markdown("# 📄 AI Resume Customizer (Gemini API)")
    gr.Markdown("Upload your resume and Job Description (PDF, DOCX, TXT) to get an ATS-optimized resume and `.docx` download.")

    with gr.Row():
        with gr.Column():
            resume_file = gr.File(label="Upload Resume (PDF, DOCX, TXT)", file_types=[".pdf", ".docx", ".txt"], type="filepath")
            pasted_resume = gr.Textbox(label="Or Paste Resume Text", lines=8, placeholder="Paste your resume here...")
        with gr.Column():
            jd_file = gr.File(label="Upload Job Description (PDF, DOCX, TXT)", file_types=[".pdf", ".docx", ".txt"], type="filepath")
            pasted_jd = gr.Textbox(label="Or Paste Job Description Text", lines=8, placeholder="Paste the JD here...")

    with gr.Row():
        tailoring_level = gr.Dropdown(
            choices=[
                "Conservative (Keep wording close)",
                "Balanced (ATS Optimized)",
                "Aggressive (Full keyword & impact rewrite)",
            ],
            value="Balanced (ATS Optimized)",
            label="Tailoring Intensity",
        )
        include_cover_letter = gr.Checkbox(label="Generate Tailored Cover Letter", value=False)

    submit_btn = gr.Button("✨ Customize Resume", variant="primary")
    status_output = gr.Markdown()

    with gr.Tabs():
        with gr.Tab("📝 Tailored Resume"):
            tailored_output = gr.Markdown()
            download_file = gr.File(label="Download Tailored Resume (.docx)")
        with gr.Tab("📊 ATS Match Report"):
            ats_output = gr.Markdown()
        with gr.Tab("✉️ Cover Letter"):
            cover_letter_output = gr.Markdown()

    submit_btn.click(
        fn=run_customizer,
        inputs=[resume_file, pasted_resume, jd_file, pasted_jd, tailoring_level, include_cover_letter],
        outputs=[status_output, tailored_output, ats_output, cover_letter_output, download_file],
    )

if __name__ == "__main__":
    demo.launch(share=True)