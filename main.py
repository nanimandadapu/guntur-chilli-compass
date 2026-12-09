"""
GUNTUR CHILLI HARVEST COMPASS - FASTAPI REST API SERVER
Production-grade REST API powering the Guntur Chilli Harvest Compass web & mobile application.

Features:
- Quantitative Decision Engine integration
- Real-time Guntur APMC yard arrivals and spot prices
- Farmer lot Net Realization calculator with customizable loan and storage parameters
- 90-day historical price trends
- Season calendar & global export signals
- Full bilingual metadata (Telugu & English)
- Swagger/OpenAPI documentation at /docs
"""

import os
from datetime import date, datetime, timedelta
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Local application imports
from engine import (
    AdvisoryResult,
    AdvisorySignal,
    ChilliAdvisoryEngine,
    DEFAULT_VARIETIES,
    FarmerStockCalculation,
    StorageCostParams,
)
from scraper import (
    AgmarknetGunturScraper,
    OFFICIAL_GOVT_SOURCES,
    YOUTUBE_CHANNELS,
)

app = FastAPI(
    title="Guntur Chilli Harvest Compass API (మిర్చి మిత్రుడు)",
    description="Quantitative decision advisory engine and APMC market metrics for dry red chilli farmers in Guntur, Andhra Pradesh.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Enable permissive CORS for mobile apps, localhost, and file:// origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = ChilliAdvisoryEngine()
scraper = AgmarknetGunturScraper()

# ------------------------------------------------------------------------------
# Pydantic Request & Response Models
# ------------------------------------------------------------------------------

class StorageParamsInput(BaseModel):
    rent_per_quintal_monthly: float = Field(30.0, description="Monthly cold store rent per quintal in INR")
    shrinkage_pct: float = Field(4.0, description="Physical weight loss / moisture loss in %")
    pledge_loan_taken: bool = Field(True, description="Whether warehouse receipt pledge loan was taken")
    pledge_advance_pct: float = Field(70.0, description="Pledge loan advance as % of spot value")
    monthly_interest_rate_pct: float = Field(1.25, description="Monthly interest on pledge loan in %")
    threshold_margin: float = Field(1500.0, description="Safety threshold margin in INR/quintal to trigger HOLD")


class FarmerLotCalculateRequest(BaseModel):
    variety_code: str = Field("TEJA_S17", description="Variety code: TEJA_S17, SANNAM_334, DD_341, FATKI")
    bag_count: int = Field(100, ge=1, le=100000, description="Number of bags")
    bag_weight_kg: float = Field(40.0, ge=10.0, le=100.0, description="Weight per bag in kilograms")
    current_spot_price: Optional[float] = Field(None, ge=1000.0, description="Custom current spot price in INR/quintal")
    storage_date: Optional[str] = Field(None, description="Date stored in AC (YYYY-MM-DD)")
    cost_params: Optional[StorageParamsInput] = None


# Static dataset of Guntur Cold Storage Belt clusters
COLD_STORAGE_DIRECTORY = [
    {
        "id": "cs-1",
        "name": "Sri Lakshmi Tirupatamma Cold Storage",
        "cluster": "Kakani",
        "distance_km": "4.2 km from Mirchi Yard",
        "capacity_bags": "1,50,000",
        "occupancy_pct": 74,
        "monthly_rent_qtl": 30.0,
        "seasonal_rent_bag": 145.0,
        "phone": "+91 863 2234110",
        "features": ["NH16 Direct Access", "Modern Dehumidifiers", "24x7 Power Backup"],
    },
    {
        "id": "cs-2",
        "name": "Perecherla Spice Cold Chain Infrastructure",
        "cluster": "Perecherla",
        "distance_km": "11.5 km",
        "capacity_bags": "1,20,000",
        "occupancy_pct": 70,
        "monthly_rent_qtl": 28.5,
        "seasonal_rent_bag": 135.0,
        "phone": "+91 863 2258900",
        "features": ["Chitti Loan Desk", "Electronic Weighbridge", "Insured"],
    },
    {
        "id": "cs-3",
        "name": "Chilakaluripet Agro Vaults",
        "cluster": "Chilakaluripet",
        "distance_km": "32.0 km",
        "capacity_bags": "1,00,000",
        "occupancy_pct": 68,
        "monthly_rent_qtl": 27.0,
        "seasonal_rent_bag": 130.0,
        "phone": "+91 8647 254332",
        "features": ["Lowest Rent in Belt", "Bulk Discount > 500 bags"],
    },
    {
        "id": "cs-4",
        "name": "Annavaram Highway Cold Preserves",
        "cluster": "Annavaram",
        "distance_km": "18.0 km",
        "capacity_bags": "80,000",
        "occupancy_pct": 65,
        "monthly_rent_qtl": 31.0,
        "seasonal_rent_bag": 150.0,
        "phone": "+91 863 2291244",
        "features": ["Zero Drip Refrigeration", "Export Grade Certification"],
    },
    {
        "id": "cs-5",
        "name": "Amaravati Agri Cold Terminal",
        "cluster": "Autonagar",
        "distance_km": "2.8 km from Mirchi Yard",
        "capacity_bags": "90,000",
        "occupancy_pct": 79,
        "monthly_rent_qtl": 32.0,
        "seasonal_rent_bag": 155.0,
        "phone": "+91 863 2348877",
        "features": ["Walking distance to Yard", "Immediate Delivery"],
    },
]

MARKET_SIGNALS = [
    {
        "id": "sig-1",
        "date": "2026-11-20",
        "source": "Guntur Mirchi Yard Commission Agents Association",
        "sentiment": "BULLISH",
        "category": "Export Procurement",
        "headline_en": "Chinese buyers actively placing advance orders for Teja (S17) ahead of January shipment deadlines.",
        "headline_te": "జనవరి షిప్పింగ్ గడువు దృష్ట్యా చైనా వ్యాపారులు తేజ రకం కోసం ముందస్తు ఆర్డర్లు ఇస్తున్నారు.",
        "impact": "Bullish for Teja S17 holding through Dec-Jan."
    },
    {
        "id": "sig-2",
        "date": "2026-11-17",
        "source": "Agmarknet APMC Daily Report",
        "sentiment": "BEARISH",
        "category": "Arrival Glut",
        "headline_en": "Daily yard arrivals touched 28,886 bags. Traders cautious on bidding high for medium grade pods.",
        "headline_te": "యార్డుకు రోజువారీ రాక 28,886 బస్తాలకు చేరింది. వ్యాపారులు మీడియం రకానికి సాధారణ ధరలే ఆఫర్ చేస్తున్నారు.",
        "impact": "Short-term spot consolidation in Mandi yard."
    },
    {
        "id": "sig-3",
        "date": "2026-10-28",
        "source": "Spices Board India Export Circular",
        "sentiment": "BULLISH",
        "category": "Acreage & Yield",
        "headline_en": "Khammam and Warangal sowing acreage down by 14% due to irregular monsoon; Guntur cold stocks crucial.",
        "headline_te": "వర్షాభావం వల్ల ఖమ్మం, వరంగల్ ప్రాంతాల్లో మిర్చి సాగు విస్తీర్ణం 14% తగ్గింది; గుంటూరు నిల్వలకు డిమాండ్ ఉండవచ్చు.",
        "impact": "Strong floor price support for high-grade chilli."
    },
    {
        "id": "sig-4",
        "date": "2026-09-15",
        "source": "Domestic Spice Federation",
        "sentiment": "NEUTRAL",
        "category": "Domestic Restock",
        "headline_en": "National spice conglomerates (MDH, Everest, Aachi) completed Q2 restocking from AC storages.",
        "headline_te": "ప్రముఖ మసాలా బ్రాండ్లు తమ రెండో త్రైమాసిక నిల్వలను శీతల గిడ్డంగుల నుండి కొనుగోలు పూర్తి చేసుకున్నాయి.",
        "impact": "Domestic buying enters normal seasonal maintenance pace."
    }
]

# ------------------------------------------------------------------------------
# REST API Endpoints
# ------------------------------------------------------------------------------

@app.get("/", tags=["System"])
def root_endpoint():
    """Serves the Single Page Application or API metadata."""
    html_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "index.html")
    if os.path.exists(html_path):
        return FileResponse(html_path, media_type="text/html")
    return {
        "service": "Guntur Chilli Harvest Compass API",
        "name_te": "మిర్చి మిత్రుడు API",
        "status": "online",
        "docs_url": "/docs",
        "current_time": datetime.now().isoformat()
    }


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "engine": "active",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/api/v1/yard-status", tags=["Mandi Operations"])
def get_yard_status(refresh: bool = Query(False, description="Force fresh fetch from Official Govt & YouTube sources")):
    """
    Returns today's live Guntur APMC Mandi metrics, total arrivals,
    congestion level, official government source status, and YouTube updates.
    """
    report = scraper.execute_daily_ingestion() if refresh else scraper.get_latest_or_ingest()
    return {
        "report_date": report.report_date,
        "total_bags": report.total_yard_bags,
        "total_tonnes": report.total_yard_tonnes,
        "congestion_level": report.congestion_level,
        "congestion_sentiment": {
            "en": report.congestion_sentiment_en,
            "te": report.congestion_sentiment_te
        },
        "source": report.source,
        "source_type": report.source_type,
        "sync_time": report.scraped_at,
        "varieties": report.varieties,
        "youtube_updates": report.youtube_updates,
        "source_diagnostics": report.source_diagnostics,
        "official_sources": OFFICIAL_GOVT_SOURCES,
        "youtube_channels": YOUTUBE_CHANNELS,
    }


