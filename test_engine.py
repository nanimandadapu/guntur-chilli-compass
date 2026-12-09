"""
Unit and Integration Tests for Guntur Chilli Harvest Compass Advisory Engine.
Verifies:
- Net Realization Equation: P_realized = P_expected - Rent - Shrinkage - Finance
- Zero pledge loan toggle behaviour
- Congestion threshold classification
- Boundary values and error resistance
"""

import unittest
from datetime import date
from engine import (
    AdvisorySignal,
    ChilliAdvisoryEngine,
    DEFAULT_VARIETIES,
    MarketCongestion,
    StorageCostParams,
)
from scraper import AgmarknetGunturScraper


class TestChilliAdvisoryEngine(unittest.TestCase):

    def setUp(self):
        self.engine = ChilliAdvisoryEngine()

    def test_net_realization_formula_exactness(self):
        """
        Verify the mathematical formula:
        P_realized = P_expected - (C_rent * t) - (P_current * L_shrink) - C_finance(t)
        """
        spot = 20000.0
        expected = 24000.0
        horizon = 3
        rent_rate = 30.0
        shrinkage_rate = 4.0  # 4%
        advance_pct = 70.0    # 70% of 20000 = 14000
        monthly_interest = 1.25  # 1.25% of 14000 = 175/month

        params = StorageCostParams(
            rent_per_quintal_monthly=rent_rate,
            shrinkage_pct=shrinkage_rate,
            pledge_loan_taken=True,
            pledge_advance_pct=advance_pct,
            monthly_interest_rate_pct=monthly_interest,
            threshold_margin=1500.0
        )

        p_real, rent, shrink, interest, gain = self.engine.calculate_net_realization(
            current_spot=spot,
            expected_spot=expected,
            horizon_months=horizon,
            params=params
        )

        # Expected manual calculations:
        # rent = 30 * 3 = 90.0
        # shrink = 20000 * 0.04 = 800.0
        # interest = (20000 * 0.70) * (1.25 / 100) * 3 = 14000 * 0.0125 * 3 = 525.0
        # total carrying = 90 + 800 + 525 = 1415.0
        # p_real = 24000 - 1415 = 22585.0
        # gain = 22585 - 20000 = 2585.0
        self.assertEqual(rent, 90.0)
        self.assertEqual(shrink, 800.0)
        self.assertEqual(interest, 525.0)
        self.assertEqual(p_real, 22585.0)
        self.assertEqual(gain, 2585.0)

    def test_zero_pledge_loan_toggle(self):
        """
        If farmer has not taken a pledge loan, interest cost must be exactly 0.0.
        """
        spot = 20000.0
        expected = 22000.0
        horizon = 2
        params = StorageCostParams(
            rent_per_quintal_monthly=30.0,
            shrinkage_pct=4.0,
            pledge_loan_taken=False  # No loan!
        )

        p_real, rent, shrink, interest, gain = self.engine.calculate_net_realization(
            current_spot=spot,
            expected_spot=expected,
            horizon_months=horizon,
            params=params
        )

        self.assertEqual(interest, 0.0)
        # rent = 60, shrink = 800 -> total cost = 860
        # p_real = 22000 - 860 = 21140
        self.assertEqual(p_real, 21140.0)
        self.assertEqual(gain, 1140.0)

    def test_congestion_classification(self):
        """
        Verify Agmarknet daily yard congestion tiers:
        <40k: Low Bullish, 40-80k: Moderate, >80k: High Bearish
        """
        self.assertEqual(self.engine.classify_congestion(25000), MarketCongestion.LOW_BULLISH)
        self.assertEqual(self.engine.classify_congestion(65000), MarketCongestion.MODERATE)
        self.assertEqual(self.engine.classify_congestion(95000), MarketCongestion.HIGH_BEARISH)

    def test_farmer_lot_calculator_proportions(self):
        """
        Test farmer lot scaling: 100 bags @ 40kg = 40 quintals.
        Verify revenue math scales proportionally with quintals.
        """
        lot = self.engine.calculate_farmer_stock(
            variety_code="TEJA_S17",
            bag_count=100,
            bag_weight_kg=40.0,
            current_spot=20000.0
        )
        self.assertEqual(lot.total_quintals, 40.0)
        self.assertEqual(lot.immediate_gross_revenue, 40.0 * 20000.0)
        self.assertEqual(lot.storage_net_revenue, round(40.0 * lot.net_realized_price, 2))
        self.assertEqual(
            lot.net_extra_gain_loss,
            round(lot.storage_net_revenue - lot.immediate_gross_revenue, 2)
        )

    def test_sell_now_signal_when_costs_dominate(self):
        """
        When carrying costs exceed expected price growth, signal must be SELL_NOW.
        """
        # Flat future price expectation with high rent & interest
        flat_params = StorageCostParams(
            rent_per_quintal_monthly=80.0,
            shrinkage_pct=6.0,
            pledge_loan_taken=True,
            monthly_interest_rate_pct=2.5,
            threshold_margin=1000.0
        )
        # Set spot high in March (harvest glut), where expected price drops
        march_date = date(2026, 3, 15)
        advisory = self.engine.generate_advisory(
            variety_code="FATKI",
            current_spot=14000.0,
            from_date=march_date,
            params=flat_params
        )
        self.assertEqual(advisory.signal, AdvisorySignal.SELL_NOW)


class TestAgmarknetAndYouTubeScraper(unittest.TestCase):

    def setUp(self):
        self.scraper = AgmarknetGunturScraper()

    def test_data_gov_record_parsing(self):
        sample_records = [
            {
                "state": "Andhra Pradesh",
                "district": "Guntur",
                "market": "Guntur",
                "commodity": "Chillies",
                "variety": "Teja",
                "arrival_date": "09/12/2026",
                "min_price": "17500",
                "max_price": "22500",
                "modal_price": "20500",
            },
            {
                "state": "Andhra Pradesh",
                "district": "Guntur",
                "market": "Guntur",
                "commodity": "Onion",
                "variety": "Local",
                "arrival_date": "09/12/2026",
                "min_price": "1500",
                "max_price": "2200",
                "modal_price": "1800",
            },
        ]
        parsed = self.scraper.parse_data_gov_records(sample_records)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0].variety_code, "TEJA_S17")
        self.assertEqual(parsed[0].modal_price, 20500.0)
        self.assertEqual(parsed[0].data_date, "2026-12-09")

    def test_youtube_title_price_extraction(self):
        title = "Guntur Mirchi Rate Today | Teja 21,200 | 334: 18500 | 341 22500 | Talu 12,000 | 35,000 Bags"
        prices, bags = self.scraper.extract_prices_from_youtube_text(title)
        self.assertEqual(prices["TEJA_S17"], 21200.0)
        self.assertEqual(prices["SANNAM_334"], 18500.0)
        self.assertEqual(prices["DD_341"], 22500.0)
        self.assertEqual(prices["FATKI"], 12000.0)
        self.assertEqual(bags, 35000)


if __name__ == "__main__":
    unittest.main()
