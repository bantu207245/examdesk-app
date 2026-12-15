import os
import re
import base64
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types

# ==============================================================================
# AAPKI GEMINI API KEY YAHAN PERMANENT SAVE HAI
GEMINI_API_KEY = st.secrets["GEMINI_API_KEY"]

# ==============================================================================

try:
    from fpdf import FPDF
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

st.set_page_config(
    page_title="ExamDesk Turbo - Handwritten PYQ Notes & 100 MCQs",
    page_icon="📖",
    layout="wide"
)

NOTES_DIR = "saved_notes"
os.makedirs(NOTES_DIR, exist_ok=True)


def get_custom_bg_css():
    for local_name in ["study_bg.jpg", "study_bg.png", "study_bg.jpeg"]:
        if os.path.exists(local_name):
            with open(local_name, "rb") as img_file:
                encoded = base64.b64encode(img_file.read()).decode()
                ext = local_name.split(".")[-1]
                return (
                    f'background-image: linear-gradient(rgba(15, 23, 42, 0.65), '
                    f'rgba(30, 27, 24, 0.75)), url("data:image/{ext};base64,{encoded}"); '
                    f'background-size: cover; background-position: center; background-attachment: fixed;'
                )
    return """
        background-color: #1e1b18;
        background-image:
            radial-gradient(at 15% 20%, rgba(180, 83, 9, 0.28) 0px, transparent 50%),
            radial-gradient(at 85% 15%, rgba(30, 58, 138, 0.35) 0px, transparent 50%),
            radial-gradient(at 50% 85%, rgba(15, 118, 110, 0.25) 0px, transparent 55%),
            linear-gradient(135deg, #0f172a 0%, #1c1917 50%, #1e293b 100%);
    """


bg_css = get_custom_bg_css()

st.markdown(f"""
    <style>
    @import url('https://googleapis.com');

    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header {{visibility: hidden;}}

    .stApp {{
        {bg_css}
        font-family: 'Poppins', sans-serif;
    }}

    .block-container {{
        max-width: 1020px;
        padding-top: 1.4rem;
        padding-bottom: 3rem;
    }}

    .study-navbar {{
        background: rgba(255, 255, 255, 0.12);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(255, 255, 255, 0.22);
        border-radius: 14px;
        padding: 13px 24px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
        color: #ffffff;
    }}
    .brand-title {{
        font-size: 22px;
        font-weight: 700;
        letter-spacing: 0.3px;
    }}
    .nav-badge {{
        background: rgba(251, 191, 36, 0.22);
        border: 1px solid #fbbf24;
        color: #fde68a;
        padding: 5px 14px;
        border-radius: 20px;
        font-size: 13px;
        font-weight: 600;
    }}

    .hero-card {{
        background: rgba(255, 253, 248, 0.97);
        border-radius: 18px;
        overflow: hidden;
        box-shadow: 0 20px 45px rgba(0, 0, 0, 0.38);
        border: 1px solid rgba(255, 255, 255, 0.65);
        margin-bottom: 18px;
        display: flex;
        flex-wrap: wrap;
    }}
    .hero-book-side {{
        flex: 1 1 300px;
        min-height: 210px;
        background: linear-gradient(135deg, #1e3a8a 0%, #0f172a 100%);
        padding: 24px;
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        color: #ffffff;
    }}
    .book-icon-box {{
        font-size: 54px;
        line-height: 1;
        filter: drop-shadow(0 6px 12px rgba(0,0,0,0.4));
    }}
    .hero-quote {{
        font-size: 14.5px;
        font-weight: 600;
        line-height: 1.5;
        color: #fde68a;
    }}
    .hero-content-side {{
        flex: 1.5 1 430px;
        padding: 26px 30px;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }}
    .hero-heading {{
        color: #1e293b;
        font-size: 25px;
        font-weight: 700;
        margin: 0 0 8px 0;
        line-height: 1.3;
    }}
    .hero-sub {{
        color: #475569;
        font-size: 14.5px;
        margin: 0;
        line-height: 1.6;
    }}

    div[data-testid="stTextInput"] {{
        background: rgba(255, 253, 248, 0.98);
        padding: 16px 22px 18px 22px;
        border-radius: 16px;
        box-shadow: 0 12px 30px rgba(0, 0, 0, 0.25);
        margin-bottom: 10px;
    }}
    div[data-testid="stTextInput"] label {{
        color: #1e3a8a !important;
        font-weight: 700 !important;
        font-size: 16px !important;
    }}
    div[data-testid="stTextInput"] input {{
        font-size: 18px !important;
        padding: 13px 16px !important;
        border-radius: 10px !important;
        border: 2px solid #cbd5e1 !important;
        background-color: #ffffff !important;
        color: #0f172a !important;
    }}
    div[data-testid="stTextInput"] input:focus {{
        border-color: #1d4ed8 !important;
        box-shadow: 0 0 0 3px rgba(29, 78, 216, 0.18) !important;
    }}

    div[data-testid="stRadio"] {{
        background: rgba(255, 253, 248, 0.96);
        padding: 10px 20px;
        border-radius: 12px;
        margin-bottom: 12px;
    }}
    div[data-testid="stRadio"] label {{
        color: #1e293b !important;
        font-weight: 600 !important;
    }}

    div.stButton > button[kind="primary"] {{
        background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 100%) !important;
        color: #ffffff !important;
        font-size: 18px !important;
        font-weight: 600 !important;
        padding: 14px 24px !important;
        border-radius: 12px !important;
        border: none !important;
        box-shadow: 0 10px 25px rgba(37, 99, 235, 0.45) !important;
        transition: transform 0.15s ease !important;
    }}
    div.stButton > button[kind="primary"]:hover {{
        transform: translateY(-2px) !important;
    }}
    </style>
""", unsafe_allow_html=True)