@app.get("/api/v1/varieties", tags=["Master Data"])
def get_varieties():
    """Returns list of supported Guntur red chilli varieties and parameters."""
    return list(DEFAULT_VARIETIES.values())


@app.get("/api/v1/advisory/{variety_code}", tags=["Advisory Engine"])
def get_variety_advisory(
    variety_code: str,
    spot_price: Optional[float] = Query(None, description="Custom spot price in INR/quintal"),
    rent_monthly: float = Query(30.0, description="Monthly rent per quintal"),
    shrinkage: float = Query(4.0, description="Shrinkage percentage"),
    pledge_loan: bool = Query(True, description="Whether warehouse pledge loan is taken"),
    pledge_advance: float = Query(70.0, description="Loan advance %"),
    loan_interest_monthly: float = Query(1.25, description="Monthly interest rate %"),
    threshold_margin: float = Query(1500.0, description="Net profit threshold for HOLD signal")
):
    """
    Generates quantitative market advisory for a specific variety.
    Computes Net Realized Price over 1 to 9 months and outputs optimal recommendation.
    """
    code_upper = variety_code.upper()
    if code_upper not in DEFAULT_VARIETIES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Variety code '{variety_code}' not recognized. Available: {list(DEFAULT_VARIETIES.keys())}"
        )

    params = StorageCostParams(
        rent_per_quintal_monthly=rent_monthly,
        shrinkage_pct=shrinkage,
        pledge_loan_taken=pledge_loan,
        pledge_advance_pct=pledge_advance,
        monthly_interest_rate_pct=loan_interest_monthly,
        threshold_margin=threshold_margin
    )

    result = engine.generate_advisory(
        variety_code=code_upper,
        current_spot=spot_price,
        params=params
    )
    return result


