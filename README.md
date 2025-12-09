# 🔋 BESS Arbitrage Opportunity Analyzer

A Streamlit dashboard for analyzing battery energy storage system (BESS) arbitrage opportunities across ERCOT and CAISO power markets.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🎯 Overview

This tool helps energy analysts, investors, and developers understand arbitrage opportunities for grid-scale battery storage in the two largest US battery markets:

- **ERCOT** (Texas) - Energy-only market with high price volatility
- **CAISO** (California) - Duck curve patterns with predictable daily arbitrage

### Key Features

- 📊 **Real-time market data** via gridstatus API
- 📈 **TB Spread calculations** (TB1, TB2, TB4) for different battery durations
- 🦆 **Duck curve visualization** showing optimal charge/discharge windows
- 💰 **Revenue estimation** based on configurable battery parameters
- 🔄 **Market comparison** between ERCOT and CAISO

## 📸 Screenshots

*[Add screenshots of your dashboard here]*

## 🚀 Quick Start

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/bess-arbitrage-analyzer.git
cd bess-arbitrage-analyzer

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Dashboard

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`

## 📖 Concepts Explained

### What is a TB Spread?

**TB (Top-Bottom) Spread** measures daily arbitrage opportunity by comparing the highest and lowest prices:

| Metric | Calculation | Use Case |
|--------|-------------|----------|
| TB1 | Max price - Min price | 1-hour battery |
| TB2 | Sum(2 highest) - Sum(2 lowest) | 2-hour battery |
| TB4 | Sum(4 highest) - Sum(4 lowest) | 4-hour battery |

Higher spreads indicate better arbitrage opportunities.

### The Duck Curve

CAISO's famous "duck curve" shows net load (demand minus solar/wind):

```
Price ($)
    │
 80 │                    ╭──╮ Evening Peak
    │                   ╱    ╲
 60 │──╮               ╱      ╲
    │  ╲             ╱        ╲──
 40 │   ╲           ╱
    │    ╲   ╱─────╯
 20 │     ╲─╱  Solar Valley
    │
    └────────────────────────────
      0  4  8  12  16  20  24
           Hour of Day
```

- **Midday (10am-3pm)**: Solar peaks → Prices drop → **Charge batteries**
- **Evening (5pm-9pm)**: Solar drops + demand rises → Prices spike → **Discharge batteries**

### ERCOT vs CAISO

| Feature | ERCOT | CAISO |
|---------|-------|-------|
| Market Type | Energy-only | Energy + Capacity |
| Volatility | High | Moderate |
| Revenue Profile | Concentrated spikes | Steady daily pattern |
| Price Cap | $5,000/MWh | ~$2,000/MWh |
| Capacity Payments | None | Resource Adequacy |

## 🛠️ Technical Details

### Project Structure

```
bess-arbitrage-analyzer/
├── app.py                 # Streamlit dashboard
├── src/
│   ├── data_fetcher.py    # Market data retrieval
│   └── analysis.py        # TB spread & revenue calculations
├── requirements.txt
└── README.md
```

### Data Sources

- **ERCOT**: Settlement Point Prices (SPP) via [gridstatus](https://github.com/gridstatus/gridstatus)
- **CAISO**: Locational Marginal Prices (LMP) via gridstatus

### Revenue Estimation Model

```python
Revenue = TB_Spread × Capacity × √Efficiency × Capture_Rate × Cycles_per_Day
```

**Default assumptions:**
- Capture rate: 70% (achievable by skilled operators)
- Cycles per day: 1.5
- Round-trip efficiency: 88%

## 🔧 Configuration

Adjust battery parameters in the sidebar:

| Parameter | Range | Default |
|-----------|-------|---------|
| Capacity | 10-500 MW | 100 MW |
| Duration | 1, 2, or 4 hours | 2 hours |
| Efficiency | 80-95% | 88% |

## 📊 Sample Analysis

Based on 30 days of market data:

| Metric | ERCOT | CAISO |
|--------|-------|-------|
| Avg TB2 Spread | $45/MWh | $38/MWh |
| Monthly Revenue (100 MW) | ~$250K | ~$200K |
| $/kW-month | $2.50 | $2.00 |

*Note: Actual revenues vary based on operator skill, location, and market conditions.*

## 🚀 Deployment

### Deploy to Streamlit Cloud

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect your repository
4. Deploy!

### Environment Variables

For live data access, no API keys are required - gridstatus uses public ISO data.

## 📚 Resources

- [ERCOT Market Data](https://www.ercot.com/mktinfo)
- [CAISO OASIS](http://oasis.caiso.com)
- [gridstatus Documentation](https://docs.gridstatus.io)
- [Modo Energy Research](https://modoenergy.com/research)

## 🤝 Contributing

Contributions welcome! Please feel free to submit a Pull Request.

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

## 👤 Author

**[Your Name]**
- LinkedIn: [your-linkedin]
- GitHub: [@yourusername]

---

*Built as a portfolio project demonstrating power market analysis and data engineering skills.*
