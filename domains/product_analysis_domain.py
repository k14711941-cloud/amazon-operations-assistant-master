# -*- coding: utf-8 -*-
# @Author: yaccii
# @Description: Product analysis domain data structures.

from __future__ import annotations

from typing import Dict, List, Optional, Any
from enum import IntEnum, StrEnum

from pydantic import Field

from domains.domain_base import DomainModel, now_ts


# -----------------------------
# Product Analysis Enums
# -----------------------------


class RiskLevel(StrEnum):
    """Product risk level classification."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class MarketPosition(StrEnum):
    """Market position classification."""
    LEADER = "leader"
    CHALLENGER = "challenger"
    FOLLOWER = "follower"
    NICHE = "niche"


# -----------------------------
# Supporting Data Models
# -----------------------------


class PricePoint(DomainModel):
    """Historical price data point."""
    timestamp: int
    price: float
    currency: str = "USD"


class ReviewSummary(DomainModel):
    """Summary of product reviews."""
    total_reviews: int
    average_rating: float
    rating_distribution: Dict[int, int]  # star -> count
    recent_trend: str  # increasing/stable/decreasing


class SalesEstimate(DomainModel):
    """Estimated sales data."""
    estimated_monthly_sales: int
    confidence_level: float  # 0.0-1.0
    data_source: str
    last_updated: int


# -----------------------------
# Core Product Analysis Models
# -----------------------------


class ProductProfile(DomainModel):
    """Comprehensive product profile."""
    profile_id: str
    asin: str
    brand: str
    category: str
    subcategory: Optional[str] = None
    launch_date: int
    current_price: float
    currency: str = "USD"
    historical_prices: List[PricePoint] = Field(default_factory=list)
    review_summary: Optional[ReviewSummary] = None
    sales_estimate: Optional[SalesEstimate] = None
    competitor_count: int = 0
    market_position: MarketPosition = MarketPosition.FOLLOWER
    last_analyzed: int = Field(default_factory=now_ts)
    created_at: int = Field(default_factory=now_ts)
    updated_at: int = Field(default_factory=now_ts)


class ProductPerformanceMetrics(DomainModel):
    """Product performance metrics for a specific period."""
    metrics_id: str
    asin: str
    period: str  # e.g., "7d", "30d", "90d"

    # Sales metrics
    conversion_rate: float = 0.0
    bounce_rate: float = 0.0
    avg_session_duration: float = 0.0

    # Financial metrics
    revenue_estimate: float = 0.0
    profit_margin: float = 0.0
    roi: float = 0.0
    customer_acquisition_cost: float = 0.0

    # Engagement metrics
    page_views: int = 0
    add_to_cart_rate: float = 0.0
    purchase_frequency: float = 0.0

    # Competition metrics
    market_share: float = 0.0
    price_position_index: float = 0.0  # 0-1 where 1 is highest price

    created_at: int = Field(default_factory=now_ts)


class ProductHealthScore(DomainModel):
    """Comprehensive product health assessment."""
    score_id: str
    asin: str
    calculated_date: int

    # Component scores (0-100)
    market_score: float = 0.0  # Market position and growth
    financial_score: float = 0.0  # Profitability and ROI
    customer_score: float = 0.0  # Customer satisfaction and loyalty
    operational_score: float = 0.0  # Logistics and fulfillment

    # Composite score
    overall_health_score: float = 0.0

    # Risk assessment
    risk_level: RiskLevel = RiskLevel.MEDIUM
    risk_factors: List[str] = Field(default_factory=list)

    # Improvement recommendations
    improvement_areas: List[str] = Field(default_factory=list)
    priority_actions: List[str] = Field(default_factory=list)

    # Metadata
    analysis_version: str = "1.0"
    confidence_level: float = 0.0
    created_at: int = Field(default_factory=now_ts)


# -----------------------------
# Analysis Request/Response Models
# -----------------------------


class ProductAnalysisRequest(DomainModel):
    """Request for product analysis."""
    asin: str
    include_historical: bool = True
    include_competitors: bool = True
    analysis_depth: str = "standard"  # basic/standard/comprehensive
    force_refresh: bool = False


class ProductAnalysisResponse(DomainModel):
    """Response containing complete product analysis."""
    profile: ProductProfile
    performance_metrics: ProductPerformanceMetrics
    health_score: ProductHealthScore
    analysis_timestamp: int = Field(default_factory=now_ts)
    analysis_duration: float = 0.0  # seconds
    data_sources: List[str] = Field(default_factory=list)