@app.post("/api/v1/calculate", tags=["Advisory Engine"])
def calculate_farmer_lot(payload: FarmerLotCalculateRequest):
    """
    Custom calculator for individual farmer's stock lot.
    Calculates gross immediate sale revenue vs net realized revenue after cold storage deductions.
    """
    code_upper = payload.variety_code.upper()
    if code_upper not in DEFAULT_VARIETIES:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Variety code '{payload.variety_code}' not recognized."
        )

    cost_params = StorageCostParams()
    if payload.cost_params:
        cost_params = StorageCostParams(
            rent_per_quintal_monthly=payload.cost_params.rent_per_quintal_monthly,
            shrinkage_pct=payload.cost_params.shrinkage_pct,
            pledge_loan_taken=payload.cost_params.pledge_loan_taken,
            pledge_advance_pct=payload.cost_params.pledge_advance_pct,
            monthly_interest_rate_pct=payload.cost_params.monthly_interest_rate_pct,
            threshold_margin=payload.cost_params.threshold_margin,
        )

    calc = engine.calculate_farmer_stock(
        variety_code=code_upper,
        bag_count=payload.bag_count,
        bag_weight_kg=payload.bag_weight_kg,
        current_spot=payload.current_spot_price,
        cost_params=cost_params
    )
    return calc