def generate_with_fallback(api_key, system_prompt, user_prompt):
    client = genai.Client(api_key=api_key)
    models_to_try = ["gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash"]
    last_error = None
    for model_name in models_to_try:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    temperature=0.35,
                ),
            )
            if response and response.text:
                return response.text
        except Exception as e:
            last_error = e
            continue
    raise RuntimeError(f"API Error: {last_error}")


def format_inline_handwritten(text):
    return re.sub(
        r"\*\*(.+?)\*\*",
        r'<span class="highlighter">\1</span>',
        text
    )


def create_handwritten_notebook_html(title, content_md):
    escaped = (
        content_md.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )

    html_lines = []
    for line in escaped.split("\n"):
        stripped = line.strip()
        if stripped.startswith("### "):
            heading_text = stripped[4:].replace("**", "")
            html_lines.append(f'<h3 class="green-pen">✍️ {heading_text}</h3>')
        elif stripped.startswith("## "):
            heading_text = stripped[3:].replace("**", "")
            html_lines.append(f'<h2 class="red-pen">📌 {heading_text}</h2>')
        elif stripped.startswith("# "):
            heading_text = stripped[2:].replace("**", "")
            html_lines.append(f'<h2 class="red-pen">{heading_text}</h2>')
        elif stripped.startswith("- ") or stripped.startswith("* "):
            item_html = format_inline_handwritten(stripped[2:])
            html_lines.append(f'<div class="bullet-line">➔ {item_html}</div>')
        elif stripped.startswith("**सही उत्तर:**"):
            ans_html = stripped.replace("**", "")
            html_lines.append(f'<div class="ans-pen">✅ {ans_html}</div>')
        elif stripped.startswith("**व्याख्या"):
            exp_html = format_inline_handwritten(stripped)
            html_lines.append(f'<div class="solution-box">💡 {exp_html}</div>')
        elif stripped == "":
            html_lines.append('<div class="blank-line"></div>')
        else:
            para_html = format_inline_handwritten(stripped)
            html_lines.append(f'<p class="blue-pen">{para_html}</p>')

    body_html = "\n".join(html_lines)
    today_str = datetime.now().strftime("%d / %m / %Y")

    return f"""<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<title>{title} - Handwritten Exam Notes</title>
<link rel="preconnect" href="https://googleapis.com">
<link rel="preconnect" href="https://gstatic.com" crossorigin>
<link href="https://googleapis.com" rel="stylesheet">
<style>
  * {{
    box-sizing: border-box;
  }}
  body {{
    margin: 0;
    padding: 16px 10px;
    background-color: transparent;
    font-family: 'Kalam', 'Nirmala UI', cursive, sans-serif;
  }}
  .notebook-page {{
    position: relative;
    max-width: 920px;
    margin: 0 auto;
    background-color: #fffdf7;
    background-image: repeating-linear-gradient(
      to bottom,
      transparent 0px,
      transparent 33px,
      #cbd5e1 34px
    );
    background-position: 0 24px;
    padding: 30px 36px 48px 88px;
    border-radius: 10px;
    box-shadow: 0 18px 40px rgba(0, 0, 0, 0.35), 0 0 0 1px #d6d3d1;
    color: #1e3a8a;
    font-size: 20px;
    line-height: 34px;
  }}
  .notebook-page::before {{
    content: "";
    position: absolute;
    top: 0;
    bottom: 0;
    left: 66px;
    width: 4px;
    border-left: 1.5px solid #ef4444;
    border-right: 1.5px solid #ef4444;
  }}
  .hole {{
    position: absolute;
    left: 22px;
    width: 22px;
    height: 22px;
    background: #334155;
    border-radius: 50%;
    box-shadow: inset 0 2px 5px rgba(0,0,0,0.55);
  }}
  .hole-1 {{ top: 75px; }}
  .hole-2 {{ top: 410px; }}
  .hole-3 {{ top: 745px; }}

  .top-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 2.5px solid #ef4444;
    padding-bottom: 10px;
    margin-bottom: 22px;
    gap: 12px;
  }}
  .topic-title {{
    font-size: 29px;
    font-weight: 700;
    color: #b91c1c;
    margin: 0;
    line-height: 36px;
    text-decoration: underline wavy #dc2626;
    text-underline-offset: 6px;
  }}
  .date-box {{
    border: 2px solid #ef4444;
    border-radius: 6px;
    padding: 4px 12px;
    font-size: 16px;
    line-height: 22px;
    color: #b91c1c;
    background: #fffaf0;
    white-space: nowrap;
  }}
  .red-pen {{
    color: #b91c1c;
    font-size: 24px;
    font-weight: 700;
    margin: 24px 0 8px 0;
    line-height: 34px;
    border-bottom: 2px dashed #dc2626;
    display: inline-block;
  }}
  .green-pen {{
    color: #15803d;
    font-size: 21px;
    font-weight: 700;
    margin: 16px 0 4px 0;
    line-height: 34px;
  }}
  .blue-pen {{
    color: #1e3a8a;
    margin: 0;
    line-height: 34px;
  }}
  .bullet-line {{
    color: #1e3a8a;
    margin: 0;
    padding-left: 8px;
    line-height: 34px;
  }}
  .ans-pen {{
    color: #15803d;
    font-weight: 700;
    margin: 2px 0;
    line-height: 34px;
  }}
  .solution-box {{
    background: rgba(254, 249, 195, 0.65);
    border-left: 3px solid #16a34a;
    padding: 4px 12px;
    margin: 4px 0 14px 0;
    color: #1f2937;
    border-radius: 0 6px 6px 0;
    line-height: 34px;
  }}
  .highlighter {{
    background: linear-gradient(
      104deg,
      rgba(254, 240, 138, 0) 0.9%,
      rgba(254, 240, 138, 1) 2.4%,
      rgba(254, 240, 138, 0.85) 97%,
      rgba(254, 240, 138, 0) 99%
    );
    padding: 0 5px;
    border-radius: 3px;
    font-weight: 700;
    color: #0f172a;
  }}
  .blank-line {{
    height: 17px;
  }}
  @media print {{
    body {{
      background: #ffffff;
      padding: 0;
    }}
    .notebook-page {{
      box-shadow: none;
      border: 1px solid #d1d5db;
      max-width: 100%;
    }}
    .hole {{
      background: #e5e7eb;
    }}
  }}
</style>
</head>
<body>
  <div class="notebook-page">
    <div class="hole hole-1"></div>
    <div class="hole hole-2"></div>
    <div class="hole hole-3"></div>
    <div class="top-header">
      <div>
        <h1 class="topic-title">✍️ {title}</h1>
        <div style="font-size:16px; color:#374151; line-height:24px; margin-top:4px;">
          Previous Year Exam (PYQ) Handwritten Notes & Solved MCQs
        </div>
      </div>
      <div class="date-box">
        <div><b>Date:</b> {today_str}</div>
        <div><b>Target:</b> PYQ Exam</div>
      </div>
    </div>
    {body_html}
  </div>
</body>
</html>"""


