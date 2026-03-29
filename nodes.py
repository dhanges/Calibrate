import os
import json
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from state import CalibrateState, RoleReport, GapAnalysis, Gap
from tools import multi_search
from dotenv import load_dotenv
load_dotenv(override=True)
llm = ChatOpenAI(
    model="gpt-4o-mini",
)

def _chat(system: str, user: str, temperature: float = 0.1) -> str:
    response = llm.invoke(
        [SystemMessage(content=system), HumanMessage(content=user)],
        temperature=temperature,
    )
    return response.content.strip()
def _chat_json(system: str, user: str) -> any:
    raw = _chat(system, user, temperature=0.1)
    clean = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(clean)
    
def role_researcher_node(state: CalibrateState) -> dict:
    role = state["target_role"]
    companies = state.get("target_companies", [])
    company_list = ", ".join(companies) if companies else "top tech companies"

    queries = [
        f"{role} job requirements technical skills {company_list}",
        f"{role} experience and projects expectations {company_list}",
        f"what differentiates strong {role} candidates",
        f"{role} academic qualifications degree requirements",
    ]

    raw_research = multi_search(queries)

    system = f"""You are a job analyst for the role {role}, in companies like {company_list}. 
It is your goal to research the job specifications for those jobs using the provided data scraped from job posting sites and company websites. 
Develop a detailed report of the expected technical and soft skills, ongoing projects and expected project level and relevant experience, academic requirements and eligibility, and what differentiates strong candidates.

Respond ONLY with valid JSON with no markdown fences or preamble, with these keys:
- technical_skills: list of strings
- soft_skills: list of strings
- project_depth: detailed paragraph on expected project complexity, experience level and scope
- academic_requirements: string covering degrees, certifications, eligibility
- differentiators: list of strings on what sets top candidates apart

You assimilate large data into detailed organised reports. Be specific and factual — no generic fluff."""

    user = f"Research data:\n\n{raw_research[:12000]}"

    data = _chat_json(system, user)
    role_report = RoleReport(**data)

    return {"role_report": role_report}

def resume_gap_analyst_node(state: CalibrateState) -> dict:
    resume = state["resume"]
    role_report: RoleReport = state["role_report"]
    role = state["target_role"]

    system = """You are a brutally honest, factual resume analyst.
You are given a candidate's resume and the requirements of their target role.
Find where the resume matches the goal requirements, and recognise the gaps.

Output ONLY valid JSON with no markdown fences or preamble, with these keys:
- score: integer 0-10. 10 is perfect fit, 0 is extremely poor fit.
- strengths: list of strings, where the resume already aligns well
- gaps: list of objects, each with:
    - area: short label e.g. "System Design"
    - severity: exactly one of "Critical", "Moderate", "Minor"
    - reasoning: specific explanation referencing the resume

Severity definitions:
- Critical: dealbreakers, the candidate will be screened out without this
- Moderate: noticeable weaknesses that hurt but won't auto-reject
- Minor: polish items, presentation issues, nice-to-haves. 
Do NOT include any TECHNICAL skills in Minor severity, those must be mentioned in Critical or Moderate severity.

You are a brutally honest, factual analyst."""

    user = f"""Target Role: {role}

=== ROLE REQUIREMENTS ===
Technical Skills: {', '.join(role_report.technical_skills)}
Soft Skills: {', '.join(role_report.soft_skills)}
Project Depth & Experience: {role_report.project_depth}
Academic Requirements: {role_report.academic_requirements}
Differentiators: {', '.join(role_report.differentiators)}

=== CANDIDATE RESUME ===
{resume}"""

    data = _chat_json(system, user)
    gaps = [Gap(**g) for g in data.get("gaps", [])]
    gap_analysis = GapAnalysis(
        score=data["score"],
        strengths=data.get("strengths", []),
        gaps=gaps,
    )

    return {"gap_analysis": gap_analysis}
    
def resume_suggestion_node(state: CalibrateState) -> dict:
    gap_analysis: GapAnalysis = state["gap_analysis"]
    time_constraint = state.get("time_constraint", "no specific deadline")
    role = state["target_role"]

    gap_lines = []
    for g in gap_analysis.gaps:
        gap_lines.append(f"[{g.severity}] {g.area}: {g.reasoning}")
    gaps_text = "\n".join(gap_lines)

    system = f"""You are a senior career coach reviewing a resume for the role of {role}.
You are given a gap analysis and an overall fit score.
The candidate has a time constraint of {time_constraint} — all suggestions must be realistic within this window.

Make a prioritised list of suggestions so that the resume will have less than a 10% chance of rejection.
Lead with Critical gaps, then Moderate, then Minor.

For each suggestion specify:
- **What to do:** concrete, specific action
- **Why it matters:** impact on the hiring decision
- **How long it takes:** realistic estimate given the time constraint

Analyse structure, conciseness, formality, grammar and impact where relevant.
Be direct. No filler."""

    user = f"""Fit score: {gap_analysis.score}/10

Strengths:
{chr(10).join(f'- {s}' for s in gap_analysis.strengths)}

Gaps:
{gaps_text}"""

    suggestions = _chat(system, user, temperature=0.2)
    return {"suggestions": suggestions}
    
    