@app.get("/api/v1/trends/{variety_code}", tags=["Market Intelligence"])
def get_price_trends(variety_code: str, days: int = Query(90, ge=7, le=365)):
    """
    Returns simulated historical daily spot price trajectory for Guntur APMC.
    """
    code_upper = variety_code.upper()
    if code_upper not in DEFAULT_VARIETIES:
        code_upper = "TEJA_S17"

    cfg = DEFAULT_VARIETIES[code_upper]
    base_price = cfg.base_modal_price

    trend_points = []
    today = date.today()

    # Generate realistic smoothed historical curve
    import math
    for i in range(days, -1, -1):
        day_date = today - timedelta(days=i)
        # Seasonal sinusoidal cycle + small jitter
        day_of_year = day_date.timetuple().tm_yday
        cycle = math.sin((day_of_year / 365.0) * 2 * math.pi) * 0.08
        decay_factor = 1.0 - (i / days) * 0.04
        jitter = ((math.sin(i * 1.7) * 43) % 150) - 75
        price = round((base_price * decay_factor * (1 + cycle)) + jitter, 0)
        trend_points.append({
            "date": day_date.strftime("%Y-%m-%d"),
            "display_date": day_date.strftime("%d %b"),
            "modal_price": price,
            "min_price": round(price * 0.85, 0),
            "max_price": round(price * 1.15, 0),
        })

    return {
        "variety_code": code_upper,
        "days": days,
        "trend": trend_points
    }


