# -*- coding: utf-8 -*-
# @Author: yaccii
# @Description: Product analysis ORM models.

from __future__ import annotations

from sqlalchemy import BigInteger, Integer, String, Text, Float, Boolean, Index
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import Mapped, mapped_column

from infrastructures.db.orm.orm_base import Base, TimestampMixin


class ProductProfilesORM(Base, TimestampMixin):
    """Product profiles table."""

    __tablename__ = "product_profiles"

    profile_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    asin: Mapped[str] = mapped_column(String(32), nullable=False)
    brand: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(128), nullable=False)
    subcategory: Mapped[str | None] = mapped_column(String(128), nullable=True)
    launch_date: Mapped[int] = mapped_column(BigInteger, nullable=False)

    current_price: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="USD")

    historical_prices: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    review_summary: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    sales_estimate: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    competitor_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    market_position: Mapped[str] = mapped_column(String(32), nullable=False, default="follower")

    last_analyzed: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)

    __table_args__ = (
        Index("idx_product_profiles_asin", "asin"),
        Index("idx_product_profiles_category", "category"),
        Index("idx_product_profiles_brand", "brand"),
        Index("idx_product_profiles_last_analyzed", "last_analyzed"),
    )


class ProductPerformanceMetricsORM(Base, TimestampMixin):
    """Product performance metrics table."""

    __tablename__ = "product_performance_metrics"

    metrics_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    asin: Mapped[str] = mapped_column(String(32), nullable=False)
    period: Mapped[str] = mapped_column(String(8), nullable=False, comment="7d, 30d, 90d")

    # Sales metrics
    conversion_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    bounce_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    avg_session_duration: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Financial metrics
    revenue_estimate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    profit_margin: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    roi: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    customer_acquisition_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Engagement metrics
    page_views: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    add_to_cart_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    purchase_frequency: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Competition metrics
    market_share: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    price_position_index: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    __table_args__ = (
        Index("idx_product_metrics_asin_period", "asin", "period"),
        Index("idx_product_metrics_asin", "asin"),
        Index("idx_product_metrics_period", "period"),
    )


class ProductHealthScoresORM(Base, TimestampMixin):
    """Product health scores table."""

    __tablename__ = "product_health_scores"

    score_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    asin: Mapped[str] = mapped_column(String(32), nullable=False)
    calculated_date: Mapped[int] = mapped_column(BigInteger, nullable=False)

    # Component scores
    market_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    financial_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    customer_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    operational_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Composite score
    overall_health_score: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    # Risk assessment
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False, default="medium")
    risk_factors: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Improvement recommendations
    improvement_areas: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    priority_actions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)

    # Metadata
    analysis_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0")
    confidence_level: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)

    __table_args__ = (
        Index("idx_product_health_asin_date", "asin", "calculated_date"),
        Index("idx_product_health_asin", "asin"),
        Index("idx_product_health_score", "overall_health_score"),
        Index("idx_product_health_risk", "risk_level"),
    )