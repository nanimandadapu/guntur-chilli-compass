"""
GUNTUR CHILLI HARVEST COMPASS - QUANTITATIVE ADVISORY ENGINE
Decision-support engine for dry red chilli farmers in Guntur APMC, Andhra Pradesh.

Implements the Net Realized Price formula:
    P_realized(t) = P_expected(t) - [C_rent * t] - [P_current * L_shrink] - C_finance(t)

Where:
    - P_current: Current spot modal price in Guntur APMC (INR/quintal)
    - P_expected(t): Forecasted spot price at horizon t months
    - C_rent: Monthly cold storage rent per quintal (INR/qtl/month)
    - L_shrink: Physical moisture shrinkage rate (default: 4.0%)
    - C_finance(t): Accrued interest on warehouse pledge receipt (Chitti loan)
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple


class AdvisorySignal(str, Enum):
    HOLD_AC = "HOLD_AC"          # 🟢 Hold in cold storage
    SELL_NOW = "SELL_NOW"        # 🔴 Sell immediately in Mandi Yard
    NEUTRAL = "NEUTRAL"          # 🟡 Neutral / Monitor arrivals closely


class MarketCongestion(str, Enum):
    LOW_BULLISH = "LOW_BULLISH"      # < 40,000 bags/day
    MODERATE = "MODERATE"            # 40,000 - 80,000 bags/day
    HIGH_BEARISH = "HIGH_BEARISH"    # > 80,000 bags/day


@dataclass
class VarietyConfig:
    code: str
    english_name: str
    telugu_name: str
    base_modal_price: float
    min_price: float
    max_price: float
    daily_change_pct: float
    daily_bags: int
    export_elasticity: float      # Multiplier for China export cycle (Nov-Jan)
    domestic_elasticity: float    # Multiplier for domestic masala restock (Jul-Sep)


# Default benchmark parameters based on Guntur Mirchi Yard dynamics
DEFAULT_VARIETIES: Dict[str, VarietyConfig] = {
    "TEJA_S17": VarietyConfig(
        code="TEJA_S17",
        english_name="Teja (S17)",
        telugu_name="తేజ (S17)",
        base_modal_price=20100.0,
        min_price=17090.0,
        max_price=23320.0,
        daily_change_pct=-0.1,
        daily_bags=10110,
        export_elasticity=1.35,     # Highest responsiveness to China New Year buying
        domestic_elasticity=0.85
    ),
    "SANNAM_334": VarietyConfig(
        code="SANNAM_334",
        english_name="Sannam (S4 / 334)",
        telugu_name="సన్నం 334 (S4)",
        base_modal_price=18400.0,
        min_price=15640.0,
        max_price=21160.0,
        daily_change_pct=0.8,
        daily_bags=8088,
        export_elasticity=0.95,
        domestic_elasticity=1.25     # High responsiveness to domestic brand restocking
    ),
    "DD_341": VarietyConfig(
        code="DD_341",
        english_name="341 / DD / Byadgi",
        telugu_name="341 / డీడీ / బ్యాడిగి",
        base_modal_price=22200.0,
        min_price=18870.0,
        max_price=25750.0,
        daily_change_pct=1.7,
        daily_bags=6355,
        export_elasticity=1.10,
        domestic_elasticity=1.15     # Steady oleoresin & color ASTA premium
    ),
    "FATKI": VarietyConfig(
        code="FATKI",
        english_name="Fatki / Medium Fatki",
        telugu_name="తాలు / మీడియం",
        base_modal_price=12100.0,
        min_price=10290.0,
        max_price=14040.0,
        daily_change_pct=2.1,
        daily_bags=4333,
        export_elasticity=0.70,
        domestic_elasticity=1.05     # Low-tier extraction & curry blending
    ),
}

# Empirical monthly seasonality indices for Guntur dry chilli (relative to baseline 1.0)
# 1=Jan, 2=Feb, ..., 12=Dec
SEASONAL_MONTHLY_INDEX = {
    1: 1.09,   # Jan: High China pre-CNY shipments, inventory tight
    2: 0.98,   # Feb: Early new crop arrivals begin, price dips slightly
    3: 0.91,   # Mar: Peak harvest arrivals (>90,000 bags/day glut, lowest price)
    4: 0.93,   # Apr: Harvest glut continues, cold storage absorption
    5: 0.96,   # May: Mandi yard summer recess / slower arrivals
    6: 1.00,   # Jun: Mandi resumes, monsoon onset, stock balance
    7: 1.06,   # Jul: Domestic spice brands (MDH, Everest) start restocking
    8: 1.08,   # Aug: Peak domestic restocking
    9: 1.09,   # Sep: Strong domestic off-take, festival prep
    10: 1.05,  # Oct: Dussehra demand, transition month
    11: 1.07,  # Nov: Chinese export buyers open advance contracts
    12: 1.12,  # Dec: High-volume export loading for China & Far East
}

MONTH_NAMES_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_NAMES_TE = ["జనవరి", "ఫిబ్రవరి", "మార్చి", "ఏప్రిల్", "మే", "జూన్", "జూలై", "ఆగస్టు", "సెప్టెంబర్", "అక్టోబర్", "నవంబర్", "డిసెంబర్"]


@dataclass
class StorageCostParams:
    rent_per_quintal_monthly: float = 30.0    # INR/quintal/month (~₹12/bag/month for 40kg)
    shrinkage_pct: float = 4.0                # Moisture loss (3% - 5%)
    pledge_loan_taken: bool = True            # Whether Chitti loan was taken
    pledge_advance_pct: float = 70.0          # Loan amount as % of spot value
    monthly_interest_rate_pct: float = 1.25   # Monthly interest (1.0% - 1.5%)
    threshold_margin: float = 1500.0          # Minimum required net profit (INR/qtl)


@dataclass
class HorizonProjection:
    horizon_months: int
    target_month_num: int
    target_month_name_en: str
    target_month_name_te: str
    target_year: int
    expected_spot_price: float
    storage_rent_cost: float
    shrinkage_loss: float
    pledge_interest_cost: float
    total_carrying_cost: float
    net_realized_price: float
    net_gain_per_quintal: float
    is_optimal: bool = False


@dataclass
class AdvisoryResult:
    variety_code: str
    variety_name_en: str
    variety_name_te: str
    current_spot_price: float
    signal: AdvisorySignal
    signal_label_en: str
    signal_label_te: str
    optimal_horizon_months: int
    optimal_target_month_en: str
    optimal_target_month_te: str
    max_net_gain_per_quintal: float
    realized_price_optimal: float
    expected_price_optimal: float
    total_cost_optimal: float
    cost_breakdown: Dict[str, float]
    projections: List[HorizonProjection]
    yard_congestion: MarketCongestion
    summary_en: str
    summary_te: str


@dataclass
class FarmerStockCalculation:
    variety_code: str
    bag_count: int
    bag_weight_kg: float
    total_quintals: float
    current_spot_price: float
    immediate_gross_revenue: float
    optimal_target_month: str
    net_realized_price: float
    storage_net_revenue: float
    net_extra_gain_loss: float
    signal: AdvisorySignal
    cost_deductions_total: float
    monthly_projections: List[Dict]


class ChilliAdvisoryEngine:
    """
    Core Quantitative Decision Engine for Guntur Chilli Farmers.
    """

    def __init__(self, varieties: Optional[Dict[str, VarietyConfig]] = None):
        self.varieties = varieties or DEFAULT_VARIETIES

    @staticmethod
    def classify_congestion(daily_bags: int) -> MarketCongestion:
        if daily_bags > 80000:
            return MarketCongestion.HIGH_BEARISH
        elif daily_bags < 40000:
            return MarketCongestion.LOW_BULLISH
        return MarketCongestion.MODERATE

    def forecast_price(
        self,
        variety_code: str,
        current_spot: float,
        from_month: int,
        horizon_months: int,
        daily_arrival_bags: int = 30000
    ) -> float:
        """
        Derives P_expected(t) by blending historical seasonality indices,
        variety export/domestic elasticity, and short-term yard arrival congestion.
        """
        cfg = self.varieties.get(variety_code, DEFAULT_VARIETIES["TEJA_S17"])
        target_month = ((from_month - 1 + horizon_months) % 12) + 1

        curr_index = SEASONAL_MONTHLY_INDEX.get(from_month, 1.0)
        target_index = SEASONAL_MONTHLY_INDEX.get(target_month, 1.0)

        # Baseline seasonal ratio
        ratio = target_index / curr_index

        # Apply variety-specific export/domestic elasticity
        if target_month in (11, 12, 1):  # Export peak (China New Year)
            weighted_ratio = 1.0 + (ratio - 1.0) * cfg.export_elasticity
        elif target_month in (7, 8, 9):  # Domestic restock
            weighted_ratio = 1.0 + (ratio - 1.0) * cfg.domestic_elasticity
        else:
            weighted_ratio = ratio

        # Congestion factor: if today has heavy glut, spot is depressed; future recovery is higher
        congestion = self.classify_congestion(daily_arrival_bags)
        congestion_modifier = 1.0
        if congestion == MarketCongestion.HIGH_BEARISH:
            congestion_modifier = 1.02  # Mandi currently depressed, higher rebound potential
        elif congestion == MarketCongestion.LOW_BULLISH:
            congestion_modifier = 0.99  # Mandi already hot today

        forecast = current_spot * weighted_ratio * congestion_modifier
        return round(forecast, 2)

    def calculate_net_realization(
        self,
        current_spot: float,
        expected_spot: float,
        horizon_months: int,
        params: StorageCostParams
    ) -> Tuple[float, float, float, float, float]:
        """
        Calculates:
        P_realized = P_expected(t) - [C_rent * t] - [P_current * L_shrink] - C_finance(t)
        
        Returns:
            (net_realized_price, rent_cost, shrink_loss, interest_cost, net_gain_over_spot)
        """
        # 1. Cold storage rent
        rent_cost = round(params.rent_per_quintal_monthly * horizon_months, 2)

        # 2. Moisture shrinkage loss (one-time physical mass loss applied to spot)
        shrink_loss = round(current_spot * (params.shrinkage_pct / 100.0), 2)

        # 3. Warehouse pledge loan (Chitti) interest
        if params.pledge_loan_taken and params.pledge_advance_pct > 0:
            loan_principal = current_spot * (params.pledge_advance_pct / 100.0)
            monthly_interest = loan_principal * (params.monthly_interest_rate_pct / 100.0)
            interest_cost = round(monthly_interest * horizon_months, 2)
        else:
            interest_cost = 0.0

        total_costs = rent_cost + shrink_loss + interest_cost
        net_realized_price = round(expected_spot - total_costs, 2)
        net_gain = round(net_realized_price - current_spot, 2)

        return net_realized_price, rent_cost, shrink_loss, interest_cost, net_gain

    def generate_advisory(
        self,
        variety_code: str,
        current_spot: Optional[float] = None,
        from_date: Optional[date] = None,
        daily_arrival_bags: Optional[int] = None,
        params: Optional[StorageCostParams] = None,
        max_horizon_months: int = 9
    ) -> AdvisoryResult:
        """
        Evaluates full multi-horizon decision matrix and produces an actionable advisory signal.
        """
        cfg = self.varieties.get(variety_code, DEFAULT_VARIETIES["TEJA_S17"])
        eval_date = from_date or date.today()
        spot = current_spot if current_spot is not None else cfg.base_modal_price
        arrivals = daily_arrival_bags if daily_arrival_bags is not None else cfg.daily_bags
        cost_params = params or StorageCostParams()

        congestion = self.classify_congestion(arrivals)
        from_month = eval_date.month
        current_year = eval_date.year

        projections: List[HorizonProjection] = []
        best_gain = -float("inf")
        best_idx = 0

        for h in range(1, max_horizon_months + 1):
            target_m_num = ((from_month - 1 + h) % 12) + 1
            year_add = (from_month - 1 + h) // 12
            target_year = current_year + year_add
            m_en = MONTH_NAMES_EN[target_m_num - 1]
            m_te = MONTH_NAMES_TE[target_m_num - 1]

            exp_price = self.forecast_price(
                variety_code=variety_code,
                current_spot=spot,
                from_month=from_month,
                horizon_months=h,
                daily_arrival_bags=arrivals
            )

            p_real, rent, shrink, interest, gain = self.calculate_net_realization(
                current_spot=spot,
                expected_spot=exp_price,
                horizon_months=h,
                params=cost_params
            )

            total_carrying = round(rent + shrink + interest, 2)

            proj = HorizonProjection(
                horizon_months=h,
                target_month_num=target_m_num,
                target_month_name_en=f"{m_en} {target_year}",
                target_month_name_te=f"{m_te} {target_year}",
                target_year=target_year,
                expected_spot_price=exp_price,
                storage_rent_cost=rent,
                shrinkage_loss=shrink,
                pledge_interest_cost=interest,
                total_carrying_cost=total_carrying,
                net_realized_price=p_real,
                net_gain_per_quintal=gain
            )
            projections.append(proj)

            if gain > best_gain:
                best_gain = gain
                best_idx = h - 1

        # Mark optimal horizon
        projections[best_idx].is_optimal = True
        optimal = projections[best_idx]

        # Determine signal based on threshold rule
        if optimal.net_gain_per_quintal > cost_params.threshold_margin:
            signal = AdvisorySignal.HOLD_AC
            label_en = f"HOLD IN AC (Target: {optimal.target_month_name_en})"
            label_te = f"ఏసీ కోల్డ్ స్టోరేజ్‌లో దాచండి (లక్ష్యం: {optimal.target_month_name_te})"
            summary_en = (
                f"Holding {cfg.english_name} until {optimal.target_month_name_en} yields a net extra gain of "
                f"₹{optimal.net_gain_per_quintal:,.0f}/qtl after deducting cold rent, shrinkage (4%), and pledge loan interest."
            )
            summary_te = (
                f"{cfg.telugu_name} సరుకును {optimal.target_month_name_te} వరకు ఏసీలో నిల్వ చేయడం ద్వారా ఖర్చులు (అద్దె, తరుగు, వడ్డీ) పోనూ "
                f"క్వింటాలుకు ₹{optimal.net_gain_per_quintal:,.0f} అదనపు లాభం లభిస్తుంది."
            )
        elif optimal.net_gain_per_quintal <= 0:
            signal = AdvisorySignal.SELL_NOW
            label_en = "SELL NOW IN MANDI YARD"
            label_te = "ఇప్పుడే యార్డులో అమ్మండి"
            summary_en = (
                f"Storage, shrinkage, and finance overheads outweigh projected price increases "
                f"(Net return is ₹{abs(optimal.net_gain_per_quintal):,.0f}/qtl lower than today's yard price). Selling today secures maximum cash."
            )
            summary_te = (
                f"శీతల గిడ్డంగి ఖర్చులు, తరుగు (4%) మరియు వడ్డీ భారం ఆశించిన ధర పెరుగుదల కంటే ఎక్కువగా ఉన్నాయి. "
                f"ఇప్పుడే యార్డులో అమ్మడం ద్వారా నష్టాన్ని నివారించుకోవచ్చు."
            )
        else:
            signal = AdvisorySignal.NEUTRAL
            label_en = "NEUTRAL / MONITOR ARRIVALS CLOSELY"
            label_te = "సమీక్షించండి / యార్డు రాకను గమనించండి"
            summary_en = (
                f"Projected net margin (₹{optimal.net_gain_per_quintal:,.0f}/qtl) is positive but below the safety threshold of ₹{cost_params.threshold_margin:,.0f}/qtl. "
                f"Monitor daily yard arrivals before committing bags to cold storage."
            )
            summary_te = (
                f"అదనపు నికర లాభం (₹{optimal.net_gain_per_quintal:,.0f}/క్వింటాలు) భద్రతా పరిమితి కంటే తక్కువగా ఉంది. "
                f"కోల్డ్ స్టోరేజీకి తరలించే ముందు రాబోయే వారం యార్డు ధరలను పరిశీలించండి."
            )

        return AdvisoryResult(
            variety_code=cfg.code,
            variety_name_en=cfg.english_name,
            variety_name_te=cfg.telugu_name,
            current_spot_price=spot,
            signal=signal,
            signal_label_en=label_en,
            signal_label_te=label_te,
            optimal_horizon_months=optimal.horizon_months,
            optimal_target_month_en=optimal.target_month_name_en,
            optimal_target_month_te=optimal.target_month_name_te,
            max_net_gain_per_quintal=optimal.net_gain_per_quintal,
            realized_price_optimal=optimal.net_realized_price,
            expected_price_optimal=optimal.expected_spot_price,
            total_cost_optimal=optimal.total_carrying_cost,
            cost_breakdown={
                "rent_per_quintal": optimal.storage_rent_cost,
                "shrinkage_loss_per_quintal": optimal.shrinkage_loss,
                "pledge_interest_per_quintal": optimal.pledge_interest_cost,
                "total_deductions_per_quintal": optimal.total_carrying_cost
            },
            projections=projections,
            yard_congestion=congestion,
            summary_en=summary_en,
            summary_te=summary_te
        )

    def calculate_farmer_stock(
        self,
        variety_code: str,
        bag_count: int,
        bag_weight_kg: float = 40.0,
        current_spot: Optional[float] = None,
        stored_date: Optional[date] = None,
        cost_params: Optional[StorageCostParams] = None
    ) -> FarmerStockCalculation:
        """
        Interactive calculation for farmer-specific lot (bag count, weight, and financing).
        """
        advisory = self.generate_advisory(
            variety_code=variety_code,
            current_spot=current_spot,
            from_date=stored_date,
            params=cost_params
        )

        total_quintals = round((bag_count * bag_weight_kg) / 100.0, 2)
        immediate_gross = round(total_quintals * advisory.current_spot_price, 2)
        storage_net = round(total_quintals * advisory.realized_price_optimal, 2)
        net_diff = round(storage_net - immediate_gross, 2)
        total_costs = round(total_quintals * advisory.total_cost_optimal, 2)

        monthly_projs = []
        for p in advisory.projections:
            gross_future = round(total_quintals * p.expected_spot_price, 2)
            net_future = round(total_quintals * p.net_realized_price, 2)
            extra = round(net_future - immediate_gross, 2)
            monthly_projs.append({
                "month_en": p.target_month_name_en,
                "month_te": p.target_month_name_te,
                "expected_price_qtl": p.expected_spot_price,
                "net_realized_qtl": p.net_realized_price,
                "extra_gain_loss_total": extra,
                "is_optimal": p.is_optimal
            })

        return FarmerStockCalculation(
            variety_code=variety_code,
            bag_count=bag_count,
            bag_weight_kg=bag_weight_kg,
            total_quintals=total_quintals,
            current_spot_price=advisory.current_spot_price,
            immediate_gross_revenue=immediate_gross,
            optimal_target_month=advisory.optimal_target_month_en,
            net_realized_price=advisory.realized_price_optimal,
            storage_net_revenue=storage_net,
            net_extra_gain_loss=net_diff,
            signal=advisory.signal,
            cost_deductions_total=total_costs,
            monthly_projections=monthly_projs
        )


if __name__ == "__main__":
    # Quick sanity check run
    engine = ChilliAdvisoryEngine()
    print("--- TEJA S17 ADVISORY ---")
    teja_adv = engine.generate_advisory("TEJA_S17", current_spot=20100.0)
    print(f"Signal: {teja_adv.signal.value} ({teja_adv.signal_label_en})")
    print(f"Optimal Month: {teja_adv.optimal_target_month_en}")
    print(f"Net Gain/Qtl: ₹{teja_adv.max_net_gain_per_quintal}")
    print(f"Cost Deductions: {teja_adv.cost_breakdown}")

    print("\n--- FARMER STOCK CALCULATOR (100 bags @ 40kg) ---")
    lot = engine.calculate_farmer_stock("TEJA_S17", bag_count=100, bag_weight_kg=40.0)
    print(f"Total Quintals: {lot.total_quintals} qtl")
    print(f"Sell Today Gross: ₹{lot.immediate_gross_revenue:,.2f}")
    print(f"Sell in AC Net ({lot.optimal_target_month}): ₹{lot.storage_net_revenue:,.2f}")
    print(f"Net Difference: ₹{lot.net_extra_gain_loss:,.2f}")