@app.get("/api/v1/calendar", tags=["Market Intelligence"])
def get_season_calendar():
    """
    Returns 12-month Guntur chilli market calendar with cyclical demand patterns.
    """
    months = [
        {
            "month_num": 1,
            "name_en": "January",
            "name_te": "జనవరి",
            "phase": "CHINA_BUYING",
            "phase_label_en": "Peak China Export Procurement",
            "phase_label_te": "చైనా ఎగుమతుల ముమ్మర కొనుగోలు",
            "sentiment": "BULLISH",
            "historical_factor": 1.09,
            "description_en": "High-volume buying ahead of Chinese New Year; Teja in top demand.",
            "description_te": "చైనీస్ న్యూ ఇయర్ కోసం తేజ రకం ముమ్మర కొనుగోలు."
        },
        {
            "month_num": 2,
            "name_en": "February",
            "name_te": "ఫిబ్రవరి",
            "phase": "HARVEST_START",
            "phase_label_en": "Fresh Crop Arrivals Begin",
            "phase_label_te": "కొత్త పంట రాక ప్రారంభం",
            "sentiment": "NEUTRAL",
            "historical_factor": 0.98,
            "description_en": "First pickings reach mandi yard; buyers test moisture content.",
            "description_te": "మొదటి కోత సరుకు యార్డుకు వస్తుంది; నాణ్యత పరిశీలన."
        },
        {
            "month_num": 3,
            "name_en": "March",
            "name_te": "మార్చి",
            "phase": "HARVEST_GLUT",
            "phase_label_en": "Peak Harvest Glut (>90k bags/day)",
            "phase_label_te": "భారీ రాకల సమయం (>90,000 బస్తాలు/రోజు)",
            "sentiment": "BEARISH",
            "historical_factor": 0.91,
            "description_en": "Mandi yards congested; spot prices face annual downward pressure.",
            "description_te": "యార్డులో సరుకు విపరీతంగా పెరిగి ధరలపై ఒత్తిడి."
        },
        {
            "month_num": 4,
            "name_en": "April",
            "name_te": "ఏప్రిల్",
            "phase": "HARVEST_GLUT",
            "phase_label_en": "Cold Storage Influx",
            "phase_label_te": "శీతల గిడ్డంగులకు సరుకు తరలింపు",
            "sentiment": "BEARISH",
            "historical_factor": 0.93,
            "description_en": "Farmers rush to deposit bags in Kakani/Perecherla cold storages.",
            "description_te": "రైతులు సరుకును కోల్డ్ స్టోరేజీల్లో నిల్వ చేస్తారు."
        },
        {
            "month_num": 5,
            "name_en": "May",
            "name_te": "మే",
            "phase": "SUMMER_RECESS",
            "phase_label_en": "Summer Heat Recess",
            "phase_label_te": "వేసవి సెలవులు / తక్కువ ట్రేడింగ్",
            "sentiment": "NEUTRAL",
            "historical_factor": 0.96,
            "description_en": "Yard trading hours restricted due to extreme heat; arrivals thin out.",
            "description_te": "ఎండల వల్ల యార్డు కార్యకలాపాలు నెమ్మదిస్తాయి."
        },
        {
            "month_num": 6,
            "name_en": "June",
            "name_te": "జూన్",
            "phase": "MONSOON_RESUMPTION",
            "phase_label_en": "Monsoon Trading Resumption",
            "phase_label_te": "వర్షాకాలం / మార్కెట్ పునఃప్రారంభం",
            "sentiment": "NEUTRAL",
            "historical_factor": 1.00,
            "description_en": "Sowing season begins; cold storage stock releases commence.",
            "description_te": "విత్తనాలు నాటే సమయం; కోల్డ్ స్టోర్ల నుండి సరుకు విడుదల."
        },
        {
            "month_num": 7,
            "name_en": "July",
            "name_te": "జూలై",
            "phase": "DOMESTIC_RESTOCK",
            "phase_label_en": "Domestic FMCG Spice Restock",
            "phase_label_te": "దేశీయ మసాలా కంపెనీల కొనుగోలు ప్రారంభం",
            "sentiment": "BULLISH",
            "historical_factor": 1.06,
            "description_en": "Major spice brands (MDH, Everest, Aachi) purchase cold storage stocks.",
            "description_te": "ప్రముఖ మసాలా బ్రాండ్లు నిల్వ సరుకును కొనుగోలు చేస్తాయి."
        },
        {
            "month_num": 8,
            "name_en": "August",
            "name_te": "ఆగస్టు",
            "phase": "DOMESTIC_RESTOCK",
            "phase_label_en": "Peak Domestic Spice Demand",
            "phase_label_te": "దేశీయ మసాలా డిమాండ్ పీక్",
            "sentiment": "BULLISH",
            "historical_factor": 1.08,
            "description_en": "Strong demand for Sannam 334 and 341 color varieties.",
            "description_te": "సన్నం మరియు 341 రకాలకు భారీ డిమాండ్."
        },
        {
            "month_num": 9,
            "name_en": "September",
            "name_te": "సెప్టెంబర్",
            "phase": "DOMESTIC_RESTOCK",
            "phase_label_en": "Pre-Festival Stocking",
            "phase_label_te": "పండుగల ముందస్తు కొనుగోలు",
            "sentiment": "BULLISH",
            "historical_factor": 1.09,
            "description_en": "Dussehra and Diwali industrial consumption drive off-take.",
            "description_te": "దసరా, దీపావళి డిమాండ్ కారణంగా అమ్మకాలు వేగవంతం."
        },
        {
            "month_num": 10,
            "name_en": "October",
            "name_te": "అక్టోబర్",
            "phase": "TRANSITION",
            "phase_label_en": "Festive & Crop Sowing Assessment",
            "phase_label_te": "పంట విస్తీర్ణం అంచనా సమయం",
            "sentiment": "NEUTRAL",
            "historical_factor": 1.05,
            "description_en": "Crop acreage estimates from Andhra & Telangana shape future bets.",
            "description_te": "తెలుగు రాష్ట్రాల సాగు విస్తీర్ణంపై ప్రాథమిక అంచనాలు."
        },
        {
            "month_num": 11,
            "name_en": "November",
            "name_te": "నవంబర్",
            "phase": "CHINA_BUYING",
            "phase_label_en": "China Advance Procurement Begins",
            "phase_label_te": "చైనా ముందస్తు కొనుగోళ్లు ప్రారంభం",
            "sentiment": "BULLISH",
            "historical_factor": 1.07,
            "description_en": "Exporters start booking export-grade Teja lots from cold storages.",
            "description_te": "ఎగుమతిదారులు తేజ సరుకును బుకింగ్ చేసుకుంటారు."
        },
        {
            "month_num": 12,
            "name_en": "December",
            "name_te": "డిసెంబర్",
            "phase": "CHINA_BUYING",
            "phase_label_en": "Peak Export Loading & Shipments",
            "phase_label_te": "ఎగుమతుల రవాణా పీక్ సమయం",
            "sentiment": "BULLISH",
            "historical_factor": 1.12,
            "description_en": "Heavy shipping volume to Qingdao, Haiphong, Bangkok ports.",
            "description_te": "చైనా మరియు ఆగ్నేయాసియా పోర్టులకు భారీ ఎగుమతులు."
        }
    ]
    return {
        "current_month": datetime.now().month,
        "months": months
    }