def sanitize_for_pdf(text):
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "").replace("`", "")
    text = "".join(ch for ch in text if ord(ch) <= 0xFFFF and ch not in "\u200b\u200c\u200d\ufeff")
    safe_lines = []
    for line in text.split("\n"):
        words = line.split(" ")
        fixed_words = []
        for w in words:
            if len(w) > 50:
                fixed_words.extend([w[i:i+50] for i in range(0, len(w), 50)])
            else:
                fixed_words.append(w)
        safe_lines.append(" ".join(fixed_words))
    return "\n".join(safe_lines)


def create_pdf_bytes(title, content_md):
    if not PDF_AVAILABLE:
        return None
    try:
        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.set_margins(left=14, top=15, right=14)
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()

        font_paths = [
            r"C:\Windows\Fonts\Nirmala.ttf",
            r"C:\Windows\Fonts\mangal.ttf",
            r"C:\Windows\Fonts\arial.ttf",
        ]
        loaded_font = False
        for path in font_paths:
            if os.path.exists(path):
                try:
                    pdf.add_font("HindiFont", "", path)
                    pdf.set_font("HindiFont", size=11)
                    loaded_font = True
                    break
                except Exception:
                    continue

        if not loaded_font:
            pdf.set_font("Helvetica", size=11)

        try:
            pdf.set_text_shaping(True)
        except Exception:
            pass

        clean_title = sanitize_for_pdf(title)
        clean_text = sanitize_for_pdf(content_md)
        if not loaded_font:
            clean_title = clean_title.encode("latin-1", "replace").decode("latin-1")
            clean_text = clean_text.encode("latin-1", "replace").decode("latin-1")

        usable_width = pdf.w - pdf.l_margin - pdf.r_margin
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(usable_width, 7, f"TOPIC: {clean_title}\n" + "-" * 45 + "\n", wrapmode="CHAR")

        for line in clean_text.split("\n"):
            pdf.set_x(pdf.l_margin)
            if line.strip() == "":
                pdf.ln(3)
            else:
                try:
                    pdf.multi_cell(usable_width, 6.5, line, wrapmode="CHAR")
                except Exception:
                    fallback_line = line.encode("ascii", "ignore").decode("ascii").strip()
                    if fallback_line:
                        pdf.set_x(pdf.l_margin)
                        pdf.multi_cell(usable_width, 6.5, fallback_line, wrapmode="CHAR")

        return bytes(pdf.output())
    except Exception:
        return None


