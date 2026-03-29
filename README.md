# Calibrate
An agentic career preparation system that not only measures  the gap between where you are and the role you want, but also assists you in getting there.
## The Problem
Most career tools give generic feedback. 
"Add more metrics. Use action verbs." 
None of them tell you whether your profile actually 
matches what your dream company or role needs.

The gap isn't in your resume. 
It's between your resume and your target. 
That's what Calibrate measures.

## What It Does
1. Researches your target role in real time
2. Analyzes your resume against those requirements
3. Scores your fit and discovers gaps by, displaying according to severity.
4. You can ask it to rewrite your weak bullets OR 
   run an adaptive mock interview that learns your weaknesses and tests you in those areas.

## Architecture
![Calibrate Architecture](assets/CalibrateArchitecture.drawio.png)


## Tech Stack
- LangGraph — multi-agent orchestration
- Streamlit — UI
- Tavily Search — real time role research
- PyPDF2 — resume parsing
- GPT-4o-mini — underlying LLM

## Getting Started
git clone https://github.com/dhanges/Calibrate
cd Calibrate
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
add your OPENAI_API_KEY and TAVILY_API_KEY to .env
streamlit run app.py

## Key Design Decisions

Interrupt-driven interview loop — LangGraph's `interrupt_after` pauses the graph after each question, allowing the UI to collect the user's answer before resuming. A `MemorySaver` checkpointer persists state across Streamlit reruns using a per-session `thread_id`.

Phase-gated UI — Streamlit reruns the entire script on every interaction. The app uses `st.session_state.phase` to gate which UI renders, making it impossible to reach the mission fork before analysis completes or the interview before a mission is chosen.

Severity-scoped reformation— The Resume Reformation agent only rewrites Minor gaps. Critical and Moderate gaps require the candidate to actually acquire skills — rewording them would be dishonest and would collapse under interview scrutiny.

## Future Work
- Roadmap generation based on gap severity and time constraint
- User feedback loop for interview question quality (RLHF-style)
- Persistent session memory across logins
-Progress charts for mock interviews
