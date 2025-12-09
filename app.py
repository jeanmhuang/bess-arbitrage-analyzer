"""
BESS Arbitrage Opportunity Analyzer
A Streamlit dashboard for analyzing battery storage arbitrage across US power markets.

Author: [Your Name]
Created for: Modo Energy Market Analyst Interview
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import sys
sys.path.append("src")

from data_fetcher import MarketDataFetcher, generate_sample_data
from analysis import ArbitrageAnalyzer, BatteryConfig

# Page configuration
st.set_page_config(
    page_title="BESS Arbitrage Analyzer",
    page_icon="🔋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1B4F72;
        margin-bottom: 0;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        margin-top: 0;
    }
    .metric-card {
        background-color: #f0f2f6;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
    }
    .stMetric {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 8px;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(ttl=3600)
def load_data(days: int, use_live_data: bool = False) -> tuple:
    """Load market data with caching."""
    if use_live_data:
        try:
            fetcher = MarketDataFetcher()
            end_date = datetime.now().strftime("%Y-%m-%d")
            start_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            
            ercot_df = fetcher.get_ercot_prices(start_date, end_date)
            caiso_df = fetcher.get_caiso_prices(start_date, end_date)
            return ercot_df, caiso_df, True
        except Exception as e:
            st.warning(f"Could not fetch live data: {e}. Using sample data.")
            return (*generate_sample_data(days=days), False)
    else:
        return (*generate_sample_data(days=days), False)


def create_price_chart(ercot_df: pd.DataFrame, caiso_df: pd.DataFrame) -> go.Figure:
    """Create price comparison chart."""
    fig = make_subplots(
        rows=2, cols=1,
        subplot_titles=("ERCOT Prices", "CAISO Prices"),
        vertical_spacing=0.12
    )
    
    # ERCOT
    fig.add_trace(
        go.Scatter(
            x=ercot_df["timestamp"],
            y=ercot_df["price"],
            mode="lines",
            name="ERCOT",
            line=dict(color="#E74C3C", width=1),
            fill="tozeroy",
            fillcolor="rgba(231, 76, 60, 0.1)"
        ),
        row=1, col=1
    )
    
    # CAISO
    fig.add_trace(
        go.Scatter(
            x=caiso_df["timestamp"],
            y=caiso_df["price"],
            mode="lines", 
            name="CAISO",
            line=dict(color="#3498DB", width=1),
            fill="tozeroy",
            fillcolor="rgba(52, 152, 219, 0.1)"
        ),
        row=2, col=1
    )
    
    fig.update_layout(
        height=500,
        showlegend=True,
        title_text="Real-Time Market Prices ($/MWh)",
        title_x=0.5
    )
    fig.update_yaxes(title_text="$/MWh", row=1, col=1)
    fig.update_yaxes(title_text="$/MWh", row=2, col=1)
    
    return fig


def create_duck_curve_chart(caiso_df: pd.DataFrame) -> go.Figure:
    """Create the famous CAISO duck curve visualization."""
    analyzer = ArbitrageAnalyzer()
    hourly = analyzer.calculate_hourly_profile(caiso_df)
    
    fig = go.Figure()
    
    # Add range band
    fig.add_trace(go.Scatter(
        x=list(hourly["hour"]) + list(hourly["hour"][::-1]),
        y=list(hourly["max_price"]) + list(hourly["min_price"][::-1]),
        fill="toself",
        fillcolor="rgba(52, 152, 219, 0.2)",
        line=dict(color="rgba(255,255,255,0)"),
        name="Price Range",
        showlegend=True
    ))
    
    # Add median line
    fig.add_trace(go.Scatter(
        x=hourly["hour"],
        y=hourly["median_price"],
        mode="lines+markers",
        name="Median Price",
        line=dict(color="#3498DB", width=3),
        marker=dict(size=8)
    ))
    
    # Add annotations for key periods
    fig.add_annotation(
        x=12, y=hourly[hourly["hour"]==12]["median_price"].values[0],
        text="Solar Peak<br>(Charge)",
        showarrow=True,
        arrowhead=2,
        ax=0, ay=-40,
        font=dict(color="#27AE60")
    )
    
    fig.add_annotation(
        x=19, y=hourly[hourly["hour"]==19]["median_price"].values[0],
        text="Evening Ramp<br>(Discharge)",
        showarrow=True,
        arrowhead=2,
        ax=0, ay=-40,
        font=dict(color="#E74C3C")
    )
    
    fig.update_layout(
        title="CAISO Duck Curve - Hourly Price Pattern",
        title_x=0.5,
        xaxis_title="Hour of Day",
        yaxis_title="Price ($/MWh)",
        height=400,
        xaxis=dict(tickmode="linear", tick0=0, dtick=2)
    )
    
    return fig


def create_tb_spread_chart(ercot_spreads: pd.DataFrame, caiso_spreads: pd.DataFrame) -> go.Figure:
    """Create TB spread comparison chart."""
    fig = go.Figure()
    
    # ERCOT TB2 spreads
    fig.add_trace(go.Bar(
        x=ercot_spreads["date"],
        y=ercot_spreads["tb2_spread"],
        name="ERCOT TB2",
        marker_color="#E74C3C",
        opacity=0.7
    ))
    
    # CAISO TB2 spreads
    fig.add_trace(go.Bar(
        x=caiso_spreads["date"],
        y=caiso_spreads["tb2_spread"],
        name="CAISO TB2",
        marker_color="#3498DB",
        opacity=0.7
    ))
    
    fig.update_layout(
        title="Daily TB2 Spreads (2-Hour Battery Opportunity)",
        title_x=0.5,
        xaxis_title="Date",
        yaxis_title="TB2 Spread ($/MWh)",
        barmode="group",
        height=400
    )
    
    return fig


def create_revenue_comparison(comparison: pd.DataFrame) -> go.Figure:
    """Create market revenue comparison chart."""
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=("Daily Estimated Revenue", "Cumulative Revenue"),
        horizontal_spacing=0.1
    )
    
    # Daily revenue
    fig.add_trace(
        go.Scatter(
            x=comparison["date"],
            y=comparison["estimated_revenue_ercot"],
            mode="lines",
            name="ERCOT",
            line=dict(color="#E74C3C", width=2)
        ),
        row=1, col=1
    )
    fig.add_trace(
        go.Scatter(
            x=comparison["date"],
            y=comparison["estimated_revenue_caiso"],
            mode="lines",
            name="CAISO",
            line=dict(color="#3498DB", width=2)
        ),
        row=1, col=1
    )
    
    # Cumulative revenue
    ercot_cumsum = comparison["estimated_revenue_ercot"].cumsum()
    caiso_cumsum = comparison["estimated_revenue_caiso"].cumsum()
    
    fig.add_trace(
        go.Scatter(
            x=comparison["date"],
            y=ercot_cumsum,
            mode="lines",
            name="ERCOT (Cum)",
            line=dict(color="#E74C3C", width=2, dash="dot"),
            showlegend=False
        ),
        row=1, col=2
    )
    fig.add_trace(
        go.Scatter(
            x=comparison["date"],
            y=caiso_cumsum,
            mode="lines",
            name="CAISO (Cum)",
            line=dict(color="#3498DB", width=2, dash="dot"),
            showlegend=False
        ),
        row=1, col=2
    )
    
    fig.update_layout(
        height=400,
        title_text="Estimated Arbitrage Revenue (100 MW, 2-hr Battery)",
        title_x=0.5
    )
    fig.update_yaxes(title_text="Daily Revenue ($)", row=1, col=1)
    fig.update_yaxes(title_text="Cumulative Revenue ($)", row=1, col=2)
    
    return fig


def main():
    # Header
    st.markdown('<p class="main-header">🔋 BESS Arbitrage Opportunity Analyzer</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Analyzing battery storage arbitrage opportunities across ERCOT and CAISO</p>', unsafe_allow_html=True)
    st.markdown("---")
    
    # Sidebar configuration
    st.sidebar.header("⚙️ Configuration")
    
    days = st.sidebar.slider("Analysis Period (Days)", 7, 90, 30)
    
    use_live_data = st.sidebar.checkbox(
        "Use Live API Data",
        value=False,
        help="Fetch real-time data from ERCOT and CAISO APIs (requires internet)"
    )
    
    st.sidebar.markdown("---")
    st.sidebar.header("🔋 Battery Configuration")
    
    capacity = st.sidebar.number_input("Capacity (MW)", 10, 500, 100, step=10)
    duration = st.sidebar.selectbox("Duration (hours)", [1, 2, 4], index=1)
    efficiency = st.sidebar.slider("Round-trip Efficiency", 0.80, 0.95, 0.88, 0.01)
    
    battery_config = BatteryConfig(
        capacity_mw=capacity,
        duration_hours=duration,
        efficiency=efficiency
    )
    
    # Load data
    with st.spinner("Loading market data..."):
        ercot_df, caiso_df, is_live = load_data(days, use_live_data)
    
    if is_live:
        st.success("✅ Using live API data")
    else:
        st.info("📊 Using simulated data (demonstrates realistic market patterns)")
    
    # Initialize analyzer
    analyzer = ArbitrageAnalyzer(battery_config)
    
    # Calculate metrics
    ercot_spreads = analyzer.calculate_daily_tb_spreads(ercot_df)
    caiso_spreads = analyzer.calculate_daily_tb_spreads(caiso_df)
    
    ercot_rev = analyzer.estimate_daily_revenue(ercot_spreads, battery_config)
    caiso_rev = analyzer.estimate_daily_revenue(caiso_spreads, battery_config)
    
    comparison = analyzer.compare_markets(ercot_df, caiso_df)
    
    # Key Metrics Row
    st.header("📈 Key Metrics")
    
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        ercot_monthly = ercot_rev["estimated_revenue"].sum() / (days / 30)
        st.metric(
            "ERCOT Monthly Revenue",
            f"${ercot_monthly:,.0f}",
            f"${ercot_monthly/capacity:.2f}/kW-mo"
        )
    
    with col2:
        caiso_monthly = caiso_rev["estimated_revenue"].sum() / (days / 30)
        st.metric(
            "CAISO Monthly Revenue",
            f"${caiso_monthly:,.0f}",
            f"${caiso_monthly/capacity:.2f}/kW-mo"
        )
    
    with col3:
        avg_spread_ercot = ercot_spreads["tb2_spread"].mean()
        st.metric(
            "ERCOT Avg TB2 Spread",
            f"${avg_spread_ercot:.2f}/MWh",
            f"Max: ${ercot_spreads['tb2_spread'].max():.2f}"
        )
    
    with col4:
        avg_spread_caiso = caiso_spreads["tb2_spread"].mean()
        st.metric(
            "CAISO Avg TB2 Spread",
            f"${avg_spread_caiso:.2f}/MWh",
            f"Max: ${caiso_spreads['tb2_spread'].max():.2f}"
        )
    
    st.markdown("---")
    
    # Price Charts
    st.header("💰 Market Prices")
    st.plotly_chart(create_price_chart(ercot_df, caiso_df), use_container_width=True)
    
    # Duck Curve
    st.header("🦆 CAISO Duck Curve")
    col1, col2 = st.columns([2, 1])
    with col1:
        st.plotly_chart(create_duck_curve_chart(caiso_df), use_container_width=True)
    with col2:
        st.markdown("""
        ### Understanding the Duck Curve
        
        The **duck curve** shows net load throughout the day:
        
        - **Midday dip** (10am-3pm): Solar generation peaks, prices drop → **Optimal charging window**
        
        - **Evening ramp** (5pm-9pm): Solar drops as demand rises, prices spike → **Optimal discharge window**
        
        - **Arbitrage opportunity**: Buy cheap midday power, sell during evening peak
        
        This pattern creates ideal conditions for 2-4 hour batteries.
        """)
    
    # TB Spreads
    st.header("📊 TB Spread Analysis")
    st.plotly_chart(create_tb_spread_chart(ercot_spreads, caiso_spreads), use_container_width=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("""
        ### What is a TB Spread?
        
        **TB (Top-Bottom) Spread** measures the daily arbitrage opportunity:
        
        - **TB1**: Highest - Lowest hourly price
        - **TB2**: Sum of 2 highest - Sum of 2 lowest (for 2-hr batteries)
        - **TB4**: Sum of 4 highest - Sum of 4 lowest (for 4-hr batteries)
        
        Higher spreads = More arbitrage opportunity
        """)
    
    with col2:
        # Spread comparison stats
        st.markdown("### Spread Statistics")
        spread_stats = pd.DataFrame({
            "Metric": ["Mean TB2", "Max TB2", "Std Dev", "Days > $50"],
            "ERCOT": [
                f"${ercot_spreads['tb2_spread'].mean():.2f}",
                f"${ercot_spreads['tb2_spread'].max():.2f}",
                f"${ercot_spreads['tb2_spread'].std():.2f}",
                f"{(ercot_spreads['tb2_spread'] > 50).sum()}"
            ],
            "CAISO": [
                f"${caiso_spreads['tb2_spread'].mean():.2f}",
                f"${caiso_spreads['tb2_spread'].max():.2f}",
                f"${caiso_spreads['tb2_spread'].std():.2f}",
                f"{(caiso_spreads['tb2_spread'] > 50).sum()}"
            ]
        })
        st.dataframe(spread_stats, hide_index=True, use_container_width=True)
    
    # Revenue Comparison
    st.header("💵 Revenue Comparison")
    st.plotly_chart(create_revenue_comparison(comparison), use_container_width=True)
    
    # Market insights
    st.header("🔍 Market Insights")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### ERCOT Characteristics")
        st.markdown(f"""
        - **Energy-only market** (no capacity payments)
        - **Higher volatility**: Std dev ${ercot_spreads['volatility'].mean():.2f}/MWh
        - **Price spikes**: {ercot_spreads['high_price_hours'].sum()} hours > $100/MWh
        - **Negative prices**: {ercot_spreads['negative_hours'].sum()} hours
        - Revenue concentrated in fewer high-value days
        """)
    
    with col2:
        st.markdown("### CAISO Characteristics")
        st.markdown(f"""
        - **Resource Adequacy** capacity contracts available
        - **More stable**: Std dev ${caiso_spreads['volatility'].mean():.2f}/MWh
        - **Duck curve**: Predictable daily pattern
        - **Negative prices**: {caiso_spreads['negative_hours'].sum()} hours (midday solar)
        - More consistent daily revenue profile
        """)
    
    # Methodology
    with st.expander("📚 Methodology & Assumptions"):
        st.markdown(f"""
        ### Revenue Estimation Methodology
        
        **Formula**: `Revenue = TB_Spread × Capacity × √Efficiency × Capture_Rate × Cycles`
        
        **Assumptions**:
        - Capture rate: 70% (good operator benchmark)
        - Cycles per day: 1.5
        - Round-trip efficiency: {efficiency*100:.0f}%
        
        **TB Spread Selection**:
        - 1-hour battery → TB1
        - 2-hour battery → TB2
        - 4-hour battery → TB4
        
        **Data Sources**:
        - ERCOT: Settlement Point Prices (SPP)
        - CAISO: Locational Marginal Prices (LMP)
        
        **Limitations**:
        - Does not include ancillary service revenues
        - Simplified dispatch optimization
        - Does not account for degradation costs
        - Real revenues depend on operator skill
        
        ---
        
        *This tool is for educational/analytical purposes. Actual battery revenues 
        depend on many factors including operator skill, grid location, and market conditions.*
        """)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666; font-size: 0.9rem;'>
        Built with Streamlit • Data from ERCOT & CAISO • 
        <a href="https://github.com/yourusername/bess-arbitrage-analyzer">GitHub</a>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
