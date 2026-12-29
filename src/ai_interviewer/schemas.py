from typing import Literal

from pydantic import BaseModel, Field


InterviewLanguage = Literal["fa", "en"]
Seniority = Literal["junior", "mid", "senior"]
EvidenceSource = Literal["resume", "job_description", "interview_answer"]
FitStatus = Literal["qualified", "not_qualified", "insufficient_evidence"]
FitDecision = Literal["continue", "qualified", "not_qualified", "insufficient_evidence"]


class InterviewInput(BaseModel):
    role: str = "AI Engineer"
    language: InterviewLanguage
    seniority: Seniority
    resume_text: str = Field(min_length=1)
    job_description: str = Field(min_length=1)
    question_count: int = Field(default=5, ge=2, le=12)


class Evidence(BaseModel):
    competency: str
    source: EvidenceSource
    quote: str = Field(min_length=1)
    interpretation: str


class CandidateFitAssessment(BaseModel):
    decision: FitDecision
    terminal: bool
    reason: str
    evidence: list[Evidence]
    strengths: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    next_focus: list[str] = Field(default_factory=list)


class CompetencyScore(BaseModel):
    competency: str
    score: int = Field(ge=1, le=5)
    rationale: str
    evidence: list[Evidence]


class InterviewReport(BaseModel):
    summary: str
    fit_status: FitStatus
    decision_reason: str
    scores: list[CompetencyScore]
    strengths: list[str]
    concerns: list[str]
    follow_up_areas: list[str]
    evidence_status: Literal["verified", "review_needed"] = "verified"
