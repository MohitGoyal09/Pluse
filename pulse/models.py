from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

CompanyPhase = Literal[
    "research_building",
    "product_building",
    "gtm_expansion",
    "enterprise_expansion",
    "operationalizing",
    "international_expansion",
    "unclear",
]

SignalQuality = Literal["high", "medium", "low"]


class CompanySummary(BaseModel):
    company_name: str
    domain: str
    crustdata_company_id: int
    industry: str
    headcount: int
    funding_stage: str
    country: str
    category: str


class TeamShape(BaseModel):
    engineering_pct: int = 0
    sales_pct: int = 0
    product_pct: int = 0
    research_pct: int = 0
    operations_pct: int = 0


class GrowthMetrics(BaseModel):
    headcount_6mo_pct: int = 0
    engineering_6mo_pct: int = 0
    sales_6mo_pct: int = 0
    research_6mo_pct: int = 0
    product_6mo_pct: int = 0
    operations_6mo_pct: int = 0


class JobListing(BaseModel):
    company_domain: str
    title: str
    location: str
    department: str


class ExecPost(BaseModel):
    company_domain: str
    author: str
    role: str
    text: str


class WebMention(BaseModel):
    company_domain: str
    title: str
    source: str
    url: str
    summary: str


class CompanySnapshot(BaseModel):
    company: CompanySummary
    description: str
    team_shape: TeamShape
    growth: GrowthMetrics
    jobs: dict[str, object]
    external_signals: dict[str, object]
    people_signals: dict[str, object]
    evidence: list[str] = Field(default_factory=list)


class JobComparison(BaseModel):
    company_name: str
    domain: str
    phase_hint: CompanyPhase
    sales_open_roles: int
    engineering_open_roles: int
    research_open_roles: int
    product_open_roles: int
    operations_open_roles: int
    sales_to_engineering_open_role_ratio: float
    notable_titles: list[str]


class PhaseClassification(BaseModel):
    company_name: str
    domain: str
    phase: CompanyPhase
    confidence: int
    evidence: list[str]
    counter_evidence: list[str]
    signal_quality: SignalQuality


class CompanyBrief(BaseModel):
    company: str
    domain: str
    phase: CompanyPhase
    phase_evidence: str
    gap_analysis: str
    founder_alignment: str
    trajectory: str
    entry_point: str
    confidence_score: int
    signal_quality: SignalQuality
    evidence: list[str]


class CohortBrief(BaseModel):
    cohort: str
    companies_analyzed: int
    phase_distribution: dict[str, int]
    top_phase_shifts: list[dict[str, object]]
    most_interesting_companies: list[dict[str, object]]
    cross_company_pattern: str
