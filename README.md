# 🌶️ మిర్చి మిత్రుడు (Mirchi Mithrudu) · Guntur Chilli Harvest Compass

> **Intelligent Market Advisory Web Application & Quantitative Commodity API Engine for Dry Red Chilli Farmers in Guntur APMC, Andhra Pradesh, India.**

---

## 🌟 Executive Overview & Value Proposition

In the Guntur agricultural belt (Asia's largest dry red chilli marketplace), farmers face a high-stakes financial decision each season:
> **"Should I sell my produce immediately in the Guntur Mandi Yard, or pay for cold storage (AC) to capture peak global/domestic demand months later?"**

Small and marginal farmers frequently fall prey to predatory commission middlemen (*vyaparulu*) who exploit price opacity and fears of cold storage overheads. 

**Mirchi Mithrudu (Guntur Chilli Harvest Compass)** solves this by providing:
1. **Zero-Guesswork Quantitative Math:** Transparent calculation of true net returns after storage rent, physical moisture shrinkage, and warehouse receipt (*Chitti*) pledge loan interest.
2. **Real-Time Agmarknet APMC Ingestion:** Daily tracking of market arrivals, price ranges, and yard congestion indicators.
3. **Global & Domestic Demand Alignment:** Pinpointing China export windows (Chinese New Year procurement) and domestic spice restocking cycles (MDH, Everest, Aachi).
4. **Instant Accessibility for Anyone:** Runs out-of-the-box directly in any web browser without server setup, while also offering a full production FastAPI and PostgreSQL backend.
5. **Farmer-Centric Multilingual Experience:** Built in **Telugu (తెలుగు)** and **English**, featuring a 1-click WhatsApp advisory share button.

---

## 🚀 How to Open and Run

### Option 1: Instant Zero-Friction Access (Anyone Can Open!)
No installation, Python, or server required! Simply double-click or open the web application file directly in any modern browser:
```text
C:\Users\nanim\.gemini\antigravity\scratch\guntur-chilli-compass\index.html
```
* **Fully functional offline & client-side:** Contains an embedded quantitative simulation engine that calculates all Net Realized Price matrices and displays live interactive charts, seasonal cycles, and multilingual views.

---

### Option 2: Run with FastAPI Backend & REST API
To launch the full backend server with interactive Swagger documentation:
```bash
# 1. Navigate to directory
cd C:\Users\nanim\.gemini\antigravity\scratch\guntur-chilli-compass

# 2. Install dependencies
pip install -r requirements.txt

# 3. Start the application
uvicorn main:app --reload --port 8000
```
- **Web App:** Visit `http://localhost:8000` (FastAPI serves `index.html` directly)
- **Interactive API Docs (Swagger):** Visit `http://localhost:8000/docs`
- **ReDoc API Reference:** Visit `http://localhost:8000/redoc`

---

### Option 3: Run with Docker Compose (PostgreSQL + API + Scraper)
```bash
cd C:\Users\nanim\.gemini\antigravity\scratch\guntur-chilli-compass
docker-compose up --build
```
- Automatically initializes the PostgreSQL database using `schema.sql`.
- Launches the FastAPI advisory engine on port `8000`.

---

## 📐 The Quantitative Mathematical Model

The decision engine calculates whether holding produce generates a net positive return over today's immediate mandi sale:

$$P_{realized}(t) = P_{expected}(t) - \left[ C_{rent} \times t \right] - \left[ P_{current} \times L_{shrink} \right] - C_{finance}(t)$$

### Parameters & Definitions
| Symbol | Parameter | Unit | Guntur Standard Benchmark |
| :--- | :--- | :--- | :--- |
| $P_{current}$ | Today's Modal Spot Price | ₹ / quintal | Live APMC Mandi rate |
| $P_{expected}(t)$ | Forecasted Spot Price at month $t$ | ₹ / quintal | Historical seasonality index $\times$ variety elasticity |
| $C_{rent}$ | Cold Storage Monthly Rent | ₹ / quintal / month | ₹25 – ₹35 / qtl / mo (~₹130–₹160 / bag / season) |
| $L_{shrink}$ | Moisture Evaporation Shrinkage | % of mass | 4.0% (3% – 5% natural weight loss) |
| $C_{finance}(t)$ | Warehouse Pledge Loan Interest | ₹ / quintal | $(P_{current} \times \text{Advance \%}) \times \text{Rate} \times t$ (1.0% – 1.5%/mo) |

### Decision Signals
For each horizon $t \in [1, 9]$ months:
$$\Delta P_{net}(t) = P_{realized}(t) - P_{current}$$
Let $t^* = \arg\max_t \Delta P_{net}(t)$ be the horizon with maximum net realization:
- 🟢 **Signal: HOLD IN AC** $\rightarrow$ If $\Delta P_{net}(t^*) > \text{Safety Threshold}$ (e.g. ₹1,500/quintal)
- 🔴 **Signal: SELL NOW (MANDI YARD)** $\rightarrow$ If $\Delta P_{net}(t^*) \le 0$
- 🟡 **Signal: NEUTRAL / MONITOR** $\rightarrow$ If $0 < \Delta P_{net}(t^*) \le \text{Safety Threshold}$

---

## 🌶️ Supported Varieties in Guntur Mandi

1. **Teja (S17 / తేజ):**
   - High heat (SHU 75,000–100,000).
   - Primary export commodity to China, Vietnam, Thailand, and Sri Lanka.
   - High responsiveness to Chinese New Year buying cycle (Nov–Jan).
2. **Sannam (S4 / 334 / సన్నం 334):**
   - Moderate heat (SHU 25,000–35,000).
   - Core domestic culinary and South Asian staple (masala powder, FMCG).
   - Responsive to domestic restocking (Jul–Sep).
3. **341 / DD / Byadgi (341 / డీడీ / బ్యాడిగి):**
   - High ASTA color value (110–160 ASTA), mild heat.
   - Valued for oleoresin extraction, food coloring, and European export.
4. **Fatki / Medium (తాలు / మీడియం తాలు):**
   - Low-tier residual produce, discolored pods.
   - Masala blending and commercial oil extraction.

---

## 🏛️ Guntur Cold Storage Belt Directory

The Guntur belt holds between 35 and 45 lakh bags during peak season:
- **Kakani Cluster:** 15 lakh bags capacity, ~₹30/qtl/month, direct NH16 access.
- **Perecherla Cluster:** 12 lakh bags capacity, ~₹28.5/qtl/month, Chitti loan facility.
- **Chilakaluripet Hub:** 10 lakh bags capacity, ~₹27/qtl/month, lowest rates.
- **Annavaram Highway:** 80,000 bags capacity, ~₹31/qtl/month, export-certified.
- **Autonagar Terminal:** 90,000 bags capacity, ~₹32/qtl/month, closest to Mirchi Yard.

---

## 📅 Annual Market Seasonal Cycles

- **November – January (China Buying Peak):** Heavy advance procurement by Chinese buyers prior to Chinese New Year. Teja surges.
- **February – April (Harvest Glut):** Peak fresh crop arrival in yard (>90,000 bags/day). Yard congestion depresses spot prices.
- **May – June (Summer Recess & Sowing):** Mandi trading hours shorten due to heat; monsoon arrival marks resumption.
- **July – September (Domestic FMCG Restock):** Major spice conglomerates (MDH, Everest, Eastern, Aachi) restock from cold storages.

---

## 🛠️ Project Structure

```text
guntur-chilli-compass/
├── index.html            # Standalone zero-dependency Web Application (Telugu/English)
├── engine.py             # Quantitative Decision Engine implementing Net Realization
├── scraper.py            # Agmarknet APMC daily ingestion & validation background pipeline
├── main.py               # FastAPI REST API endpoints & Swagger docs (/docs)
├── test_engine.py        # Comprehensive mathematical and unit test suite
├── schema.sql            # Production PostgreSQL relational schema & seed data
├── requirements.txt      # Python dependencies
├── Dockerfile            # Container definition
├── docker-compose.yml    # Multi-service stack (PostgreSQL + FastAPI)
└── README.md             # Architecture, math, and operational documentation
```

---

## 📡 REST API Endpoints Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/` | Serves the Web App or API Status |
| `GET` | `/health` | System health and engine status |
| `GET` | `/api/v1/yard-status` | Today's arrivals, congestion index, and sentiment |
| `GET` | `/api/v1/varieties` | List of 4 varieties with specifications |
| `GET` | `/api/v1/advisory/{code}` | Quantitative advisory with 9-month projection array |
| `POST` | `/api/v1/calculate` | Custom farmer lot calculation (bags, kg, stored date, overrides) |
| `GET` | `/api/v1/trends/{code}` | 90-day daily price historical trend |
| `GET` | `/api/v1/calendar` | 12-month market seasonal dynamics |
| `GET` | `/api/v1/cold-storages` | Directory of cold storage clusters in Guntur |
| `GET` | `/api/v1/signals` | Live market intelligence and export news |
| `GET` | `/api/v1/sources` | Official Govt websites and daily YouTube Guntur Mirchi channels |
| `GET` | `/api/v1/youtube-updates` | Latest daily Guntur Mirchi Yard videos & parsed prices |
| `POST` | `/api/v1/scrape/trigger` | Trigger manual multi-source (Govt + YouTube) ingestion |

---

## 🏛️ Official Government & YouTube Data Sources

1. **Official Indian / AP Government Sources (`scraper.py` & `index.html`)**:
   - **data.gov.in (OGD India REST API):** Resource ID `9ef84268-d588-465a-a308-a864a43d0070` filtered for `Andhra Pradesh` / `Guntur`. Set optional `DATA_GOV_API_KEY` env var (or paste in the UI).
   - **e-NAM (enam.gov.in):** Guntur APMC live trade feed (`enam.gov.in/web/pest_price_view`).
   - **Agmarknet Portal (agmarknet.gov.in):** Ministry of Agriculture daily price & arrival portal.
   - **AP Agricultural Marketing Dept (market.ap.gov.in):** State marketing bulletins.
2. **YouTube Daily Guntur Mirchi Yard Channels**:
   - Tracks daily yard rate videos from **ANAND N VLOGS (`@anandnvlogs`)**, **Guntur Siti News (`@guntursitinews`)**, **BATTULA VLOGS**, **Guntur Mirchi Daily live Updates**, and **NP Updates Telugu**.
   - Parses variety rates (`Teja`, `334`/`Sannam`, `341`/`DD`/`Byadgi`, `Fatki`/`Talu`) from daily video titles/descriptions using YouTube Data API v3 (`YOUTUBE_API_KEY` optional) or zero-key public page parsing.

---

## 📱 Core Application Features

- **Bilingual & Native Telugu:** Toggle easily between `తె + EN` (Bilingual), `తెలుగు` (Telugu Only), and `EN` (English Only).
- **Zero Configuration:** Anyone can simply open `index.html` in any browser on desktop or mobile.
- **Yard Status & Smart Advisory:** Live modal rates, min/max ranges, arrivals, carrying cost breakdown, and 9-month diverging profit/loss chart.
- **My Stock Calculator:** Real-time net realization comparing yard sale today against storage realization.
- **Season Calendar & Market Signals:** Tracks China export procurement (Nov-Jan), domestic restocking (Jul-Sep), and harvest glut (Feb-Apr).
