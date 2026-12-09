-- ==============================================================================
-- GUNTUR CHILLI HARVEST COMPASS (మిర్చి మిత్రుడు)
-- Relational Database Schema (PostgreSQL DDL)
-- Focus: Guntur APMC Mandi, Cold Storage Belt & Quantitative Market Advisory
-- ==============================================================================

-- Enable UUID extension if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ------------------------------------------------------------------------------
-- 1. CHILLI VARIETIES MASTER
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS chilli_varieties (
    variety_code VARCHAR(20) PRIMARY KEY, -- 'TEJA_S17', 'SANNAM_334', 'DD_341', 'FATKI'
    english_name VARCHAR(100) NOT NULL,
    telugu_name VARCHAR(100) NOT NULL,
    grade_category VARCHAR(50) NOT NULL,   -- 'Export Premium', 'Domestic Staple', 'Color/Oleoresin', 'Residual'
    heat_shu_min INTEGER,                  -- Scoville Heat Units min
    heat_shu_max INTEGER,                  -- Scoville Heat Units max
    color_asta_min NUMERIC(5,2),           -- ASTA Color value min
    color_asta_max NUMERIC(5,2),           -- ASTA Color value max
    primary_markets TEXT[],                -- e.g. ARRAY['China', 'Vietnam', 'Thailand']
    seasonality_elasticity NUMERIC(4,2) DEFAULT 1.00, -- Multiplier for global demand cycles
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Seed Varieties
INSERT INTO chilli_varieties (variety_code, english_name, telugu_name, grade_category, heat_shu_min, heat_shu_max, color_asta_min, color_asta_max, primary_markets, seasonality_elasticity)
VALUES
('TEJA_S17', 'Teja (S17)', 'తేజ (S17)', 'Export Premium', 75000, 100000, 40.00, 60.00, ARRAY['China', 'Vietnam', 'Thailand', 'Sri Lanka'], 1.25),
('SANNAM_334', 'Sannam (S4 / 334)', 'సన్నం (S4 / 334)', 'Domestic Staple', 25000, 35000, 50.00, 70.00, ARRAY['Domestic FMCG', 'Bangladesh', 'Middle East'], 1.00),
('DD_341', '341 / DD / Byadgi', '341 / డీడీ / బ్యాడిగి', 'Color/Oleoresin', 15000, 25000, 110.00, 160.00, ARRAY['Oleoresin Extractors', 'Domestic Masala', 'Europe'], 1.15),
('FATKI', 'Fatki / Medium Fatki', 'తాలు / మీడియం', 'Residual / Low-tier', 10000, 25000, 20.00, 45.00, ARRAY['Commercial Curry Powder', 'Industrial Oil Blends'], 0.85)
ON CONFLICT (variety_code) DO UPDATE 
SET english_name = EXCLUDED.english_name,
    telugu_name = EXCLUDED.telugu_name;

-- ------------------------------------------------------------------------------
-- 2. MANDI DAILY ARRIVALS (GUNTUR APMC YARD TOTALS)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS mandi_arrivals_daily (
    arrival_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    arrival_date DATE NOT NULL UNIQUE,
    total_bags INTEGER NOT NULL CHECK (total_bags >= 0),
    total_metric_tonnes NUMERIC(10,2),
    congestion_status VARCHAR(20) NOT NULL, -- 'LOW_BULLISH' (<40k), 'MODERATE' (40k-80k), 'HIGH_BEARISH' (>80k)
    market_sentiment VARCHAR(30) NOT NULL,  -- 'Strongly Bullish', 'Neutral', 'Depressed Glut'
    yard_status VARCHAR(30) DEFAULT 'ACTIVE_TRADING', -- 'ACTIVE_TRADING', 'HOLIDAY', 'HEAVY_RAIN'
    source_url TEXT DEFAULT 'https://agmarknet.gov.in',
    ingested_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_arrivals_date ON mandi_arrivals_daily(arrival_date DESC);

-- ------------------------------------------------------------------------------
-- 3. VARIETY SPOT PRICES (DAILY AGMARKNET / GUNTUR YARD RATES)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS variety_spot_prices (
    price_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    price_date DATE NOT NULL,
    variety_code VARCHAR(20) NOT NULL REFERENCES chilli_varieties(variety_code) ON DELETE RESTRICT,
    min_price_qtl NUMERIC(10,2) NOT NULL CHECK (min_price_qtl > 0),
    max_price_qtl NUMERIC(10,2) NOT NULL CHECK (max_price_qtl >= min_price_qtl),
    modal_price_qtl NUMERIC(10,2) NOT NULL CHECK (modal_price_qtl BETWEEN min_price_qtl AND max_price_qtl),
    daily_change_pct NUMERIC(5,2) DEFAULT 0.00,
    arrival_bags INTEGER DEFAULT 0 CHECK (arrival_bags >= 0),
    source_type VARCHAR(40) DEFAULT 'OFFICIAL_GOVT_API', -- 'OFFICIAL_GOVT_API', 'OFFICIAL_ENAM', 'OFFICIAL_AGMARKNET', 'YOUTUBE_FEED'
    source_name VARCHAR(150) DEFAULT 'OGD data.gov.in (Agmarknet)',
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_variety_date UNIQUE(price_date, variety_code)
);

CREATE INDEX IF NOT EXISTS idx_spot_variety_date ON variety_spot_prices(variety_code, price_date DESC);

-- ------------------------------------------------------------------------------
-- 4. COLD STORAGE FACILITIES (GUNTUR BELT)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS cold_storage_facilities (
    facility_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    facility_name VARCHAR(150) NOT NULL,
    cluster_area VARCHAR(100) NOT NULL,    -- 'Kakani', 'Perecherla', 'Chilakaluripet', 'Annavaram', 'Autonagar'
    total_capacity_bags INTEGER NOT NULL,
    current_occupancy_bags INTEGER DEFAULT 0,
    monthly_rent_per_quintal NUMERIC(6,2) DEFAULT 30.00,
    season_rent_per_bag NUMERIC(6,2) DEFAULT 140.00,
    temperature_celsius NUMERIC(4,2) DEFAULT 6.5,
    humidity_pct NUMERIC(4,2) DEFAULT 65.0,
    contact_phone VARCHAR(20),
    contact_person VARCHAR(100),
    latitude NUMERIC(9,6),
    longitude NUMERIC(9,6),
    is_fssai_certified BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Seed Guntur Cold Storage Clusters
INSERT INTO cold_storage_facilities (facility_name, cluster_area, total_capacity_bags, current_occupancy_bags, monthly_rent_per_quintal, season_rent_per_bag, contact_phone, contact_person)
VALUES
('Sri Lakshmi Tirupatamma Cold Storage', 'Kakani', 150000, 112000, 30.00, 145.00, '+91 863 2234110', 'V. Venkateswara Rao'),
('Perecherla Spice Cold Chain Infrastructure', 'Perecherla', 120000, 84000, 28.50, 135.00, '+91 863 2258900', 'K. Sambasiva Rao'),
('Chilakaluripet Agro Vaults', 'Chilakaluripet', 100000, 68000, 27.00, 130.00, '+91 8647 254332', 'N. Srinivasa Murthy'),
('Annavaram Highway Cold Preserves', 'Annavaram', 80000, 52000, 31.00, 150.00, '+91 863 2291244', 'P. Ramakrishna'),
('Amaravati Agri Cold Terminal', 'Autonagar', 90000, 71000, 32.00, 155.00, '+91 863 2348877', 'M. Subba Rao');

-- ------------------------------------------------------------------------------
-- 5. USER / FARMER HOLDINGS (PORTFOLIO TRACKER)
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS user_holdings (
    holding_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    farmer_name VARCHAR(150) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    village VARCHAR(100),
    mandal VARCHAR(100),
    variety_code VARCHAR(20) NOT NULL REFERENCES chilli_varieties(variety_code),
    bag_count INTEGER NOT NULL CHECK (bag_count > 0),
    bag_weight_kg NUMERIC(6,2) DEFAULT 40.00 CHECK (bag_weight_kg > 0),
    total_quintals NUMERIC(10,2) GENERATED ALWAYS AS ((bag_count * bag_weight_kg) / 100.00) STORED,
    storage_facility_id UUID REFERENCES cold_storage_facilities(facility_id),
    stored_date DATE NOT NULL,
    pledge_loan_taken BOOLEAN DEFAULT FALSE,
    pledge_advance_pct NUMERIC(5,2) DEFAULT 70.00, -- Loan sanction % of spot price
    pledge_interest_monthly_pct NUMERIC(4,2) DEFAULT 1.25, -- Monthly rate ~1.25%
    initial_spot_price NUMERIC(10,2),
    status VARCHAR(20) DEFAULT 'IN_STORAGE', -- 'IN_STORAGE', 'SOLD_FROM_AC', 'SOLD_IN_MANDI'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_holdings_farmer ON user_holdings(phone_number);

-- ------------------------------------------------------------------------------
-- 6. ADVISORY CALCULATION LOGS & AUDIT TRAIL
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS advisory_logs (
    log_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    variety_code VARCHAR(20) NOT NULL REFERENCES chilli_varieties(variety_code),
    evaluation_date DATE NOT NULL,
    current_spot_price NUMERIC(10,2) NOT NULL,
    recommended_signal VARCHAR(20) NOT NULL, -- 'HOLD_AC', 'SELL_NOW', 'NEUTRAL'
    optimal_target_month VARCHAR(20),       -- e.g. 'Nov 2026'
    optimal_horizon_months INTEGER,
    forecasted_price_qtl NUMERIC(10,2),
    storage_rent_cost_qtl NUMERIC(10,2),
    shrinkage_loss_qtl NUMERIC(10,2),
    finance_interest_cost_qtl NUMERIC(10,2),
    net_realized_price_qtl NUMERIC(10,2),
    net_profit_diff_qtl NUMERIC(10,2),
    calculation_params_json JSONB,
    generated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ------------------------------------------------------------------------------
-- 7. EXPORT INDICATORS & GLOBAL SIGNALS
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS export_indicators (
    indicator_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    recorded_date DATE NOT NULL,
    destination_country VARCHAR(100) NOT NULL,
    demand_intensity VARCHAR(30) NOT NULL, -- 'PEAK_BUYING', 'MODERATE', 'SEASONAL_OFF', 'RESTRICTED'
    event_trigger VARCHAR(150),           -- e.g. 'Chinese New Year Stocking', 'Vietnam Oleoresin Demand'
    sentiment VARCHAR(20) NOT NULL,        -- 'BULLISH', 'BEARISH', 'NEUTRAL'
    headline_en TEXT NOT NULL,
    headline_te TEXT NOT NULL,
    source_attribution VARCHAR(150),
    source_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Seed Export Signals
INSERT INTO export_indicators (recorded_date, destination_country, demand_intensity, event_trigger, sentiment, headline_en, headline_te, source_attribution)
VALUES
('2026-11-20', 'China', 'PEAK_BUYING', 'Chinese New Year 2027 Advance Procurement', 'BULLISH', 
 'Chinese buyers actively bidding for Teja S17 ahead of January shipping cut-offs.', 
 'జనవరి షిప్పింగ్ గడువుకు ముందు చైనా వ్యాపారులు తేజ రకం కోసం ముమ్మరంగా కొనుగోలు చేస్తున్నారు.', 'Guntur Yard Trade Association'),
('2026-11-18', 'Domestic India', 'MODERATE', 'Spice Conglomerate Winter Blends', 'NEUTRAL', 
 'North Indian masala manufacturers maintaining steady warehouse off-take.', 
 'ఉత్తర భారతదేశ మసాలా కంపెనీలు సాధారణ స్థాయిలో కొనుగోళ్లు జరుపుతున్నాయి.', 'Indian Spices Board'),
('2026-11-15', 'Guntur Yard', 'MODERATE', 'Early arrivals increase to 28,000 bags', 'BEARISH', 
 'Daily arrivals touched 28,800 bags; yard space comfortable but bids cautious.', 
 'యార్డుకు రోజువారీ రాక 28,800 బస్తాలకు చేరింది; వ్యాపారులు ఆచితూచి కోట్ చేస్తున్నారు.', 'Eenadu Agri Bureau');

-- ------------------------------------------------------------------------------
-- 7B. YOUTUBE DAILY YARD PRICE BULLETINS
-- ------------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS youtube_price_reports (
    report_id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    report_date DATE NOT NULL,
    channel_name VARCHAR(150) NOT NULL,
    video_title TEXT NOT NULL,
    video_url TEXT NOT NULL UNIQUE,
    published_label VARCHAR(80),
    extracted_prices_json JSONB DEFAULT '{}'::jsonb,
    extracted_bags INTEGER,
    ingested_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_youtube_reports_date ON youtube_price_reports(report_date DESC);

-- ------------------------------------------------------------------------------
-- 8. USEFUL VIEWS
-- ------------------------------------------------------------------------------

-- Latest snapshot for dashboard
CREATE OR REPLACE VIEW v_latest_yard_snapshot AS
WITH latest_date AS (
    SELECT MAX(arrival_date) AS max_date FROM mandi_arrivals_daily
)
SELECT 
    a.arrival_date,
    a.total_bags,
    a.congestion_status,
    a.market_sentiment,
    v.variety_code,
    v.english_name,
    v.telugu_name,
    p.modal_price_qtl,
    p.min_price_qtl,
    p.max_price_qtl,
    p.daily_change_pct,
    p.arrival_bags AS variety_bags
FROM mandi_arrivals_daily a
CROSS JOIN chilli_varieties v
LEFT JOIN variety_spot_prices p ON p.price_date = a.arrival_date AND p.variety_code = v.variety_code
WHERE a.arrival_date = (SELECT max_date FROM latest_date)
ORDER BY v.variety_code;