# ======================== STUDY WEBSITE INTERFACE ========================
st.markdown("""
    <div class="study-navbar">
        <div class="brand-title">📖 ExamDesk Turbo PYQ Portal</div>
        <div class="nav-badge">⚡ 5x Super-Fast Parallel Engine</div>
    </div>

    <div class="hero-card">
        <div class="hero-book-side">
            <div class="book-icon-box">📚✍️</div>
            <div class="hero-quote">“सही दिशा और Previous Year Pattern के साथ की गई पढ़ाई ही सफलता की कुंजी है।”</div>
        </div>
        <div class="hero-content-side">
            <h1 class="hero-heading">अपना Topic डालें और सेकंडों में Handwritten Notes पाएं</h1>
            <p class="hero-sub">
                यहाँ आपको किसी भी विषय के <b>Previous Year Exams (PYQ)</b> पर आधारित विस्तृत हैंडरिटन नोट्स, 
                ऐतिहासिक पृष्ठभूमि, करंट अफेयर्स, 25 वन-लाइनर्स और <b>100 Solved MCQs</b> एक असली कॉपी के पन्ने पर मिलते हैं।
            </p>
        </div>
    </div>
""", unsafe_allow_html=True)

topic = st.text_input(
    "📚 विषय और टॉपिक का नाम लिखें:",
    placeholder="उदाहरण: 1857 की क्रांति, मौलिक अधिकार (Fundamental Rights), हरियाणा की नदियाँ, या रेलवे बजट..."
)

