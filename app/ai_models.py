from pydantic import BaseModel, Field
from typing import List, Optional

class ChatRequest(BaseModel):
    message: str
    role: str = "Store Manager"

class QueryRequest(BaseModel):
    query: str
    role: str = "Store Manager"

class AICopilotResponse(BaseModel):
    answer: str
    suggestions: List[str]
    confidence_score: float
    factors: List[str]

class RevenueOpportunity(BaseModel):
    factor: str
    estimated_leakage: float
    remedy: str
    confidence_score: float

class RevenueResponse(BaseModel):
    total_estimated_leakage: float
    opportunities: List[RevenueOpportunity]
    confidence_score: float

class QueueForecastResponse(BaseModel):
    prediction_15m: int
    prediction_30m: int
    prediction_60m: int
    confidence_score: float

class RCADiagnosis(BaseModel):
    anomaly_id: str
    anomaly_type: str
    root_cause: str
    confidence_score: float
    remedy_impact: str

class RCAResponse(BaseModel):
    diagnoses: List[RCADiagnosis]
    aggregate_confidence: float

class StoreHealthResponse(BaseModel):
    score: int
    classification: str  # "EXCELLENT" | "GOOD" | "ATTENTION" | "CRITICAL"
    factors: List[str]
    confidence_score: float

class BenchmarkMetric(BaseModel):
    store_id: str
    store_name: str
    total_gmv: float
    unique_visitors: int
    conversion_rate: float
    current_queue_depth: int

class BenchmarkResponse(BaseModel):
    date: str
    benchmarks: List[BenchmarkMetric]
    ai_explanation: str = ""

class PredictionMetric(BaseModel):
    metric_name: str
    current_value: float
    predicted_eod_value: float
    confidence_score: float
    expected_operational_impact: str = "No immediate operational risk"
    timeframe: str = "EOD"

class PredictionsResponse(BaseModel):
    date: str
    predictions: List[PredictionMetric]

class AuditLogItem(BaseModel):
    id: int
    timestamp: str
    user_role: str
    action: str
    resource: str
    metadata: str

class AuditLogsResponse(BaseModel):
    logs: List[AuditLogItem]


class ReidDiagnosticsResponse(BaseModel):
    total_ingested: int
    duplicates_suppressed: int
    reentries_converted: int
    cross_camera_matches: int
    average_confidence: float


class DailySummaryResponse(BaseModel):
    summary: str
    critical_bottlenecks: List[str]
    staff_performance: str
    recommendations: List[str]


class JourneyStep(BaseModel):
    timestamp: str
    zone_id: Optional[str] = None
    zone_name: str
    event_type: str
    description: str
    x: float
    y: float


class JourneyReplayResponse(BaseModel):
    visitor_id: str
    steps: List[JourneyStep]
    duration_seconds: int
    ai_character_profile: str


class StoreRankItem(BaseModel):
    store_id: str
    store_name: str
    health_score: int
    rank: int
    status: str


class StoreRankingsResponse(BaseModel):
    rankings: List[StoreRankItem]


class CommandCenterInsight(BaseModel):
    insight_type: str  # "REVENUE" | "CONVERSION" | "QUEUE" | "RISK"
    title: str
    summary: str
    confidence_score: float
    business_impact: str
    recommended_action: str

class CommandCenterResponse(BaseModel):
    store_id: str
    daily_summary: str
    revenue_summary: str
    conversion_summary: str
    queue_summary: str
    insights: List[CommandCenterInsight]

class LeakageItem(BaseModel):
    issue_name: str
    category: str # "HIGH_DWELL_LOW_CONV" | "QUEUE_ABANDONMENT" | "DEAD_SHELF" | "NO_PURCHASE_TRAFFIC"
    description: str
    estimated_loss_daily: float
    missed_conversions: int
    monthly_impact: float
    business_impact_rank: int
    recommended_action: str

class RevenueLeakageResponse(BaseModel):
    store_id: str
    total_leakage_daily: float
    total_leakage_monthly: float
    leakages: List[LeakageItem]