@app.get("/api/v1/cold-storages", tags=["Cold Storage Belt"])
def get_cold_storages():
    """Returns directory of Guntur cold storage facilities."""
    return COLD_STORAGE_DIRECTORY


@app.get("/api/v1/signals", tags=["Market Intelligence"])
def get_market_signals():
    """Returns curated market intelligence, export reports, and arrival bulletins."""
    return MARKET_SIGNALS


@app.get("/api/v1/sources", tags=["Data Sources"])
def get_data_sources():
    """Returns official Indian/AP government portals and verified YouTube channels for Guntur Mirchi Yard."""
    return {
        "official_govt_sources": OFFICIAL_GOVT_SOURCES,
        "youtube_channels": YOUTUBE_CHANNELS,
    }


@app.get("/api/v1/youtube-updates", tags=["Data Sources"])
def get_youtube_updates(limit: int = Query(5, ge=1, le=15)):
    """Fetches recent daily Guntur Mirchi Yard price reports from verified YouTube channels."""
    updates = scraper.fetch_youtube_yard_updates(max_videos=limit)
    return {
        "count": len(updates),
        "channels": YOUTUBE_CHANNELS,
        "updates": updates,
    }


@app.post("/api/v1/scrape/trigger", tags=["Mandi Operations"])
def trigger_scrape():
    """Manually triggers a multi-source (Govt APIs + YouTube) APMC Guntur data ingestion cycle."""
    report = scraper.execute_daily_ingestion()
    return {
        "status": "success",
        "message": f"Successfully ingested Guntur APMC data for {report.report_date}",
        "source": report.source,
        "source_type": report.source_type,
        "total_bags": report.total_yard_bags,
        "congestion": report.congestion_level,
        "youtube_videos_found": len(report.youtube_updates),
        "diagnostics": report.source_diagnostics,
    }