speed_mode = st.radio(
    "⚡ Speed & Question Mode चुनें:",
    [
        "🔥 Full Pack: Complete Notes + 100 PYQ MCQs (~15–20 Sec Parallel)",
        "⚡ Super-Fast: Complete Notes + 50 PYQ MCQs (~8–10 Sec Parallel)"
    ],
    horizontal=True
)

if "final_content" not in st.session_state:
    st.session_state["final_content"] = ""
if "saved_topic" not in st.session_state:
    st.session_state["saved_topic"] = ""

if st.button("🚀 सुपर-फास्ट Handwritten Notes तैयार करें", type="primary", use_container_width=True):
    if not topic.strip():
        st.warning("⚠️ कृपया ऊपर बॉक्स में टॉपिक का नाम लिखें।")
    else:
        start_time = datetime.now()
        try:
            clean_topic = topic.strip()
            api_key = GEMINI_API_KEY.strip()
            system_prompt = (
                "You are an expert Indian Competitive Exam topper and author of Pinnacle-style PYQ handwritten notes "
                "(for SSC, Railway, HSSC, UPSC EPFO, and State PCS exams). "
                "Write strictly in clear Hindi (Devanagari script) with important English technical terms in brackets. "
                "Keep explanations crisp, accurate, and high-yield without unnecessary fluff."
            )

            tasks = []

            notes_prompt = f"""
Topic: **{clean_topic}**
Language: **Hindi (Devanagari)**

Create comprehensive, exam-oriented handwritten-style study notes strictly based on Indian Competitive Exams (SSC, Railway, HSSC, State PCS) Previous Year Question (PYQ) patterns:

## 1. Previous Year Exam (PYQ) Pattern & Important Sub-Topics
- Explain what type of questions are repeatedly asked from '{clean_topic}' in previous year competitive exams and which facts examiners target most.

## 2. Detailed Handwritten Notes (Historical Background + Complete Theory)
- Cover the complete topic in depth with structured subheadings (`###`) and crisp bullet points (`-`).
- Wrap the most important dates, names, articles, amendments, and exam facts in **double asterisks** so they get highlighted with a yellow highlighter pen.

## 3. Topic से जुड़े Latest Current Affairs
- Include important recent current affairs, government schemes, reports, or updates connected to '{clean_topic}'.

## 4. 25 Most Repeated PYQ One-Liners
- Write 25 direct, high-yield one-liner facts frequently asked in previous year exam papers.
"""
            tasks.append((0, "Detailed Notes & One-Liners", notes_prompt))

            if "100 PYQ MCQs" in speed_mode:
                batch_specs = [
                    (1, 25, "Core concepts, basic definitions, and most repeated direct PYQs"),
                    (26, 50, "Important dates, articles, amendments, personalities, and locations"),
                    (51, 75, "Statement-based questions, match-the-following, and chronological order PYQs"),
                    (76, 100, "Tricky, advanced, and current-affairs-linked PYQ questions"),
                ]
            else:
                batch_specs = [
                    (1, 25, "Core concepts, dates, personalities, and most repeated direct PYQs"),
                    (26, 50, "Statement-based, advanced, and current-affairs-linked PYQ questions"),
                ]

            for idx, (start_q, end_q, angle) in enumerate(batch_specs, start=1):
                mcq_prompt = f"""
Topic: **{clean_topic}**
Language: **Hindi (Devanagari)**
Focus Angle for this set: **{angle}**

Generate **25 unique Previous Year Exam (PYQ) pattern Multiple Choice Questions** numbered strictly from **Question {start_q} to Question {end_q}** on '{clean_topic}'.
Follow this exact format for every single question:

**प्रश्न {start_q}.** [Question text in Hindi]
(A) [Option A]
(B) [Option B]
(C) [Option C]
(D) [Option D]
**सही उत्तर:** [Correct Option]
**व्याख्या (Detailed Solution):** [Crisp 2-3 line historical/factual explanation directly below the question].
"""
                tasks.append((idx, f"MCQs {start_q}-{end_q}", mcq_prompt))

            total_tasks = len(tasks)
            progress = st.progress(0)
            status = st.empty()
            status.info(f"⚡ सभी {total_tasks} भाग एक साथ (Parallel Mode में) तैयार हो रहे हैं... कृपया 10-20 सेकंड रुकें।")

            results_map = {}
            completed = 0

            with ThreadPoolExecutor(max_workers=total_tasks) as executor:
                future_to_id = {
                    executor.submit(generate_with_fallback, api_key, system_prompt, prompt): (task_id, label)
                    for task_id, label, prompt in tasks
                }
                for future in as_completed(future_to_id):
                    task_id, label = future_to_id[future]
                    results_map[task_id] = future.result()
                    completed += 1
                    progress.progress(int((completed / total_tasks) * 100))
                    status.info(f"⚡ तेज़ी से बन रहा है: {completed}/{total_tasks} भाग पूरे हो गए ({label})...")

            ordered_sections = [results_map[0]]
            total_q_label = "100" if "100 PYQ MCQs" in speed_mode else "50"
            ordered_sections.append(f"\n## 5. {total_q_label} Previous Year Pattern MCQs (Detailed Solutions के साथ)\n")
            for i in range(1, total_tasks):
                ordered_sections.append(results_map[i])

            full_result = "\n\n".join(ordered_sections)
            st.session_state["final_content"] = full_result
            st.session_state["saved_topic"] = clean_topic

            safe_name = re.sub(r"[^\w\s-]", "", clean_topic).replace(" ", "_")
            filename = f"{safe_name}_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
            with open(os.path.join(NOTES_DIR, filename), "w", encoding="utf-8") as f:
                f.write(full_result)

            elapsed = (datetime.now() - start_time).seconds
            status.success(f"✅ सिर्फ {elapsed} सेकंड में '{clean_topic}' के Handwritten Notes और {total_q_label} PYQ MCQs तैयार हो गए!")

        except Exception as e:
            st.error(f"❌ Error आया है: {e}")

