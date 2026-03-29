import streamlit as st
from streamlit_lottie import st_lottie
import requests
import random
from dotenv import load_dotenv
load_dotenv(override=True)

from graph import analysis_graph, reform_system, interview_graph
from langgraph.checkpoint.memory import MemorySaver
from utils import (
    format_gap_card,
    format_role_report,
    format_interview_summary,
    get_severity_counts,
)
from tools import parse_resume_pdf

st.set_page_config(
    page_title="Calibrate",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "checkpointer" not in st.session_state:
    st.session_state.checkpointer = MemorySaver()
if "interview_system" not in st.session_state:
    st.session_state.interview_system = interview_graph.compile(
        checkpointer=st.session_state.checkpointer,
        interrupt_after=["interviewer"],
    )
#initialize session state
if "phase" not in st.session_state:
    st.session_state.phase = "input"
if "state" not in st.session_state:
    st.session_state.state = {}
if "thread_id" not in st.session_state:
    st.session_state.thread_id = None

#Hardcoded motivational quotes to pick from
QUOTES = [
    "The gap between who you are and who you want to be is where the work happens.",
    "Every expert was once a beginner who refused to quit.",
    "Calibrated. Prepared. Unstoppable.",
    "Your next role isn't waiting for luck. It's waiting for you to close the gap.",
    "Rejection is just redirection toward a better version of you.",
]
#Lottie gif loader
def load_lottie(url: str):
    try:
        r = requests.get(url, timeout=5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        return None

LOTTIE_ROCKET   = load_lottie("https://assets2.lottiefiles.com/packages/lf20_ydo1amjm.json")
LOTTIE_ANALYSIS = load_lottie("https://assets4.lottiefiles.com/packages/lf20_qp1q7mct.json")
LOTTIE_DONE     = load_lottie("https://assets9.lottiefiles.com/packages/lf20_jR229r.json")
#Restart from the mission graph
def return_to_mission():
    keys_to_clear = [
        "mission", "suggestions", "reformation_table",
        "question_answer_list", "requires_improvement",
        "asked_questions", "question_count",
    ]
    for k in keys_to_clear:
        st.session_state.state.pop(k, None)
    st.session_state.thread_id = None
    st.session_state.phase = "mission"
    st.rerun()
#restart the analysis graph, taking new input
def restart_analysis():
    st.session_state.state = {}
    st.session_state.thread_id = None
    st.session_state.phase = "input"
    st.rerun()
    
#define the css
def inject_css():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Mono:ital,wght@0,400;0,700;1,400&family=Orbitron:wght@400;700;900&display=swap');

    /* ── Base ── */
    html, body, [class*="css"] {
        font-family: 'Space Mono', monospace;
        background-color: #020818;
        color: #e2e8f0;
    }

    /* ── Force white text in markdown ── */
    .stMarkdown, .stMarkdown p, .stMarkdown li,
    .stMarkdown h1, .stMarkdown h2, .stMarkdown h3,
    .stMarkdown h4, .stMarkdown td, .stMarkdown th {
        color: #e2e8f0 !important;
    }

    /* ── Background grid ── */
    .stApp {
        background-color: #020818;
        background-image:
            linear-gradient(rgba(139, 0, 255, 0.03) 1px, transparent 1px),
            linear-gradient(90deg, rgba(139, 0, 255, 0.03) 1px, transparent 1px);
        background-size: 40px 40px;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #0a0a2e 0%, #0d0221 100%);
        border-right: 1px solid rgba(180, 0, 255, 0.2);
    }

    /* ── Narrow sidebar during interview ── */
    .sidebar-narrow [data-testid="stSidebar"][aria-expanded="true"] {
        min-width: 220px !important;
        max-width: 220px !important;
    }

    /* ── Title ── */
    .calibrate-title {
        font-family: 'Orbitron', sans-serif;
        font-size: 3rem;
        font-weight: 900;
        background: linear-gradient(135deg, #b400ff, #ff007f, #00d4ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        text-align: center;
        letter-spacing: 0.15em;
        padding: 1rem 0;
    }

    .calibrate-subtitle {
        font-family: 'Space Mono', monospace;
        font-size: 0.75rem;
        color: rgba(180, 0, 255, 0.7);
        text-align: center;
        letter-spacing: 0.3em;
        text-transform: uppercase;
        margin-top: -1rem;
        margin-bottom: 2rem;
    }

    /* ── Cards ── */
    .cal-card {
        background: linear-gradient(135deg, rgba(13,2,33,0.9), rgba(10,10,46,0.9));
        border: 1px solid rgba(180, 0, 255, 0.25);
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 0 20px rgba(180, 0, 255, 0.05),
                    inset 0 0 20px rgba(0, 212, 255, 0.02);
    }

    /* ── Placeholder text ── */
    .stTextArea textarea::placeholder,
    .stTextInput input::placeholder {
        color: rgba(180, 0, 255, 0.5) !important;
        opacity: 1 !important;
    }

    /* ── Score display ── */
    .score-display {
        font-family: 'Orbitron', sans-serif;
        font-size: 4rem;
        font-weight: 900;
        text-align: center;
        background: linear-gradient(135deg, #ff007f, #b400ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    .score-label {
        font-size: 0.7rem;
        letter-spacing: 0.3em;
        color: rgba(180,0,255,0.6);
        text-align: center;
        text-transform: uppercase;
    }

    /* ── Severity badges ── */
    .badge-critical {
        background: rgba(255, 40, 40, 0.15);
        border: 1px solid rgba(255, 40, 40, 0.4);
        color: #ff6b6b;
        padding: 0.2rem 0.7rem;
        border-radius: 20px;
        font-size: 0.7rem;
        letter-spacing: 0.1em;
        font-family: 'Space Mono', monospace;
    }

    .badge-moderate {
        background: rgba(255, 180, 0, 0.15);
        border: 1px solid rgba(255, 180, 0, 0.4);
        color: #ffd166;
        padding: 0.2rem 0.7rem;
        border-radius: 20px;
        font-size: 0.7rem;
        letter-spacing: 0.1em;
        font-family: 'Space Mono', monospace;
    }

    .badge-minor {
        background: rgba(0, 212, 255, 0.15);
        border: 1px solid rgba(0, 212, 255, 0.4);
        color: #00d4ff;
        padding: 0.2rem 0.7rem;
        border-radius: 20px;
        font-size: 0.7rem;
        letter-spacing: 0.1em;
        font-family: 'Space Mono', monospace;
    }

    /* ── Buttons ── */
    .stButton > button {
        font-family: 'Orbitron', sans-serif;
        font-size: 0.75rem;
        letter-spacing: 0.15em;
        border-radius: 8px;
        border: 1px solid rgba(180, 0, 255, 0.5);
        background: linear-gradient(135deg, rgba(180,0,255,0.1), rgba(255,0,127,0.1));
        color: #e2e8f0;
        transition: all 0.3s ease;
        width: 100%;
        padding: 0.75rem;
    }

    .stButton > button:hover {
        border-color: rgba(180, 0, 255, 0.9);
        background: linear-gradient(135deg, rgba(180,0,255,0.25), rgba(255,0,127,0.25));
        box-shadow: 0 0 20px rgba(180, 0, 255, 0.3);
        transform: translateY(-1px);
    }

    /* ── Inputs ── */
    .stTextArea textarea, .stTextInput input,
    .stNumberInput input {
        background: rgba(10, 10, 46, 0.8) !important;
        border: 1px solid rgba(180, 0, 255, 0.2) !important;
        border-radius: 8px !important;
        color: #e2e8f0 !important;
        font-family: 'Space Mono', monospace !important;
        font-size: 0.8rem !important;
    }

    .stTextArea textarea:focus, .stTextInput input:focus,
    .stNumberInput input:focus {
        border-color: rgba(180, 0, 255, 0.6) !important;
        box-shadow: 0 0 10px rgba(180, 0, 255, 0.15) !important;
    }

    /* ── Selectbox ── */
    .stSelectbox > div > div {
        background: rgba(10, 10, 46, 0.8) !important;
        border: 1px solid rgba(180, 0, 255, 0.2) !important;
        color: #e2e8f0 !important;
        font-family: 'Space Mono', monospace !important;
    }

    /* ── Multiselect ── */
    .stMultiSelect > div > div {
        background: rgba(10, 10, 46, 0.8) !important;
        border: 1px solid rgba(180, 0, 255, 0.2) !important;
        color: #e2e8f0 !important;
    }

    /* ── Divider ── */
    .cal-divider {
        border: none;
        height: 1px;
        background: linear-gradient(90deg, transparent, rgba(180,0,255,0.4), transparent);
        margin: 1.5rem 0;
    }

    /* ── Interview question box ── */
    .question-box {
        background: linear-gradient(135deg, rgba(180,0,255,0.08), rgba(0,212,255,0.05));
        border: 1px solid rgba(180, 0, 255, 0.3);
        border-left: 4px solid #b400ff;
        border-radius: 8px;
        padding: 1.5rem;
        margin-bottom: 1.5rem;
        font-family: 'Space Mono', monospace;
        font-size: 0.95rem;
        line-height: 1.8;
        color: #e2e8f0;
    }

    /* ── Mission button (small, top right) ── */
    .mission-btn > button {
        font-size: 0.65rem !important;
        padding: 0.4rem 0.6rem !important;
        border-color: rgba(0, 212, 255, 0.4) !important;
        background: rgba(0, 212, 255, 0.05) !important;
        letter-spacing: 0.1em !important;
    }

    .mission-btn > button:hover {
        border-color: rgba(0, 212, 255, 0.8) !important;
        box-shadow: 0 0 12px rgba(0, 212, 255, 0.2) !important;
    }

    /* ── Closing quote ── */
    .closing-quote {
        font-family: 'Orbitron', sans-serif;
        font-size: 1.1rem;
        text-align: center;
        background: linear-gradient(135deg, #b400ff, #00d4ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
        padding: 2rem;
        letter-spacing: 0.05em;
        line-height: 1.8;
    }

    /* ── Hide streamlit branding ── */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

inject_css()


def render_sidebar():
    with st.sidebar:
        st.markdown('<div class="calibrate-title">CALIBRATE</div>', unsafe_allow_html=True)
        st.markdown('<div class="calibrate-subtitle">// measure the gap. close it.</div>', unsafe_allow_html=True)
        st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

        phase = st.session_state.phase

        if phase == "input":
            if LOTTIE_ROCKET:
                st_lottie(LOTTIE_ROCKET, height=200, key="rocket")
            st.markdown("""
            <div class="cal-card">
            <span style="color:rgba(180,0,255,0.7); font-size:0.7rem; letter-spacing:0.2em;">
            // SYSTEM READY<br><br>
            </span>
            <span style="font-size:0.75rem; line-height:1.8; color:#e2e8f0;">
            Upload your resume.<br>
            Define your target.<br>
            Let Calibrate measure the gap.
            </span>
            </div>
            """, unsafe_allow_html=True)

        elif phase == "analysis":
            if LOTTIE_ANALYSIS:
                st_lottie(LOTTIE_ANALYSIS, height=200, key="analysis_anim")
            st.markdown("""
            <div class="cal-card">
            <span style="color:rgba(180,0,255,0.7); font-size:0.7rem; letter-spacing:0.2em;">
            // SCANNING ROLE...<br>
            // ANALYSING RESUME...<br>
            // COMPUTING GAP...
            </span>
            </div>
            """, unsafe_allow_html=True)
       # Keep the role analysis visible
        elif phase in ("mission", "resume_fix", "interview"):
            state = st.session_state.state
            if state.get("role_report"):
                st.markdown(
                    format_role_report(state["role_report"]),
                    unsafe_allow_html=False
                )


COMPANIES = [
    "Google", "Microsoft", "Amazon", "Apple", "Meta",
    "Netflix", "Oracle", "IBM", "Infosys", "TCS",
    "Wipro", "Accenture", "Salesforce", "Adobe", "Nvidia",
    "OpenAI", "Anthropic", "DeepMind", "Intel", "Qualcomm",
]

def render_input():
    st.markdown('<div class="calibrate-title">CALIBRATE</div>', unsafe_allow_html=True)
    st.markdown('<div class="calibrate-subtitle">// measure the gap. close it.</div>', unsafe_allow_html=True)
    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #Resume input
    st.markdown("#### `// 01 — RESUME INPUT`")
    pdf_col, text_col = st.columns(2)

    with pdf_col:
        st.markdown('<div class="cal-card">', unsafe_allow_html=True)
        uploaded_pdf = st.file_uploader(
            "Upload PDF",
            type=["pdf"],
            help="We'll extract text automatically"
        )
        st.markdown('</div>', unsafe_allow_html=True)

    with text_col:
        resume_text = st.text_area(
            "Paste resume text",
            height=200,
            placeholder="Paste your resume here...\nIf PDF parsing fails we'll use this.",
        )

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #Fix target
    st.markdown("#### `// 02 — TARGET`")
    role_col, company_col = st.columns(2)

    with role_col:
        target_role = st.text_input(
            "Target Role",
            placeholder="e.g. Machine Learning Engineer",
        )

    with company_col:
        selected_companies = st.multiselect(
            "Target Companies",
            options=COMPANIES,
            default=[],
            placeholder="Select or type to add...",
        )
        custom_company = st.text_input(
            "Add unlisted company",
            placeholder="e.g. Zepto, Swiggy...",
        )
        if custom_company.strip():
            selected_companies = selected_companies + [custom_company.strip()]

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #Add a time constraint, useful to design a roadmap
    st.markdown("#### `// 03 — TIME CONSTRAINT`")
    time_constraint = st.text_input(
        "How long do you have to prepare?",
        placeholder="e.g. 3 weeks, 2 months...",
    )

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

    if st.button("⚡⚡ CALIBRATE", use_container_width=True):
        final_resume = ""

        if uploaded_pdf:
            parsed = parse_resume_pdf(uploaded_pdf)
            if parsed:
                final_resume = parsed
                if resume_text.strip():
                    final_resume = final_resume + "\n\n" + resume_text.strip()
            else:
                st.warning(
                    "⚠️ Couldn't extract clean text from your PDF — using text input only.",
                    icon="⚠️"
                )
                final_resume = resume_text.strip()
        else:
            final_resume = resume_text.strip()

        if not final_resume:
            st.error("// ERROR: Resume input is empty.", icon="🚨")
            return
        if not target_role.strip():
            st.error("// ERROR: Target role is required.", icon="🚨")
            return
        if not selected_companies:
            st.error("// ERROR: Select at least one target company.", icon="🚨")
            return

        st.session_state.state = {
            "resume": final_resume,
            "target_role": target_role.strip(),
            "target_companies": selected_companies,
            "time_constraint": time_constraint,
            "question_answer_list": [],
            "requires_improvement": [],
            "asked_questions": [],
            "question_count": 0,
        }
        st.session_state.phase = "analysis"
        st.rerun()



def render_analysis():
    state = st.session_state.state

    with st.spinner(""):
        st.markdown("""
        <div class="cal-card" style="text-align:center; padding: 2rem;">
            <span style="font-family:'Orbitron',sans-serif; font-size:0.8rem;
                         letter-spacing:0.3em; color:rgba(180,0,255,0.8);">
            // INITIALISING ROLE SCAN...<br>
            // CROSS-REFERENCING TARGET COMPANIES...<br>
            // COMPUTING RESUME DELTA...
            </span>
        </div>
        """, unsafe_allow_html=True)

        result = analysis_graph.invoke(state)

    st.session_state.state = result
    st.session_state.phase = "mission"
    st.rerun()

def render_mission():
    state = st.session_state.state
    gap_analysis = state["gap_analysis"]
    counts = get_severity_counts(gap_analysis)

    st.markdown("#### `// ANALYSIS COMPLETE`")
    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

    score_col, crit_col, mod_col, minor_col = st.columns(4)
    #Display score, amd severity
    with score_col:
        st.markdown(f"""
        <div class="cal-card" style="text-align:center;">
            <div class="score-display">{gap_analysis.score}<span style="font-size:1.5rem;">/10</span></div>
            <div class="score-label">// FIT SCORE</div>
        </div>
        """, unsafe_allow_html=True)

    with crit_col:
        st.markdown(f"""
        <div class="cal-card" style="text-align:center;">
            <div style="font-family:'Orbitron',sans-serif; font-size:2.5rem;
                        font-weight:900; color:#ff6b6b;">{counts['Critical']}</div>
            <div><span class="badge-critical">CRITICAL</span></div>
        </div>
        """, unsafe_allow_html=True)

    with mod_col:
        st.markdown(f"""
        <div class="cal-card" style="text-align:center;">
            <div style="font-family:'Orbitron',sans-serif; font-size:2.5rem;
                        font-weight:900; color:#ffd166;">{counts['Moderate']}</div>
            <div><span class="badge-moderate">MODERATE</span></div>
        </div>
        """, unsafe_allow_html=True)

    with minor_col:
        st.markdown(f"""
        <div class="cal-card" style="text-align:center;">
            <div style="font-family:'Orbitron',sans-serif; font-size:2.5rem;
                        font-weight:900; color:#00d4ff;">{counts['Minor']}</div>
            <div><span class="badge-minor">MINOR</span></div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

    st.markdown("#### `// GAP BREAKDOWN`")
    st.markdown(
        f'<div class="cal-card">{format_gap_card(gap_analysis)}</div>',
        unsafe_allow_html=True
    )

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

    st.markdown("#### `// SELECT MISSION`")
    st.markdown("""
    <div style="font-size:0.75rem; color:rgba(180,0,255,0.7);
                letter-spacing:0.1em; margin-bottom:1rem;">
    How do you want to close the gap?
    </div>
    """, unsafe_allow_html=True)

    fix_col, interview_col = st.columns(2)

    with fix_col:
        st.markdown("""
        <div class="cal-card" style="text-align:center; margin-bottom:0.5rem;">
            <div style="font-size:1.5rem; margin-bottom:0.5rem;">📝</div>
            <div style="font-family:'Orbitron',sans-serif; font-size:0.75rem;
                        letter-spacing:0.15em; color:#e2e8f0;">RESUME REFORM</div>
            <div style="font-size:0.7rem; color:#94a3b8; margin-top:0.5rem; line-height:1.6;">
            Rewrite weak bullets.<br>Prioritised suggestions.<br>Ready to submit.
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("⚡ FIX MY RESUME", use_container_width=True):
            st.session_state.state["mission"] = "resume_fix"
            st.session_state.phase = "resume_fix"
            st.rerun()

    with interview_col:
        st.markdown("""
        <div class="cal-card" style="text-align:center; margin-bottom:0.5rem;">
            <div style="font-size:1.5rem; margin-bottom:0.5rem;">🎤</div>
            <div style="font-family:'Orbitron',sans-serif; font-size:0.75rem;
                        letter-spacing:0.15em; color:#e2e8f0;">MOCK INTERVIEW</div>
            <div style="font-size:0.7rem; color:#94a3b8; margin-top:0.5rem; line-height:1.6;">
            10 adaptive questions.<br>Targets your weak spots.<br>Brutal feedback.
            </div>
        </div>
        """, unsafe_allow_html=True)
        if st.button("🎯 START INTERVIEW", use_container_width=True):
            import uuid
            st.session_state.state["mission"] = "interview"
            st.session_state.thread_id = str(uuid.uuid4())
            st.session_state.phase = "interview"
            st.rerun()

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    _, restart_col, _ = st.columns([3, 2, 3])
    with restart_col:
        st.markdown('<div class="mission-btn">', unsafe_allow_html=True)
        if st.button("↺ RE-ANALYSE", use_container_width=True):
            restart_analysis()
        st.markdown('</div>', unsafe_allow_html=True)


def render_resume_fix():
    state = st.session_state.state

    if not state.get("suggestions"):
        with st.spinner(""):
            st.markdown("""
            <div class="cal-card" style="text-align:center; padding: 2rem;">
                <span style="font-family:'Orbitron',sans-serif; font-size:0.8rem;
                             letter-spacing:0.3em; color:rgba(180,0,255,0.8);">
                // ANALYSING GAPS...<br>
                // GENERATING SUGGESTIONS...<br>
                // REWRITING WEAK BULLETS...
                </span>
            </div>
            """, unsafe_allow_html=True)
            result = reform_system.invoke(state)
            st.session_state.state = result
            st.rerun()

    state = st.session_state.state

    with st.sidebar:
        st.empty()
        st.markdown("#### `// SUGGESTIONS`")
        st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
        st.markdown(
            state.get("suggestions", ""),
            unsafe_allow_html=False
        )

    _, mission_col = st.columns([6, 1])
    with mission_col:
        st.markdown('<div class="mission-btn">', unsafe_allow_html=True)
        if st.button("⟵ MISSION", use_container_width=True):
            return_to_mission()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("#### `// RESUME REFORM`")
    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

    reformation = state.get("reformation_table", "")

    if reformation and reformation != "_No Minor gaps found — nothing to rewrite._":
        st.markdown("""
        <div style="font-size:0.75rem; color:rgba(180,0,255,0.7);
                    letter-spacing:0.1em; margin-bottom:1rem;">
        // MINOR GAPS REWRITTEN — review each change before applying
        </div>
        """, unsafe_allow_html=True)
        st.markdown(reformation)
    else:
        st.markdown("""
        <div class="cal-card" style="text-align:center;">
            <span style="color:#00d4ff; font-family:'Orbitron',sans-serif;
                         font-size:0.8rem; letter-spacing:0.2em;">
            // NO MINOR GAPS TO REWRITE<br>
            </span>
            <span style="font-size:0.75rem; color:#e2e8f0;">
            Focus on the suggestions to close Critical and Moderate gaps.
            </span>
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #end with a motivating quote
    st.markdown(f"""
    <div class="closing-quote">
    "{random.choice(QUOTES)}"
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    if st.button("⚡⚡ RECALIBRATE", use_container_width=True):
        st.session_state.phase = "input"
        st.session_state.state = {}
        st.session_state.thread_id = None
        st.rerun()


def render_interview():
    import uuid
    state = st.session_state.state
    config = {"configurable": {"thread_id": st.session_state.thread_id}}

    st.markdown('<div class="calibrate-title">CALIBRATE</div>', unsafe_allow_html=True)
    st.markdown(
        f'<div class="calibrate-subtitle">// MOCK INTERVIEW — {state["target_role"].upper()}</div>',
        unsafe_allow_html=True
    )
    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #start the interview
    if state.get("question_count", 0) == 0:
        with st.spinner(""):
            result = st.session_state.interview_system.invoke(state, config=config)
            st.session_state.state = result
            st.rerun()

    qa_list = st.session_state.state.get("question_answer_list", [])
    question_count = st.session_state.state.get("question_count", 0)

    if question_count >= 10 and qa_list and qa_list[-1].get("feedback"):
        requires_improvement = st.session_state.state.get("requires_improvement", [])

        if LOTTIE_DONE:
            st_lottie(LOTTIE_DONE, height=180, key="done")

        st.markdown(format_interview_summary(requires_improvement))
        st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

        st.markdown("#### `// FULL TRANSCRIPT`")
        for i, qa in enumerate(qa_list, 1):
            with st.expander(f"Q{i}. {qa['question'][:80]}..."):
                st.markdown(f"**Your answer:** {qa.get('answer', '—')}")
                st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
                st.markdown(qa.get("feedback", ""))

        st.markdown(f"""
        <div class="closing-quote">
        "{random.choice(QUOTES)}"
        </div>
        """, unsafe_allow_html=True)

        st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)

        done_col1, done_col2 = st.columns(2)
        with done_col1:
            if st.button(" MISSION", use_container_width=True):
                return_to_mission()
        with done_col2:
            if st.button("⚡⚡RECALIBRATE", use_container_width=True):
                st.session_state.phase = "input"
                st.session_state.state = {}
                st.session_state.thread_id = None
                st.rerun()
        return

    nav_col, progress_col, mission_col = st.columns([1, 5, 1])
    with nav_col:
        st.markdown('<div class="mission-btn">', unsafe_allow_html=True)
        if st.button("MISSION", use_container_width=True):
            return_to_mission()
        st.markdown('</div>', unsafe_allow_html=True)
    with progress_col:
        st.markdown(f"""
        <div style="text-align:center; font-size:0.7rem; color:rgba(180,0,255,0.6);
                    letter-spacing:0.2em; padding-top:0.5rem;">
        // QUESTION {question_count} OF 10
        </div>
        """, unsafe_allow_html=True)

    st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #display the previous questions and evaluation
    if len(qa_list) > 1:
        st.markdown("#### `// PREVIOUS QUESTIONS`")
        for i, qa in enumerate(qa_list[:-1], 1):
            with st.expander(f"Q{i}. {qa['question'][:80]}..."):
                st.markdown(f"**Your answer:** {qa.get('answer', '—')}")
                st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
                st.markdown(qa.get("feedback", ""))
        st.markdown('<hr class="cal-divider">', unsafe_allow_html=True)
    #show current question in question box
    current_q = qa_list[-1]["question"]
    st.markdown(f"""
    <div class="question-box">
    {current_q}
    </div>
    """, unsafe_allow_html=True)
    #accept answer
    answer = st.text_area(
        "// YOUR ANSWER",
        height=150,
        placeholder="Type your answer here...",
        key=f"answer_{question_count}",
    )

    if st.button("⚡ SUBMIT ANSWER", use_container_width=True):
        if not answer.strip():
            st.warning("// Answer cannot be empty.", icon="⚠️")
            return

        updated_qa = qa_list[:-1] + [{**qa_list[-1], "answer": answer.strip()}]
        st.session_state.interview_system.update_state(
            config,
            {"question_answer_list": updated_qa}
        )

        with st.spinner(""):
            result = st.session_state.interview_system.invoke(None, config=config)
            st.session_state.state = result
            st.rerun()

#main driver function

def main():
    render_sidebar()

    phase = st.session_state.phase

    if phase == "input":
        render_input()
    elif phase == "analysis":
        render_analysis()
    elif phase == "mission":
        render_mission()
    elif phase == "resume_fix":
        render_resume_fix()
    elif phase == "interview":
        render_interview()


if __name__ == "__main__":
    main()
