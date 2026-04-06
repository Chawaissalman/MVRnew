# MVR Heat Pump Calculator

A Streamlit web app for calculating and comparing Mechanical Vapour Recompression (MVR) heat pump configurations.

## Features

- **3 configurations**: MVR with direct Vapor, Flash drum, or Heat Recovery exchanger
- **Step-by-step wizard** with clickable navigation — jump to any step from results
- **Quick & Detailed modes** — fixed defaults or full parameter control
- **Results include**:
  - Key performance indicators (COP, power, heat output, mass flow)
  - Feasibility chart (SE operating envelope)
  - T-S diagram with compression path and attemporation
  - Energy balance waterfall
  - Parametric sweep table
- **Scenario manager** — name, save, compare multiple cases side-by-side

---

## Project structure

```
mvr-calculator/
├── app.py                  ← main Streamlit application
├── mvr_functions.py        ← thermodynamic calculation functions
├── mvr.png                 ← process diagram: MVR with Flash
├── mvr-vap.png             ← process diagram: MVR with Vapor
├── mvr-kb.png              ← process diagram: MVR with Heat Recovery
├── requirements.txt        ← Python dependencies
├── .streamlit/
│   └── config.toml         ← Streamlit theme & server config
└── README.md
```

---

## Deploy to Streamlit Community Cloud (free)

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit — MVR calculator"
   git remote add origin https://github.com/YOUR_USERNAME/mvr-calculator.git
   git push -u origin main
   ```

2. **Deploy**
   - Go to [share.streamlit.io](https://share.streamlit.io)
   - Sign in with GitHub
   - Click **New app**
   - Select your repo, branch `main`, main file `app.py`
   - Click **Deploy** — live in ~2 minutes

3. **Your app URL** will be:
   `https://YOUR_USERNAME-mvr-calculator-app-XXXXXX.streamlit.app`

---

## Run locally

```bash
# 1. Clone or download the repo
git clone https://github.com/YOUR_USERNAME/mvr-calculator.git
cd mvr-calculator

# 2. Create a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run
streamlit run app.py
```

App opens at `http://localhost:8501`

---

## Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| streamlit | ≥1.44 | Web UI framework |
| CoolProp | 6.6.0 | Thermodynamic property calculations |
| numpy | ≥1.26 | Numerical arrays |
| matplotlib | ≥3.8 | Charts and diagrams |
| pandas | ≥2.0 | Sweep result tables |

> **Note**: CoolProp is pinned to `6.6.0` because it has pre-built wheels for all platforms.
> Version 7.x works locally but may fail to build on Streamlit Cloud.

---

## Thermodynamic model notes

- All water/steam properties via **CoolProp** (IAPWS-IF97)
- MVR compression modelled as polytropic with isentropic efficiency correction
- Attemporation (desuperheating) applied between stages when outlet exceeds target superheat
- COP calculated as useful heat output divided by shaft power input
- Flash drum: adiabatic flash at specified pressure
- Heat exchanger: pinch-point approach, cold side raised to saturated vapour
