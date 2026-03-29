import json
from pathlib import Path
from state import CalibrateState, GapAnalysis, RoleReport, Gap

SESSION_FILE = Path("last_session.json")

_SEVERITY_EMOJI = {
    "Critical": "🔴",
    "Moderate": "🟡",
    "Minor":    "🟢",
}
#To maintain sessions we have save and load functions that saves to the state

def _state_to_dict(state: CalibrateState) -> dict:
    raw = dict(state)
    for key in ("role_report", "gap_analysis"):
        if raw.get(key) and hasattr(raw[key], "model_dump"):
            raw[key] = raw[key].model_dump()
    return raw


def save_session(state: CalibrateState) -> None:
    with open(SESSION_FILE, "w") as f:
        json.dump(_state_to_dict(state), f, indent=2)


def load_session() -> CalibrateState | None:
    if not SESSION_FILE.exists():
        return None
    try:
        with open(SESSION_FILE) as f:
            data = json.load(f)
        if data.get("role_report"):
            data["role_report"] = RoleReport(**data["role_report"])
        if data.get("gap_analysis"):
            ga = data["gap_analysis"]
            ga["gaps"] = [Gap(**g) for g in ga.get("gaps", [])]
            data["gap_analysis"] = GapAnalysis(**ga)
        return data
    except (json.JSONDecodeError, KeyError, TypeError):
        return None


def format_role_report(role_report: RoleReport) -> str:
    lines = ["## Role Requirements\n"]

    lines.append("### Technical Skills")
    for skill in role_report.technical_skills:
        lines.append(f"- {skill}")

    lines += ["", "### Soft Skills"]
    for skill in role_report.soft_skills:
        lines.append(f"- {skill}")

    lines += ["", "### Project Depth Expected", role_report.project_depth]
    lines += ["", "### Academic Requirements", role_report.academic_requirements]

    lines += ["", "### ⭐ What Differentiates Strong Candidates"]
    for d in role_report.differentiators:
        lines.append(f"- {d}")

    return "\n".join(lines)
    
def format_gap_card(gap_analysis: GapAnalysis) -> str:
    lines = [f"## Current Resume Fit Score: {gap_analysis.score}/10\n"]

    lines.append("### ✅ Your Strengths")
    for s in gap_analysis.strengths:
        lines.append(f"- {s}")

    for severity in ("Critical", "Moderate", "Minor"):
        bucket = [g for g in gap_analysis.gaps if g.severity == severity]
        if not bucket:
            continue
        emoji = _SEVERITY_EMOJI[severity]
        lines += ["", f"### {emoji} {severity} Gaps"]
        for g in bucket:
            lines.append(f"**{g.area}** — {g.reasoning}")

    return "\n".join(lines)
    
def get_severity_counts(gap_analysis: GapAnalysis) -> dict:
    counts = {"Critical": 0, "Moderate": 0, "Minor": 0}
    for g in gap_analysis.gaps:
        counts[g.severity] += 1
    return counts
    
def format_interview_summary(requires_improvement: list[str]) -> str:
    if not requires_improvement:
        return (
            "## 🎉 Interview Complete 🎉\n\n"
            "No major weak areas flagged — strong performance across the board."
        )

    lines = [
        "## Interview Complete\n",
        "### Areas to work on before the real thing:\n"
    ]
    for area in requires_improvement:
        lines.append(f"- {area}")

    lines += [
        "",
        "> Focus on these struggle areas specifically: "
        "One solid prep session on each of these is worth more than a full mock interview."
    ]

    return "\n".join(lines)
    

