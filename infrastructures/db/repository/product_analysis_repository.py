# -*- coding: utf-8 -*-
# @Author: yaccii
# @Description: Product analysis repository.

from __future__ import annotations

import uuid
from typing import Optional, List, Dict, Any
from datetime import datetime

from sqlalchemy import select, update, delete, desc, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from domains.product_analysis_domain import (
    ProductProfile,
    ProductPerformanceMetrics,
    ProductHealthScore,
    PricePoint,
    ReviewSummary,
    SalesEstimate,
)
from infrastructures.db.orm.product_analysis_orm import (
    ProductProfilesORM,
    ProductPerformanceMetricsORM,
    ProductHealthScoresORM,
)
from infrastructures.db.repository.repository_base import now_ts


class ProductAnalysisRepository:
    """Repository for product analysis data."""

    # -------- Product Profiles --------

    @staticmethod
    async def create_profile(
        db: AsyncSession,
        *,
        asin: str,
        brand: str,
        category: str,
        subcategory: Optional[str] = None,
        launch_date: int,
        current_price: float,
        currency: str = "USD",
        historical_prices: Optional[List[PricePoint]] = None,
        review_summary: Optional[ReviewSummary] = None,
        sales_estimate: Optional[SalesEstimate] = None,
        competitor_count: int = 0,
        market_position: str = "follower",
    ) -> ProductProfilesORM:
        """Create a new product profile."""
        profile_id = f"profile_{uuid.uuid4().hex[:16]}"

        profile = ProductProfilesORM(
            profile_id=profile_id,
            asin=asin,
            brand=brand,
            category=category,
            subcategory=subcategory,
            launch_date=launch_date,
            current_price=current_price,
            currency=currency,
            historical_prices=(
                [p.to_dict() for p in historical_prices]
                if historical_prices
                else []
            ),
            review_summary=review_summary.to_dict() if review_summary else None,
            sales_estimate=sales_estimate.to_dict() if sales_estimate else None,
            competitor_count=competitor_count,
            market_position=market_position,
            last_analyzed=now_ts(),
        )

        db.add(profile)
        await db.flush()
        return profile

    @staticmethod
    async def get_profile(
        db: AsyncSession,
        *,
        profile_id: Optional[str] = None,
        asin: Optional[str] = None,
    ) -> Optional[ProductProfilesORM]:
        """Get a product profile by ID or ASIN."""
        stmt = select(ProductProfilesORM)

        if profile_id:
            stmt = stmt.where(ProductProfilesORM.profile_id == profile_id)
        elif asin:
            stmt = stmt.where(ProductProfilesORM.asin == asin)
        else:
            return None

        res = await db.execute(stmt)
        return res.scalars().first()

    @staticmethod
    async def update_profile(
        db: AsyncSession,
        *,
        profile_id: str,
        current_price: Optional[float] = None,
        historical_prices: Optional[List[PricePoint]] = None,
        review_summary: Optional[ReviewSummary] = None,
        sales_estimate: Optional[SalesEstimate] = None,
        competitor_count: Optional[int] = None,
        market_position: Optional[str] = None,
    ) -> int:
        """Update a product profile."""
        values = {}

        if current_price is not None:
            values["current_price"] = current_price
        if historical_prices is not None:
            values["historical_prices"] = [p.to_dict() for p in historical_prices]
        if review_summary is not None:
            values["review_summary"] = review_summary.to_dict()
        if sales_estimate is not None:
            values["sales_estimate"] = sales_estimate.to_dict()
        if competitor_count is not None:
            values["competitor_count"] = competitor_count
        if market_position is not None:
            values["market_position"] = market_position

        values["last_analyzed"] = now_ts()

        if not values:
            return 0

        stmt = (
            update(ProductProfilesORM)
            .where(ProductProfilesORM.profile_id == profile_id)
            .values(**values)
        )

        res = await db.execute(stmt)
        return res.rowcount

    @staticmethod
    async def list_profiles(
        db: AsyncSession,
        *,
        category: Optional[str] = None,
        brand: Optional[str] = None,
        market_position: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        order_by: str = "last_analyzed",
        order_desc: bool = True,
    ) -> List[ProductProfilesORM]:
        """List product profiles with filters."""
        stmt = select(ProductProfilesORM)

        if category:
            stmt = stmt.where(ProductProfilesORM.category == category)
        if brand:
            stmt = stmt.where(ProductProfilesORM.brand == brand)
        if market_position:
            stmt = stmt.where(ProductProfilesORM.market_position == market_position)

        # Ordering
        order_column = getattr(ProductProfilesORM, order_by, ProductProfilesORM.last_analyzed)
        if order_desc:
            stmt = stmt.order_by(desc(order_column))
        else:
            stmt = stmt.order_by(order_column)

        stmt = stmt.offset(offset).limit(limit)

        res = await db.execute(stmt)
        return list(res.scalars().all())

    @staticmethod
    async def delete_profile(db: AsyncSession, *, profile_id: str) -> int:
        """Delete a product profile."""
        stmt = delete(ProductProfilesORM).where(ProductProfilesORM.profile_id == profile_id)
        res = await db.execute(stmt)
        return res.rowcount

    # -------- Product Performance Metrics --------

    @staticmethod
    async def create_performance_metrics(
        db: AsyncSession,
        *,
        asin: str,
        period: str,
        conversion_rate: float = 0.0,
        bounce_rate: float = 0.0,
        avg_session_duration: float = 0.0,
        revenue_estimate: float = 0.0,
        profit_margin: float = 0.0,
        roi: float = 0.0,
        customer_acquisition_cost: float = 0.0,
        page_views: int = 0,
        add_to_cart_rate: float = 0.0,
        purchase_frequency: float = 0.0,
        market_share: float = 0.0,
        price_position_index: float = 0.0,
    ) -> ProductPerformanceMetricsORM:
        """Create performance metrics for a product."""
        metrics_id = f"metrics_{uuid.uuid4().hex[:16]}"

        metrics = ProductPerformanceMetricsORM(
            metrics_id=metrics_id,
            asin=asin,
            period=period,
            conversion_rate=conversion_rate,
            bounce_rate=bounce_rate,
            avg_session_duration=avg_session_duration,
            revenue_estimate=revenue_estimate,
            profit_margin=profit_margin,
            roi=roi,
            customer_acquisition_cost=customer_acquisition_cost,
            page_views=page_views,
            add_to_cart_rate=add_to_cart_rate,
            purchase_frequency=purchase_frequency,
            market_share=market_share,
            price_position_index=price_position_index,
        )

        db.add(metrics)
        await db.flush()
        return metrics

    @staticmethod
    async def get_latest_metrics(
        db: AsyncSession,
        *,
        asin: str,
        period: Optional[str] = None,
    ) -> Optional[ProductPerformanceMetricsORM]:
        """Get the latest performance metrics for a product."""
        stmt = select(ProductPerformanceMetricsORM).where(
            ProductPerformanceMetricsORM.asin == asin
        )

        if period:
            stmt = stmt.where(ProductPerformanceMetricsORM.period == period)

        stmt = stmt.order_by(desc(ProductPerformanceMetricsORM.created_at)).limit(1)

        res = await db.execute(stmt)
        return res.scalars().first()

    @staticmethod
    async def list_metrics_history(
        db: AsyncSession,
        *,
        asin: str,
        period: Optional[str] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[ProductPerformanceMetricsORM]:
        """List historical performance metrics for a product."""
        stmt = select(ProductPerformanceMetricsORM).where(
            ProductPerformanceMetricsORM.asin == asin
        )

        if period:
            stmt = stmt.where(ProductPerformanceMetricsORM.period == period)

        stmt = stmt.order_by(desc(ProductPerformanceMetricsORM.created_at))
        stmt = stmt.offset(offset).limit(limit)

        res = await db.execute(stmt)
        return list(res.scalars().all())

    # -------- Product Health Scores --------

    @staticmethod
    async def create_health_score(
        db: AsyncSession,
        *,
        asin: str,
        calculated_date: int,
        market_score: float = 0.0,
        financial_score: float = 0.0,
        customer_score: float = 0.0,
        operational_score: float = 0.0,
        overall_health_score: float = 0.0,
        risk_level: str = "medium",
        risk_factors: Optional[List[str]] = None,
        improvement_areas: Optional[List[str]] = None,
        priority_actions: Optional[List[str]] = None,
        analysis_version: str = "1.0",
        confidence_level: float = 0.0,
    ) -> ProductHealthScoresORM:
        """Create a product health score."""
        score_id = f"health_{uuid.uuid4().hex[:16]}"

        health_score = ProductHealthScoresORM(
            score_id=score_id,
            asin=asin,
            calculated_date=calculated_date,
            market_score=market_score,
            financial_score=financial_score,
            customer_score=customer_score,
            operational_score=operational_score,
            overall_health_score=overall_health_score,
            risk_level=risk_level,
            risk_factors=risk_factors or [],
            improvement_areas=improvement_areas or [],
            priority_actions=priority_actions or [],
            analysis_version=analysis_version,
            confidence_level=confidence_level,
        )

        db.add(health_score)
        await db.flush()
        return health_score

    @staticmethod
    async def get_latest_health_score(
        db: AsyncSession,
        *,
        asin: str,
    ) -> Optional[ProductHealthScoresORM]:
        """Get the latest health score for a product."""
        stmt = (
            select(ProductHealthScoresORM)
            .where(ProductHealthScoresORM.asin == asin)
            .order_by(desc(ProductHealthScoresORM.calculated_date))
            .limit(1)
        )

        res = await db.execute(stmt)
        return res.scalars().first()

    @staticmethod
    async def get_health_score_trend(
        db: AsyncSession,
        *,
        asin: str,
        limit: int = 10,
    ) -> List[ProductHealthScoresORM]:
        """Get health score trend for a product."""
        stmt = (
            select(ProductHealthScoresORM)
            .where(ProductHealthScoresORM.asin == asin)
            .order_by(desc(ProductHealthScoresORM.calculated_date))
            .limit(limit)
        )

        res = await db.execute(stmt)
        return list(res.scalars().all())

    @staticmethod
    async def get_products_by_health_score(
        db: AsyncSession,
        *,
        min_score: Optional[float] = None,
        max_score: Optional[float] = None,
        risk_level: Optional[str] = None,
        category: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[ProductHealthScoresORM]:
        """Get products filtered by health score criteria."""
        # Need to join with profiles for category filter
        stmt = select(ProductHealthScoresORM)

        if category:
            stmt = (
                stmt.join(ProductProfilesORM, ProductHealthScoresORM.asin == ProductProfilesORM.asin)
                .where(ProductProfilesORM.category == category)
            )

        if min_score is not None:
            stmt = stmt.where(ProductHealthScoresORM.overall_health_score >= min_score)
        if max_score is not None:
            stmt = stmt.where(ProductHealthScoresORM.overall_health_score <= max_score)
        if risk_level:
            stmt = stmt.where(ProductHealthScoresORM.risk_level == risk_level)

        stmt = (
            stmt.order_by(desc(ProductHealthScoresORM.overall_health_score))
            .offset(offset)
            .limit(limit)
        )

        res = await db.execute(stmt)
        return list(res.scalars().all())

    # -------- Utility Methods --------

    @staticmethod
    async def get_complete_product_analysis(
        db: AsyncSession,
        *,
        asin: str,
    ) -> Dict[str, Any]:
        """Get complete product analysis including profile, metrics, and health score."""
        profile = await ProductAnalysisRepository.get_profile(db, asin=asin)
        if not profile:
            return {}

        latest_metrics = await ProductAnalysisRepository.get_latest_metrics(db, asin=asin, period="30d")
        latest_health = await ProductAnalysisRepository.get_latest_health_score(db, asin=asin)

        return {
            "profile": profile,
            "performance_metrics": latest_metrics,
            "health_score": latest_health,
        }