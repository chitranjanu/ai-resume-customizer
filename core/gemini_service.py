import os
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types
from google.genai.errors import APIError

load_dotenv()

DEFAULT_MODELS = ["gemini-4-hydrogen", "gemini-3.5-flash-lite", "gemini-3.8-flash"]
MODEL_LIST = [
    m.strip()
    for m in os.getenv("GEMINI_MODELS", ",".join(DEFAULT_MODELS)).split(",")
    if m.strip()
]

SYSTEM_INSTRUCTION = """
You are an expert Technical Recruiter and ATS (Applicant Tracking System) Resume Specialist.
Your job is to customize a candidate's resume to align strongly with a target Job Description (JD).

Strict Rules:
1. NEVER fabricate employers, job titles, degrees, certifications, or metrics that do not exist in the original resume.
2. Reframe existing bullet points using strong action verbs and exact keywords/terminology from the JD where truthful.
3. Prioritize relevant skills and experience at the top of each section.
4. Keep formatting clean and ATS-friendly using standard Markdown (# for Name, ## for Section Headers, ### for Roles, - for bullet points).
"""


def _generate_with_fallback(client: genai.Client, prompt: str) -> tuple[str, str]:
    """Tries each model in MODEL_LIST with retries on 503/429 errors."""
    last_error = None

    for model_id in MODEL_LIST:
        for attempt in range(2):  # Up to 2 attempts per model
            try:
                response = client.models.generate_content(
                    model=model_id,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        temperature=0.3,
                    ),
                )
                return (response.text or ""), model_id
            except APIError as e:
                last_error = e
                # Retry or fall back on temporary server overload (503) or rate limit (429)
                if getattr(e, "code", None) in (429, 503):
                    time.sleep(2 * (attempt + 1))
                    continue
                raise  # Re-raise auth or invalid request errors immediately

    raise RuntimeError(
        f"All configured models ({', '.join(MODEL_LIST)}) are currently busy. Last error: {last_error}"
    )


def customize_resume(
    resume_text: str,
    job_description: str,
    tailoring_level: str = "Balanced (ATS Optimized)",
    include_cover_letter: bool = False,
) -> dict:
    if not os.getenv("GEMINI_API_KEY"):
        raise ValueError("GEMINI_API_KEY is missing. Check your .env file.")

    client = genai.Client()

    cover_letter_prompt = (
        "\n\n### SECTION 3: COVER LETTER\nWrite a concise, 3-paragraph tailored cover letter for this role."
        if include_cover_letter
        else ""
    )

    prompt = f"""
Tailoring Intensity: {tailoring_level}

---
ORIGINAL RESUME:
{resume_text}

---
TARGET JOB DESCRIPTION:
{job_description}

---
Provide your response strictly separated by these exact markers:

<<<ATS_REPORT>>>
Provide:
- **Estimated ATS Match Score (Before -> After)**
- **Matched Keywords**
- **Missing / Gap Keywords** (skills in the JD not found in the resume)
- **Key Changes Made** (3-5 concise bullets)

<<<TAILORED_RESUME>>>
Provide the complete, ready-to-use customized resume in clean Markdown.
{f"<<<COVER_LETTER>>>{cover_letter_prompt}" if include_cover_letter else ""}
"""

    try:
        raw_text, model_used = _generate_with_fallback(client, prompt)
    finally:
        client.close()

    ats_report = ""
    tailored_resume = raw_text
    cover_letter = ""

    if "<<<ATS_REPORT>>>" in raw_text and "<<<TAILORED_RESUME>>>" in raw_text:
        after_ats = raw_text.split("<<<ATS_REPORT>>>", 1)[1]
        ats_report, remainder = after_ats.split("<<<TAILORED_RESUME>>>", 1)

        if "<<<COVER_LETTER>>>" in remainder:
            tailored_resume, cover_letter = remainder.split("<<<COVER_LETTER>>>", 1)
        else:
            tailored_resume = remainder

    return {
        "ats_report": ats_report.strip(),
        "tailored_resume": tailored_resume.strip(),
        "cover_letter": cover_letter.strip(),
        "model_used": model_used,
    }