if st.session_state["final_content"]:
    slug = re.sub(r"[^\w\s-]", "", st.session_state["saved_topic"]).replace(" ", "_") or "exam_notes"
    notebook_html = create_handwritten_notebook_html(st.session_state["saved_topic"], st.session_state["final_content"])

    st.markdown("<br>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    with c1:
        st.download_button(
            label="📓 Handwritten Notebook (.html)",
            data=notebook_html.encode("utf-8"),
            file_name=f"{slug}_Handwritten_Notes.html",
            mime="text/html",
            use_container_width=True
        )
    with c2:
        pdf_data = create_pdf_bytes(st.session_state["saved_topic"], st.session_state["final_content"])
        if pdf_data:
            st.download_button(
                label="📄 Plain PDF (.pdf)",
                data=pdf_data,
                file_name=f"{slug}_MCQ_Notes.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        else:
            st.info("📄 Handwritten PDF ke liye Notebook (.html) download karke Ctrl+P karein.")
    with c3:
        st.download_button(
            label="📝 Text File (.md)",
            data=st.session_state["final_content"].encode("utf-8"),
            file_name=f"{slug}_MCQ_Notes.md",
            mime="text/markdown",
            use_container_width=True
        )

    components.html(notebook_html, height=1150, scrolling=True)
