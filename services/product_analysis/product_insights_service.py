# -*- coding: utf-8 -*-
# @Author: yaccii
# @Description: Product insights service.

from __future__ import annotations

import time
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from domains.error_domain import AppError
from domains.product_analysis_domain import (
    ProductProfile,
    ProductPerformanceMetrics,
    ProductHealthScore,
    PricePoint,
    ReviewSummary,
    SalesEstimate,
    MarketPosition,
    RiskLevel,
    ProductAnalysisRequest,
    ProductAnalysisResponse,
)
from infrastructures.db.repository.product_analysis_repository import ProductAnalysisRepository
from infrastructures.db.repository.spider_results_repository import SpiderResultsRepository
from services.voc.review_analyzer import ReviewOverviewAnalyzer
from services.voc.market_product_details_analyzer import MarketProductDetailsAnalyzer


class ProductInsightsService:
    """Service for generating product insights and analysis."""

    def __init__(self):
        self.repository = ProductAnalysisRepository()
        self.spider_repo = SpiderResultsRepository()
        self.review_analyzer = ReviewOverviewAnalyzer()
        self.market_analyzer = MarketProductDetailsAnalyzer()

    async def generate_product_profile(
        self,
        db: AsyncSession,
        spider_db: AsyncSession,
        *,
        asin: str,
        site_code: str = "US",
        force_refresh: bool = False,
    ) -> ProductProfile:
        """Generate or retrieve a product profile."""
        # Check if we have a recent profile
        if not force_refresh:
            existing = await self.repository.get_profile(db, asin=asin)
            if existing and existing.last_analyzed > int(time.time()) - 86400:  # 24 hours
                # Convert ORM to domain model
                return self._orm_to_profile_domain(existing)

        # Fetch product data from spider results
        listing_data = await self.market_analyzer._fetch_listing_snapshot(
            spider_db, site_code=site_code, asin=asin
        )

        if not listing_data:
            raise AppError(
                code="product.not_found",
                message=f"Product {asin} not found in spider results",
                http_status=404,
            )

        # Fetch reviews for summary
        reviews = await self.spider_repo.get_reviews_by_asin(
            spider_db, site_code=site_code, asin=asin, limit=100
        )

        # Create review summary
        review_summary = None
        if reviews:
            review_summary = ReviewSummary(
                total_reviews=len(reviews),
                average_rating=sum(r.stars for r in reviews) / len(reviews) if reviews else 0,
                rating_distribution=self._calculate_rating_distribution(reviews),
                recent_trend=self._analyze_review_trend(reviews),
            )

        # Estimate sales (simplified - would need actual sales data)
        sales_estimate = SalesEstimate(
            estimated_monthly_sales=self._estimate_monthly_sales(listing_data),
            confidence_level=0.7,
            data_source="BSR_estimate",
            last_updated=int(time.time()),
        )

        # Count competitors (simplified)
        competitor_count = await self._estimate_competitor_count(spider_db, site_code, listing_data)

        # Determine market position
        market_position = self._determine_market_position(listing_data, competitor_count)

        # Create price points
        historical_prices = await self._fetch_historical_prices(spider_db, site_code, asin)

        # Create profile
        profile = ProductProfile(
            profile_id=f"profile_{asin}_{int(time.time())}",
            asin=asin,
            brand=listing_data.get("brand", "Unknown"),
            category=listing_data.get("category_path", "Unknown").split(">")[0] if listing_data.get("category_path") else "Unknown",
            subcategory=listing_data.get("category_path", "Unknown").split(">")[-1] if listing_data.get("category_path") else None,
            launch_date=listing_data.get("first_available_date", int(time.time())),
            current_price=float(listing_data.get("price", 0.0)),
            currency="USD",
            historical_prices=historical_prices,
            review_summary=review_summary,
            sales_estimate=sales_estimate,
            competitor_count=competitor_count,
            market_position=market_position,
        )

        # Save to database
        await self._save_profile_to_db(db, profile)

        return profile

    async def calculate_performance_metrics(
        self,
        db: AsyncSession,
        spider_db: AsyncSession,
        *,
        asin: str,
        period: str = "30d",
        site_code: str = "US",
    ) -> ProductPerformanceMetrics:
        """Calculate performance metrics for a product."""
        # In a real implementation, this would integrate with analytics data
        # For now, we'll create simulated metrics based on available data

        # Get recent reviews for engagement metrics
        reviews = await self.spider_repo.get_reviews_by_asin(
            spider_db, site_code=site_code, asin=asin, limit=200
        )

        # Get listing data for price and market position
        listing_data = await self.market_analyzer._fetch_listing_snapshot(
            spider_db, site_code=site_code, asin=asin
        )

        # Calculate metrics
        metrics = ProductPerformanceMetrics(
            metrics_id=f"metrics_{asin}_{period}_{int(time.time())}",
            asin=asin,
            period=period,
            conversion_rate=self._estimate_conversion_rate(listing_data, reviews),
            bounce_rate=self._estimate_bounce_rate(listing_data),
            avg_session_duration=self._estimate_session_duration(listing_data),
            revenue_estimate=self._estimate_revenue(listing_data, period),
            profit_margin=self._estimate_profit_margin(listing_data),
            roi=self._estimate_roi(listing_data),
            customer_acquisition_cost=self._estimate_cac(listing_data),
            page_views=self._estimate_page_views(listing_data, period),
            add_to_cart_rate=self._estimate_add_to_cart_rate(listing_data),
            purchase_frequency=self._estimate_purchase_frequency(reviews),
            market_share=self._estimate_market_share(listing_data),
            price_position_index=self._calculate_price_position_index(listing_data),
        )

        # Save to database
        await self.repository.create_performance_metrics(
            db,
            asin=metrics.asin,
            period=metrics.period,
            conversion_rate=metrics.conversion_rate,
            bounce_rate=metrics.bounce_rate,
            avg_session_duration=metrics.avg_session_duration,
            revenue_estimate=metrics.revenue_estimate,
            profit_margin=metrics.profit_margin,
            roi=metrics.roi,
            customer_acquisition_cost=metrics.customer_acquisition_cost,
            page_views=metrics.page_views,
            add_to_cart_rate=metrics.add_to_cart_rate,
            purchase_frequency=metrics.purchase_frequency,
            market_share=metrics.market_share,
            price_position_index=metrics.price_position_index,
        )

        return metrics

    async def assess_product_health(
        self,
        db: AsyncSession,
        spider_db: AsyncSession,
        *,
        asin: str,
        site_code: str = "US",
    ) -> ProductHealthScore:
        """Assess overall product health."""
        # Get latest profile and metrics
        profile = await self.generate_product_profile(db, spider_db, asin=asin, site_code=site_code)
        metrics = await self.calculate_performance_metrics(db, spider_db, asin=asin, period="30d", site_code=site_code)

        # Calculate component scores
        market_score = self._calculate_market_score(profile, metrics)
        financial_score = self._calculate_financial_score(metrics)
        customer_score = self._calculate_customer_score(profile)
        operational_score = self._calculate_operational_score(profile, metrics)

        # Calculate overall score (weighted average)
        overall_score = (
            market_score * 0.3 +
            financial_score * 0.3 +
            customer_score * 0.25 +
            operational_score * 0.15
        )

        # Determine risk level
        risk_level = self._determine_risk_level(overall_score, metrics)

        # Identify risk factors
        risk_factors = self._identify_risk_factors(profile, metrics, overall_score)

        # Generate improvement recommendations
        improvement_areas = self._generate_improvement_areas(profile, metrics, overall_score)
        priority_actions = self._prioritize_actions(improvement_areas, risk_factors)

        # Create health score
        health_score = ProductHealthScore(
            score_id=f"health_{asin}_{int(time.time())}",
            asin=asin,
            calculated_date=int(time.time()),
            market_score=market_score,
            financial_score=financial_score,
            customer_score=customer_score,
            operational_score=operational_score,
            overall_health_score=overall_score,
            risk_level=risk_level,
            risk_factors=risk_factors,
            improvement_areas=improvement_areas,
            priority_actions=priority_actions,
            analysis_version="1.0",
            confidence_level=0.8,  # Would be calculated based on data quality
        )

        # Save to database
        await self.repository.create_health_score(
            db,
            asin=health_score.asin,
            calculated_date=health_score.calculated_date,
            market_score=health_score.market_score,
            financial_score=health_score.financial_score,
            customer_score=health_score.customer_score,
            operational_score=health_score.operational_score,
            overall_health_score=health_score.overall_health_score,
            risk_level=health_score.risk_level.value,
            risk_factors=health_score.risk_factors,
            improvement_areas=health_score.improvement_areas,
            priority_actions=health_score.priority_actions,
            analysis_version=health_score.analysis_version,
            confidence_level=health_score.confidence_level,
        )

        return health_score

    async def get_complete_analysis(
        self,
        db: AsyncSession,
        spider_db: AsyncSession,
        *,
        request: ProductAnalysisRequest,
    ) -> ProductAnalysisResponse:
        """Get complete product analysis."""
        start_time = time.time()

        profile = await self.generate_product_profile(
            db, spider_db,
            asin=request.asin,
            force_refresh=request.force_refresh,
        )

        metrics = await self.calculate_performance_metrics(
            db, spider_db,
            asin=request.asin,
            period="30d",
        )

        health_score = await self.assess_product_health(
            db, spider_db,
            asin=request.asin,
        )

        duration = time.time() - start_time

        return ProductAnalysisResponse(
            profile=profile,
            performance_metrics=metrics,
            health_score=health_score,
            analysis_duration=duration,
            data_sources=["spider_results", "market_analysis", "review_analysis"],
        )

    # -------------------------------------------------------------------------
    # Helper Methods (simplified implementations)
    # -------------------------------------------------------------------------

    def _orm_to_profile_domain(self, orm_obj) -> ProductProfile:
        """Convert ORM object to domain model."""
        # Simplified conversion - would need proper mapping
        return ProductProfile(
            profile_id=orm_obj.profile_id,
            asin=orm_obj.asin,
            brand=orm_obj.brand,
            category=orm_obj.category,
            subcategory=orm_obj.subcategory,
            launch_date=orm_obj.launch_date,
            current_price=orm_obj.current_price,
            currency=orm_obj.currency,
            historical_prices=[PricePoint(**p) for p in orm_obj.historical_prices] if orm_obj.historical_prices else [],
            review_summary=ReviewSummary(**orm_obj.review_summary) if orm_obj.review_summary else None,
            sales_estimate=SalesEstimate(**orm_obj.sales_estimate) if orm_obj.sales_estimate else None,
            competitor_count=orm_obj.competitor_count,
            market_position=MarketPosition(orm_obj.market_position),
            last_analyzed=orm_obj.last_analyzed,
            created_at=orm_obj.created_at,
            updated_at=orm_obj.updated_at,
        )

    async def _save_profile_to_db(self, db: AsyncSession, profile: ProductProfile):
        """Save profile to database."""
        # Check if profile already exists
        existing = await self.repository.get_profile(db, asin=profile.asin)

        if existing:
            # Update existing profile
            await self.repository.update_profile(
                db,
                profile_id=existing.profile_id,
                current_price=profile.current_price,
                historical_prices=profile.historical_prices,
                review_summary=profile.review_summary,
                sales_estimate=profile.sales_estimate,
                competitor_count=profile.competitor_count,
                market_position=profile.market_position.value,
            )
        else:
            # Create new profile
            await self.repository.create_profile(
                db,
                asin=profile.asin,
                brand=profile.brand,
                category=profile.category,
                subcategory=profile.subcategory,
                launch_date=profile.launch_date,
                current_price=profile.current_price,
                currency=profile.currency,
                historical_prices=profile.historical_prices,
                review_summary=profile.review_summary,
                sales_estimate=profile.sales_estimate,
                competitor_count=profile.competitor_count,
                market_position=profile.market_position.value,
            )

    def _calculate_rating_distribution(self, reviews: List) -> Dict[int, int]:
        """Calculate star rating distribution."""
        distribution = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
        for review in reviews:
            if 1 <= review.stars <= 5:
                distribution[review.stars] += 1
        return distribution

    def _analyze_review_trend(self, reviews: List) -> str:
        """Analyze recent review trend."""
        if len(reviews) < 10:
            return "stable"

        # Simplified trend analysis
        recent_reviews = sorted(reviews, key=lambda x: x.review_time or 0, reverse=True)[:20]
        if len(recent_reviews) < 5:
            return "stable"

        avg_recent = sum(r.stars for r in recent_reviews[:5]) / 5
        avg_older = sum(r.stars for r in recent_reviews[5:10]) / 5 if len(recent_reviews) >= 10 else avg_recent

        if avg_recent > avg_older + 0.5:
            return "increasing"
        elif avg_recent < avg_older - 0.5:
            return "decreasing"
        else:
            return "stable"

    def _estimate_monthly_sales(self, listing_data: Dict) -> int:
        """Estimate monthly sales from BSR."""
        bsr = listing_data.get("bsr_rank", 0)
        if bsr <= 0:
            return 0

        # Simplified BSR to sales estimation
        if bsr <= 1000:
            return 1000
        elif bsr <= 5000:
            return 500
        elif bsr <= 10000:
            return 250
        elif bsr <= 50000:
            return 100
        else:
            return 50

    async def _estimate_competitor_count(self, spider_db: AsyncSession, site_code: str, listing_data: Dict) -> int:
        """Estimate number of competitors in same category."""
        category = listing_data.get("category_path", "")
        if not category:
            return 0

        # Simplified - would need actual competitor analysis
        return 10  # Placeholder

    def _determine_market_position(self, listing_data: Dict, competitor_count: int) -> MarketPosition:
        """Determine market position based on BSR and competition."""
        bsr = listing_data.get("bsr_rank", 0)
        price = listing_data.get("price", 0)

        if bsr <= 1000 and price > 50:
            return MarketPosition.LEADER
        elif bsr <= 5000 and competitor_count < 20:
            return MarketPosition.CHALLENGER
        elif competitor_count > 50:
            return MarketPosition.NICHE
        else:
            return MarketPosition.FOLLOWER

    async def _fetch_historical_prices(self, spider_db: AsyncSession, site_code: str, asin: str) -> List[PricePoint]:
        """Fetch historical price data."""
        # Simplified - would need actual historical price tracking
        return [
            PricePoint(timestamp=int(time.time()) - 86400 * 7, price=49.99),
            PricePoint(timestamp=int(time.time()) - 86400 * 3, price=47.99),
            PricePoint(timestamp=int(time.time()), price=45.99),
        ]

    # Additional helper methods for metric calculations
    def _estimate_conversion_rate(self, listing_data: Dict, reviews: List) -> float:
        """Estimate conversion rate."""
        bsr = listing_data.get("bsr_rank", 0)
        if bsr <= 1000:
            return 0.15
        elif bsr <= 5000:
            return 0.10
        elif bsr <= 20000:
            return 0.05
        else:
            return 0.02

    def _estimate_bounce_rate(self, listing_data: Dict) -> float:
        """Estimate bounce rate."""
        return 0.4  # Placeholder

    def _estimate_session_duration(self, listing_data: Dict) -> float:
        """Estimate average session duration."""
        return 120.0  # Placeholder

    def _estimate_revenue(self, listing_data: Dict, period: str) -> float:
        """Estimate revenue for period."""
        monthly_sales = self._estimate_monthly_sales(listing_data)
        price = listing_data.get("price", 0)

        if period == "7d":
            return monthly_sales * price / 4.3
        elif period == "30d":
            return monthly_sales * price
        elif period == "90d":
            return monthly_sales * price * 3
        else:
            return monthly_sales * price

    def _estimate_profit_margin(self, listing_data: Dict) -> float:
        """Estimate profit margin."""
        return 0.25  # Placeholder

    def _estimate_roi(self, listing_data: Dict) -> float:
        """Estimate return on investment."""
        return 1.5  # Placeholder

    def _estimate_cac(self, listing_data: Dict) -> float:
        """Estimate customer acquisition cost."""
        return 10.0  # Placeholder

    def _estimate_page_views(self, listing_data: Dict, period: str) -> int:
        """Estimate page views."""
        monthly_sales = self._estimate_monthly_sales(listing_data)
        conversion_rate = self._estimate_conversion_rate(listing_data, [])

        if conversion_rate > 0:
            estimated_views = monthly_sales / conversion_rate
        else:
            estimated_views = monthly_sales * 100

        if period == "7d":
            return int(estimated_views / 4.3)
        elif period == "30d":
            return int(estimated_views)
        elif period == "90d":
            return int(estimated_views * 3)
        else:
            return int(estimated_views)

    def _estimate_add_to_cart_rate(self, listing_data: Dict) -> float:
        """Estimate add to cart rate."""
        return 0.08  # Placeholder

    def _estimate_purchase_frequency(self, reviews: List) -> float:
        """Estimate purchase frequency."""
        if not reviews:
            return 1.0

        # Simplified: assume some repeat purchases
        return 1.2

    def _estimate_market_share(self, listing_data: Dict) -> float:
        """Estimate market share."""
        bsr = listing_data.get("bsr_rank", 0)
        if bsr <= 100:
            return 0.15
        elif bsr <= 1000:
            return 0.05
        elif bsr <= 10000:
            return 0.01
        else:
            return 0.001

    def _calculate_price_position_index(self, listing_data: Dict) -> float:
        """Calculate price position index (0-1)."""
        price = listing_data.get("price", 0)
        # Simplified: assume $0-100 range
        return min(price / 100, 1.0)

    # Health score calculation methods
    def _calculate_market_score(self, profile: ProductProfile, metrics: ProductPerformanceMetrics) -> float:
        """Calculate market score."""
        score = 0.0

        # BSR ranking
        bsr_score = 100 - min(profile.competitor_count * 2, 50)
        score += bsr_score * 0.3

        # Market share
        market_share_score = metrics.market_share * 1000  # Convert to 0-100 scale
        score += market_share_score * 0.3

        # Growth potential
        growth_score = 70 if profile.market_position == MarketPosition.LEADER else 50
        score += growth_score * 0.4

        return min(score, 100)

    def _calculate_financial_score(self, metrics: ProductPerformanceMetrics) -> float:
        """Calculate financial score."""
        score = 0.0

        # Profit margin
        margin_score = metrics.profit_margin * 200  # Convert 0-0.5 to 0-100
        score += margin_score * 0.4

        # ROI
        roi_score = min(metrics.roi * 20, 100)  # Convert to 0-100
        score += roi_score * 0.3

        # Revenue growth (simplified)
        revenue_score = min(metrics.revenue_estimate / 1000, 100)  # Scale down
        score += revenue_score * 0.3

        return min(score, 100)

    def _calculate_customer_score(self, profile: ProductProfile) -> float:
        """Calculate customer score."""
        if not profile.review_summary:
            return 50.0

        score = 0.0

        # Average rating
        rating_score = profile.review_summary.average_rating * 20  # 5*20=100
        score += rating_score * 0.6

        # Review count
        count_score = min(profile.review_summary.total_reviews / 10, 30)  # Up to 30 points
        score += count_score

        # Rating distribution (penalize low ratings)
        low_ratings = (
            profile.review_summary.rating_distribution.get(1, 0) +
            profile.review_summary.rating_distribution.get(2, 0)
        )
        total = sum(profile.review_summary.rating_distribution.values())
        if total > 0:
            low_ratio = low_ratings / total
            penalty = low_ratio * 30  # Up to 30 point penalty
            score -= penalty

        return max(min(score, 100), 0)

    def _calculate_operational_score(self, profile: ProductProfile, metrics: ProductPerformanceMetrics) -> float:
        """Calculate operational score."""
        score = 70.0  # Base score

        # Price stability (simplified)
        if len(profile.historical_prices) > 1:
            prices = [p.price for p in profile.historical_prices]
            price_volatility = (max(prices) - min(prices)) / (sum(prices) / len(prices))
            if price_volatility < 0.1:
                score += 10
            elif price_volatility > 0.3:
                score -= 15

        # Conversion rate
        if metrics.conversion_rate > 0.1:
            score += 10
        elif metrics.conversion_rate < 0.02:
            score -= 10

        # Bounce rate
        if metrics.bounce_rate < 0.3:
            score += 10
        elif metrics.bounce_rate > 0.7:
            score -= 15

        return max(min(score, 100), 0)

    def _determine_risk_level(self, overall_score: float, metrics: ProductPerformanceMetrics) -> RiskLevel:
        """Determine risk level."""
        if overall_score >= 80 and metrics.profit_margin > 0.2:
            return RiskLevel.LOW
        elif overall_score >= 60 or metrics.profit_margin > 0.1:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.HIGH

    def _identify_risk_factors(self, profile: ProductProfile, metrics: ProductPerformanceMetrics, overall_score: float) -> List[str]:
        """Identify risk factors."""
        risk_factors = []

        if overall_score < 60:
            risk_factors.append("low_overall_score")

        if profile.review_summary and profile.review_summary.average_rating < 3.5:
            risk_factors.append("low_customer_rating")

        if metrics.profit_margin < 0.1:
            risk_factors.append("low_profit_margin")

        if metrics.conversion_rate < 0.03:
            risk_factors.append("low_conversion_rate")

        if profile.competitor_count > 50:
            risk_factors.append("high_competition")

        if profile.market_position == MarketPosition.NICHE:
            risk_factors.append("niche_market")

        return risk_factors

    def _generate_improvement_areas(self, profile: ProductProfile, metrics: ProductPerformanceMetrics, overall_score: float) -> List[str]:
        """Generate improvement area recommendations."""
        areas = []

        if metrics.conversion_rate < 0.05:
            areas.append("improve_conversion_rate")

        if profile.review_summary and profile.review_summary.average_rating < 4.0:
            areas.append("improve_product_quality")

        if metrics.profit_margin < 0.15:
            areas.append("optimize_costs")

        if profile.competitor_count > 30:
            areas.append("differentiate_from_competitors")

        if metrics.bounce_rate > 0.5:
            areas.append("improve_listing_quality")

        return areas

    def _prioritize_actions(self, improvement_areas: List[str], risk_factors: List[str]) -> List[str]:
        """Prioritize improvement actions."""
        priority_map = {
            "improve_conversion_rate": "High priority: Optimize product listing and images",
            "improve_product_quality": "High priority: Address common customer complaints",
            "optimize_costs": "Medium priority: Review supply chain and logistics",
            "differentiate_from_competitors": "Medium priority: Enhance unique selling points",
            "improve_listing_quality": "High priority: Update title, bullets, and descriptions",
        }

        actions = []
        for area in improvement_areas:
            if area in priority_map:
                actions.append(priority_map[area])

        # Add risk-specific actions
        if "low_profit_margin" in risk_factors:
            actions.append("Critical: Increase prices or reduce costs immediately")

        if "high_competition" in risk_factors:
            actions.append("Consider niche targeting or bundle offerings")

        return actions[:5]  # Return top 5 actions