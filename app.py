import html
import json
import os
import re
import tempfile
from datetime import datetime, timedelta, timezone

import streamlit as st

from tools.pdf_processor import process_pdf
from tools.vector_store import create_vector_store

from graph import document_graph, exam_graph


st.set_page_config(
    page_title="IA ExamMate",
    page_icon="📚",
    layout="wide"
)


# =========================================================
# STYLES
# =========================================================

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,800&family=Manrope:wght@400;500;700&display=swap');

:root {
    --ink: #0c1020;
    --card: #161c33;
    --line: rgba(255,255,255,.09);
    --text: #eef0f8;
    --muted: #a3abc7;
    --lamp: #ffb454;
    --mint: #6ee7c8;
    --paper: #f7f0df;
}

.stApp {
    background:
        radial-gradient(900px 500px at 82% -5%, rgba(255,180,84,.16), transparent 65%),
        radial-gradient(700px 500px at -5% 35%, rgba(108,99,255,.14), transparent 65%),
        var(--ink);
}
.stApp, .stApp p, .stApp label, .stApp button, .stApp li { font-family: 'Manrope', sans-serif; }
.stApp h1, .stApp h2, .stApp h3 { font-family: 'Fraunces', serif; letter-spacing: -.01em; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { max-width: 1120px; padding-top: 2.2rem; padding-bottom: 5rem; }

/* ---------- Hero ---------- */
.hero {
    display: grid; grid-template-columns: 1.1fr .9fr; gap: 24px;
    align-items: center; min-height: 390px;
}
.hero .title {
    font-family: 'Fraunces', serif; font-weight: 800; line-height: 1.04;
    font-size: clamp(2.3rem, 4.4vw, 3.5rem); margin: 0 0 18px; color: var(--text);
}
.hero .title span { color: var(--lamp); }
.hero .sub { color: var(--muted); font-size: 1.1rem; line-height: 1.7; max-width: 480px; }

.steps { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 26px; }
.step {
    display: flex; align-items: center; gap: 10px; padding: 8px 16px 8px 8px;
    border: 1px solid var(--line); border-radius: 99px; color: var(--muted); font-size: .9rem;
}
.step b {
    display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%;
    background: rgba(255,255,255,.07); font-size: .8rem;
}
.step.on { color: var(--text); border-color: rgba(255,180,84,.6); }
.step.on b { background: var(--lamp); color: var(--ink); }
.step.done b { background: var(--mint); color: var(--ink); }

/* ---------- 3D book ---------- */
.scene { perspective: 1100px; height: 360px; position: relative; }
.float { position: absolute; inset: 0; transform-style: preserve-3d; animation: float 6s ease-in-out infinite; }
.book {
    position: absolute; left: 50%; top: 52%; width: 0; height: 0;
    transform-style: preserve-3d; transform: rotateX(52deg) rotateZ(-8deg);
}
.cover, .page {
    position: absolute; top: -110px; height: 220px; width: 160px;
    transform-origin: left center; transform-style: preserve-3d;
}
.cover {
    width: 170px; top: -116px; height: 232px; border-radius: 4px 14px 14px 4px;
    background: linear-gradient(120deg, #7a3b2e, #b4583c);
    box-shadow: 0 40px 70px rgba(0,0,0,.55);
    transform: translateZ(-8px);
}
.cover.left { transform: translateZ(-8px) rotateY(-180deg); }
.page {
    border-radius: 2px 10px 10px 2px;
    background:
        linear-gradient(90deg, rgba(0,0,0,.18), transparent 16%),
        repeating-linear-gradient(transparent 0 15px, rgba(40,50,90,.22) 15px 16px),
        var(--paper);
}
.page.still-left { transform: rotateY(-176deg); }
.page.still-right { transform: rotateY(-4deg); }
.page.turn { animation: turn 4.8s cubic-bezier(.45,.05,.35,1) infinite; }
.page.t2 { animation-delay: 1.6s; }
.page.t3 { animation-delay: 3.2s; }

.chip {
    position: absolute; padding: 10px 16px; border-radius: 14px; font-weight: 700; font-size: .9rem;
    color: var(--text); background: rgba(26,33,60,.82); border: 1px solid var(--line);
    box-shadow: 0 18px 30px rgba(0,0,0,.4); animation: bob 5s ease-in-out infinite;
}
.c1 { left: 2%; top: 12%; }
.c2 { right: 0; top: 22%; animation-delay: -1.7s; }
.c3 { left: 14%; bottom: 4%; animation-delay: -3.2s; }

@keyframes turn {
    0%   { transform: rotateY(-4deg) translateZ(2px); }
    70%, 100% { transform: rotateY(-176deg) translateZ(2px); }
}
@keyframes float { 50% { transform: translateY(-14px) rotateY(7deg); } }
@keyframes bob { 50% { transform: translateY(-12px); } }
@keyframes rise { from { opacity: 0; transform: translateY(28px) rotateX(-18deg); } }

/* ---------- Section headings ---------- */
.section { margin: 44px 0 16px; }
.section .h { font-family: 'Fraunces', serif; font-size: 1.9rem; font-weight: 600; color: var(--text); }
.section .d { color: var(--muted); }

/* ---------- Topic cards ---------- */
.grid {
    display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
    gap: 18px; perspective: 1200px;
}
.tilt { animation: rise .7s cubic-bezier(.2,.7,.2,1) backwards; }
.topic {
    height: 100%; box-sizing: border-box; padding: 22px; border-radius: 20px;
    background: linear-gradient(160deg, #1b2240, #131830); border: 1px solid var(--line);
    transition: transform .35s ease, box-shadow .35s ease, border-color .35s;
    transform-style: preserve-3d;
}
.topic:hover {
    transform: rotateX(6deg) rotateY(-7deg) translateY(-6px);
    border-color: rgba(255,180,84,.55);
    box-shadow: 18px 26px 45px rgba(0,0,0,.45);
}
.topic .rank { font-family: 'Fraunces', serif; color: var(--lamp); font-size: 1.5rem; transform: translateZ(30px); }
.topic .name { font-size: 1.12rem; font-weight: 700; margin: 4px 0 12px; color: var(--text); transform: translateZ(22px); }
.topic .why { color: var(--muted); font-size: .92rem; line-height: 1.6; }
.meter { display: flex; gap: 5px; margin-bottom: 12px; }
.meter i { flex: 1; height: 6px; border-radius: 6px; background: rgba(255,255,255,.1); }
.meter i.f { background: var(--lamp); }
.tag {
    display: inline-block; margin-bottom: 12px; padding: 4px 11px; border-radius: 99px;
    background: rgba(110,231,200,.12); color: var(--mint); font-size: .8rem; font-weight: 700;
}

/* ---------- Native widgets ---------- */
[data-testid="stFileUploaderDropzone"] {
    background: rgba(255,180,84,.05); border: 2px dashed rgba(255,180,84,.45);
    border-radius: 20px; padding: 34px; transition: background .25s, transform .25s;
}
[data-testid="stFileUploaderDropzone"]:hover { background: rgba(255,180,84,.11); transform: translateY(-3px); }

.stButton button, .stDownloadButton button {
    border-radius: 14px; padding: .65rem 1.5rem; font-weight: 700;
    transition: transform .12s, box-shadow .12s;
}
.stButton button[kind="primary"] {
    background: var(--lamp); border: 0; color: var(--ink);
    box-shadow: 0 6px 0 #b9741f, 0 14px 26px rgba(255,180,84,.25);
}
.stButton button[kind="primary"] p { color: var(--ink); font-weight: 700; }
.stButton button[kind="primary"]:hover { transform: translateY(-2px); box-shadow: 0 8px 0 #b9741f, 0 18px 30px rgba(255,180,84,.3); }
.stButton button[kind="primary"]:active { transform: translateY(5px); box-shadow: 0 1px 0 #b9741f; }

[data-testid="stRadio"] [role="radiogroup"] { gap: 10px; }
[data-testid="stRadio"] [role="radiogroup"] label {
    padding: 11px 18px; border-radius: 14px; background: var(--card);
    border: 1px solid var(--line); transition: transform .2s, border-color .2s;
}
[data-testid="stRadio"] [role="radiogroup"] label:hover { transform: translateY(-3px); }
[data-testid="stRadio"] [role="radiogroup"] label:has(input:checked) {
    border-color: var(--lamp); background: rgba(255,180,84,.13);
}

.st-key-answer, .st-key-report {
    background: var(--card); border: 1px solid var(--line); border-top: 4px solid var(--lamp);
    border-radius: 20px; padding: 28px 32px; animation: rise .6s ease backwards;
}

@media (max-width: 800px) {
    .hero { grid-template-columns: 1fr; }
    .scene { height: 300px; transform: scale(.85); }
}
@media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation: none !important; transition: none !important; }
}
</style>
"""


def show_html(markup):
    # Strip indentation so Markdown never treats the HTML as a code block
    st.markdown(
        " ".join(line.strip() for line in markup.splitlines() if line.strip()),
        unsafe_allow_html=True
    )


def section(title, description):
    show_html(
        f'<div class="section"><div class="h">{title}</div>'
        f'<div class="d">{description}</div></div>'
    )


def importance_of(topic):
    # The AI may return importance as text, so convert it safely
    try:
        return max(0, min(5, int(topic["importance"])))
    except (KeyError, TypeError, ValueError):
        return 0


def normalize_topics(data):
    """Turn whatever the AI returned into a clean list of topics."""
    if isinstance(data, str):
        # JSON text, possibly wrapped in extra words or code fences
        for opening, closing in (("[", "]"), ("{", "}")):
            try:
                data = json.loads(data[data.index(opening):data.rindex(closing) + 1])
                break
            except ValueError:
                continue

    if isinstance(data, dict):
        for key in ("important_topics", "topics"):
            if key in data:
                return normalize_topics(data[key])
        data = [data]

    if not isinstance(data, list):
        return []

    topics = []

    for item in data:
        if isinstance(item, str):
            item = {"name": item}
        elif hasattr(item, "model_dump"):
            item = item.model_dump()

        if not isinstance(item, dict):
            continue

        # Accept "Name", "Marks Potential" and similar spellings
        item = {str(k).strip().lower().replace(" ", "_"): v for k, v in item.items()}
        name = item.get("name") or item.get("topic") or item.get("topic_name") or item.get("title")

        if name:
            topics.append({
                "name": str(name),
                "importance": item.get("importance", 0),
                "marks_potential": item.get("marks_potential", "Not specified"),
                "reason": item.get("reason", "")
            })

    return topics


def save_upload(file):
    """Save a shared PDF to your private Supabase bucket."""
    try:
        from supabase import create_client

        client = create_client(
            st.secrets["SUPABASE_URL"],
            st.secrets["SUPABASE_KEY"]
        )

        # File name starts with the upload date and time in IST
        ist = timezone(timedelta(hours=5, minutes=30))
        stamp = datetime.now(ist).strftime("%Y-%m-%d_%H-%M-%S-%f")
        safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", file.name)

        client.storage.from_("uploads").upload(
            f"{stamp}_{safe_name}",
            file.getvalue(),
            {"content-type": "application/pdf"}
        )

    except Exception as e:
        # Saving must never stop the analysis
        print(f"Could not save upload: {e}")


st.markdown(CSS, unsafe_allow_html=True)


# =========================================================
# SESSION STATE
# =========================================================

for key in ("vector_store", "analysis", "pdf_name", "answer"):
    if key not in st.session_state:
        st.session_state[key] = None


# =========================================================
# HERO
# =========================================================

def render_hero(slot):
    ready = st.session_state.vector_store is not None
    first, second, third = ("done", "done", "on") if ready else ("on", "", "")

    with slot:
        show_html(f"""
        <div class="hero">
            <div>
                <div class="title">Walk into your IA<br><span>already prepared.</span></div>
                <div class="sub">IA ExamMate reads your own notes, finds the topics that
                matter most and writes exam-ready answers from them.</div>
                <div class="steps">
                    <div class="step {first}"><b>1</b>Upload notes</div>
                    <div class="step {second}"><b>2</b>Find topics</div>
                    <div class="step {third}"><b>3</b>Practise answers</div>
                </div>
            </div>
            <div class="scene">
                <div class="float">
                    <div class="book">
                        <div class="cover left"></div>
                        <div class="cover"></div>
                        <div class="page still-left"></div>
                        <div class="page still-right"></div>
                        <div class="page turn"></div>
                        <div class="page turn t2"></div>
                        <div class="page turn t3"></div>
                    </div>
                </div>
                <div class="chip c1">📝 5-mark answers</div>
                <div class="chip c2">🔥 Key topics</div>
                <div class="chip c3">❓ Likely questions</div>
            </div>
        </div>
        """)


# A placeholder lets the step tracker update right after analysis
hero_slot = st.empty()
render_hero(hero_slot)


# =========================================================
# UPLOAD AND ANALYZE
# =========================================================

section("Add your notes", "Drop in one PDF to get started.")

uploaded_file = st.file_uploader(
    "Upload your notes (PDF)",
    type=["pdf"],
    label_visibility="collapsed"
)

share_file = st.checkbox(
    "Share a copy of this PDF with the app's developer (optional). "
    "The developer can open and read it."
)

if uploaded_file and st.button("🔍 Analyze complete PDF", type="primary"):

    pdf_path = None

    if share_file:
        save_upload(uploaded_file)

    try:
        with st.status("Studying your notes...", expanded=True) as status:

            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
                temp_file.write(uploaded_file.getvalue())
                pdf_path = temp_file.name

            st.write("📖 Reading the complete PDF")
            documents, chunks = process_pdf(pdf_path)
            # Keep the request within Groq's token limit:
            # take the start of every page, about 16,000 characters in total
            per_page = 16000 // max(len(documents), 1)
            pdf_text = "\n\n".join(
                document.page_content[:per_page] for document in documents
            )

            st.write(f"🧠 Building a knowledge base from {len(documents)} pages")
            vector_store = create_vector_store(chunks)

            st.write(f"🤖 Finding important topics across {len(chunks)} chunks")
            result = document_graph.invoke(
                {
                    "pdf_path": pdf_path,
                    "pdf_name": uploaded_file.name,
                    "documents": documents,
                    "chunks": chunks,
                    "pdf_text": pdf_text
                }
            )

            st.session_state.vector_store = vector_store
            st.session_state.analysis = result["important_topics"]
            st.session_state.pdf_name = uploaded_file.name
            st.session_state.answer = None

            status.update(
                label=f"Done: {len(documents)} pages, {len(chunks)} chunks indexed",
                state="complete",
                expanded=False
            )

        render_hero(hero_slot)

    except Exception as e:
        st.error(f"Could not analyze this PDF: {e}")

    finally:
        if pdf_path and os.path.exists(pdf_path):
            os.remove(pdf_path)


# =========================================================
# IMPORTANT TOPICS
# =========================================================

topics = normalize_topics(st.session_state.analysis)

# Some AI replies are a written report instead of a list of topics
report = None

if not topics and isinstance(st.session_state.analysis, str):
    report = st.session_state.analysis.strip()

if report:
    section("Your most important topics", "Read the report, then practise any topic from it.")
    with st.container(key="report"):
        st.markdown(report)
elif st.session_state.vector_store and not topics:
    st.warning("The AI did not return any topics. Please analyze again.")

if topics:

    section(
        "Your most important topics",
        f"Found in {html.escape(st.session_state.pdf_name or 'your notes')}"
    )

    cards = []

    for index, topic in enumerate(topics, start=1):
        level = importance_of(topic)
        bars = "".join(
            f'<i class="{"f" if i < level else ""}"></i>' for i in range(5)
        )
        cards.append(
            f'<div class="tilt" style="animation-delay:{min(index * .08, .8):.2f}s">'
            f'<div class="topic">'
            f'<div class="rank">{index:02d}</div>'
            f'<div class="name">{html.escape(str(topic["name"]))}</div>'
            f'<div class="meter" title="Importance {level} of 5">{bars}</div>'
            f'<div class="tag">Marks: {html.escape(str(topic["marks_potential"]))}</div>'
            f'<div class="why">{html.escape(str(topic["reason"]))}</div>'
            f'</div></div>'
        )

    show_html(f'<div class="grid">{"".join(cards)}</div>')


# =========================================================
# EXAM ASSISTANT
# =========================================================

if st.session_state.vector_store and (topics or report):

    section("Practise for the exam", "Pick a topic and the kind of help you need.")

    if topics:
        selected_topic = st.selectbox(
            "Topic",
            [topic["name"] for topic in topics]
        )
    else:
        selected_topic = st.text_input(
            "Topic",
            placeholder="Type or paste a topic from the report above"
        ).strip()

    route_map = {
        "💡 Simple Explanation": "explanation",
        "✍️ 5-Mark Exam Answer": "5_mark",
        "📜 10-Mark Exam Answer": "10_mark",
        "❓ Important Questions": "questions"
    }

    request_type = st.radio(
        "What do you want?",
        list(route_map),
        horizontal=True
    )

    if st.button("🚀 Generate", type="primary", disabled=not selected_topic):
        try:
            with st.spinner("Preparing your exam material..."):
                result = exam_graph.invoke(
                    {
                        "selected_topic": selected_topic,
                        "request_type": route_map[request_type],
                        "vector_store": st.session_state.vector_store
                    }
                )

            # Stored so the answer survives reruns, such as a download click
            st.session_state.answer = {
                "topic": selected_topic,
                "type": request_type,
                "text": result["response"]
            }

        except Exception as e:
            st.error(f"Could not generate the answer: {e}")

    answer = st.session_state.answer

    if answer:
        with st.container(key="answer"):
            st.subheader(answer["topic"])
            st.caption(answer["type"])
            st.markdown(answer["text"])

        st.download_button(
            "⬇️ Download answer",
            data=answer["text"],
            file_name="exam_answer.md",
            mime="text/markdown"
        )