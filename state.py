from pydantic import BaseModel
from typing import List, Literal, Optional
from typing_extensions import TypedDict


class RoleReport(BaseModel):
    technical_skills: List[str]
    soft_skills: List[str]
    project_depth: str
    academic_requirements: str
    differentiators: List[str]  

class Gap(BaseModel):
    area: str  
    severity: Literal["Critical", "Moderate", "Minor"]
    reasoning: str  

class GapAnalysis(BaseModel):
    score: int  # out of 10
    strengths: List[str]
    gaps: List[Gap]  


class CalibrateState(TypedDict, total=False):
    # Inputs
    resume: str
    target_role: str
    target_companies: List[str]
    time_constraint: str
    mission: Literal["interview", "resume_fix"]

    # Resume agent outputs
    role_report: Optional[RoleReport]
    gap_analysis: Optional[GapAnalysis]

    # Interview System
    question_answer_list: List[dict]
    requires_improvement: List[str]
    asked_questions: List[str]
    question_count: int

    # Resume reform system
    suggestions: Optional[str]
    reformation_table: Optional[str]