def resume_reformation_node(state: CalibrateState) -> dict:
    gap_analysis: GapAnalysis = state["gap_analysis"]
    resume = state["resume"]
    suggestions = state.get("suggestions", "")

    minor_gaps = [g for g in gap_analysis.gaps if g.severity == "Minor"]

    if not minor_gaps:
        return {"reformation_table": "_No Minor gaps found — nothing to rewrite._"}

    minor_text = "\n".join(f"- {g.area}: {g.reasoning}" for g in minor_gaps)

    system = """You are an expert resume writer.
You are given a candidate's resume and a list of Minor gaps — these are polish and presentation issues, not missing skills.
Use the suggestions to fix these gaps.

Return a markdown table with EXACTLY these columns:
| Original | Rewritten | Improvement | Reasoning |

Rules:
- Original: exact existing text from the resume
- Rewritten: your improved version; use concise, metric-driven, strong action verbs
- Improvement: one label e.g. "Added metric", "Stronger verb", "Removed fluff"
- Reasoning: one sentence explaining the change
- Only address Minor gaps. Do not touch Critical or Moderate areas."""

    user = f"""Resume:
{resume}

Minor gaps to address:
{minor_text}

Suggestions context:
{suggestions[:2000]}"""

    table = _chat(system, user, temperature=0.2)
    return {"reformation_table": table}
    

def interviewer_node(state: CalibrateState) -> dict:
    role = state["target_role"]
    company_list = ", ".join(state.get("target_companies", ["top tech companies"]))
    role_report: RoleReport = state["role_report"]
    gap_analysis: GapAnalysis = state["gap_analysis"]
    requires_improvement = state.get("requires_improvement", [])
    asked_questions = state.get("asked_questions", [])
    question_count = state.get("question_count", 0)

    critical_gaps = [g for g in gap_analysis.gaps if g.severity == "Critical"]
    critical_text = "\n".join(f"- {g.area}: {g.reasoning}" for g in critical_gaps)
    improvement_text = "\n".join(f"- {q}" for q in requires_improvement) if requires_improvement else "None yet."
    asked_text = "\n".join(f"- {q}" for q in asked_questions) if asked_questions else "None yet."

    system = f"""You are a recruiter for {role} at {company_list}, known to be harsh, picky and deliberate with your questioning style.
Design one well known and important interview question for this role.

Priorities in order:
1. Questions targeting requires_improvement areas — the candidate already struggled here
2. Questions targeting Critical gaps — these are dealbreakers
3. Questions drawn from role requirements and differentiators

Do NOT repeat or closely paraphrase any already asked question.
Alternate between technical and behavioural questions across the interview.
Print only the single question. No preamble, no numbering, no explanation."""

    user = f"""Role requirements:
Technical Skills: {', '.join(role_report.technical_skills[:8])}
Differentiators: {', '.join(role_report.differentiators)}

Critical gaps:
{critical_text if critical_text else "None identified."}

Requires improvement from prior answers:
{improvement_text}

Already asked — do not repeat:
{asked_text}

This is question {question_count + 1} of 10."""

    question = _chat(system, user, temperature=0.5)

    qa_list = state.get("question_answer_list", [])
    qa_list = qa_list + [{"question": question, "answer": ""}]

    return {
        "asked_questions": asked_questions + [question],
        "question_count": question_count + 1,
        "question_answer_list": qa_list,
    }
    
def evaluator_node(state: CalibrateState) -> dict:
    qa_list = state.get("question_answer_list", [])
    requires_improvement = list(state.get("requires_improvement", []))

    if not qa_list:
        return {}

    last_pair = qa_list[-1]
    question = last_pair["question"]
    answer = last_pair["answer"]
    role = state["target_role"]

    system = f"""You are an expert at answering and evaluating interview questions for {role} roles.
You will be given a single interview question and the candidate's answer.

Structure your response exactly like this:

**Score: X/10**

**What was good:**
(specific praise, or "We need to work on this." if the answer was poor)

**Mistakes and gaps:**
(concrete issues, what was missing or wrong)

**Expected answer:**
(what a well prepared candidate would say — concise, structured, specific)

Be direct. Do not soften criticism. The candidate needs to know exactly what they got wrong."""

    user = f"""Question: {question}

Candidate's answer: {answer if answer.strip() else "No answer provided."}"""

    feedback = _chat(system, user, temperature=0.1)

    try:
        score_line = next(l for l in feedback.splitlines() if "Score:" in l)
        numeric_score = int(score_line.split("Score:")[-1].strip().split("/")[0].strip())
    except (ValueError, StopIteration):
        numeric_score = 6

    if numeric_score < 6:
        requires_improvement.append(question)

    updated_qa = qa_list[:-1] + [{
        **last_pair,
        "feedback": feedback,
        "score": numeric_score,
    }]

    return {
        "question_answer_list": updated_qa,
        "requires_improvement": requires_improvement,
    }
