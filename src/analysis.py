"""
Analysis module for BESS arbitrage calculations.
Calculates TB spreads, estimated revenues, and other key metrics.
"""

import pandas as pd
import numpy as np
from typing import Optional, Tuple
from dataclasses import dataclass


@dataclass
class BatteryConfig:
    """Configuration for a battery energy storage system."""
    capacity_mw: float = 100  # Rated power in MW
    duration_hours: float = 2  # Duration (MWh/MW)
    efficiency: float = 0.88  # Round-trip efficiency
    cycles_per_day: float = 1.5  # Average cycles per day
    
    @property
    def energy_capacity_mwh(self) -> float:
        return self.capacity_mw * self.duration_hours


class ArbitrageAnalyzer:
    """Analyzes arbitrage opportunities for battery storage."""
    
    def __init__(self, battery_config: Optional[BatteryConfig] = None):
        self.battery = battery_config or BatteryConfig()
    
    def calculate_daily_tb_spreads(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate TB (Top-Bottom) spreads for each day.
        
        TB1: Highest price - Lowest price (1-hour battery opportunity)
        TB2: Sum of 2 highest - Sum of 2 lowest (2-hour battery)
        TB4: Sum of 4 highest - Sum of 4 lowest (4-hour battery)
        
        Args:
            df: DataFrame with 'timestamp' and 'price' columns
        
        Returns:
            DataFrame with daily TB spreads
        """
        df = df.copy()
        df["date"] = pd.to_datetime(df["timestamp"]).dt.date
        
        results = []
        for date, group in df.groupby("date"):
            prices = group["price"].values
            sorted_prices = np.sort(prices)
            
            # TB1: Best single hour spread
            tb1 = sorted_prices[-1] - sorted_prices[0] if len(sorted_prices) >= 1 else 0
            
            # TB2: Best 2-hour spread
            if len(sorted_prices) >= 4:
                tb2 = (sorted_prices[-1] + sorted_prices[-2]) - (sorted_prices[0] + sorted_prices[1])
            else:
                tb2 = tb1
            
            # TB4: Best 4-hour spread  
            if len(sorted_prices) >= 8:
                tb4 = sum(sorted_prices[-4:]) - sum(sorted_prices[:4])
            else:
                tb4 = tb2
            
            # Additional metrics
            avg_price = group["price"].mean()
            max_price = group["price"].max()
            min_price = group["price"].min()
            price_std = group["price"].std()
            
            # Count of hours with negative prices (charging opportunity)
            negative_hours = (group["price"] < 0).sum()
            
            # Count of hours above $100 (discharge opportunity)
            high_price_hours = (group["price"] > 100).sum()
            
            results.append({
                "date": date,
                "tb1_spread": tb1,
                "tb2_spread": tb2,
                "tb4_spread": tb4,
                "avg_price": avg_price,
                "max_price": max_price,
                "min_price": min_price,
                "volatility": price_std,
                "negative_hours": negative_hours,
                "high_price_hours": high_price_hours,
                "market": group["market"].iloc[0] if "market" in group.columns else "Unknown"
            })
        
        return pd.DataFrame(results)
    
    def calculate_hourly_profile(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate average price by hour of day to show daily patterns.
        Useful for visualizing the 'duck curve' in CAISO.
        """
        df = df.copy()
        df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour
        
        hourly_stats = df.groupby("hour").agg({
            "price": ["mean", "std", "min", "max", "median"]
        }).reset_index()
        
        hourly_stats.columns = ["hour", "avg_price", "std_price", "min_price", "max_price", "median_price"]
        
        return hourly_stats
    
    def estimate_daily_revenue(
        self, 
        tb_spreads: pd.DataFrame,
        battery: Optional[BatteryConfig] = None
    ) -> pd.DataFrame:
        """
        Estimate daily arbitrage revenue based on TB spreads.
        
        Uses a simplified model:
        Revenue = TB_spread * capacity * efficiency * cycles
        
        Args:
            tb_spreads: DataFrame from calculate_daily_tb_spreads
            battery: Battery configuration (uses default if None)
        
        Returns:
            DataFrame with estimated revenues
        """
        battery = battery or self.battery
        
        df = tb_spreads.copy()
        
        # Select appropriate TB spread based on battery duration
        if battery.duration_hours <= 1:
            spread_col = "tb1_spread"
        elif battery.duration_hours <= 2:
            spread_col = "tb2_spread"
        else:
            spread_col = "tb4_spread"
        
        # Simple revenue estimation
        # Revenue = Spread * Capacity * Efficiency * portion of spread captured
        capture_rate = 0.7  # Assume 70% capture rate (realistic for good operator)
        
        df["estimated_revenue"] = (
            df[spread_col] * 
            battery.capacity_mw * 
            np.sqrt(battery.efficiency) *  # Apply efficiency to spread
            capture_rate *
            battery.cycles_per_day
        )
        
        # Annualize
        df["revenue_per_kw"] = df["estimated_revenue"] / battery.capacity_mw / 1000
        
        return df
    
    def calculate_monthly_summary(self, daily_revenues: pd.DataFrame) -> pd.DataFrame:
        """Aggregate daily revenues to monthly summary."""
        df = daily_revenues.copy()
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M")
        
        monthly = df.groupby(["month", "market"]).agg({
            "estimated_revenue": "sum",
            "tb2_spread": "mean",
            "volatility": "mean",
            "negative_hours": "sum",
            "high_price_hours": "sum"
        }).reset_index()
        
        monthly["month"] = monthly["month"].astype(str)
        
        return monthly
    
    def compare_markets(
        self, 
        ercot_df: pd.DataFrame, 
        caiso_df: pd.DataFrame
    ) -> pd.DataFrame:
        """
        Compare arbitrage opportunities between ERCOT and CAISO.
        """
        ercot_spreads = self.calculate_daily_tb_spreads(ercot_df)
        caiso_spreads = self.calculate_daily_tb_spreads(caiso_df)
        
        ercot_rev = self.estimate_daily_revenue(ercot_spreads)
        caiso_rev = self.estimate_daily_revenue(caiso_spreads)
        
        # Merge on date for comparison
        comparison = pd.merge(
            ercot_rev[["date", "tb2_spread", "estimated_revenue", "volatility"]],
            caiso_rev[["date", "tb2_spread", "estimated_revenue", "volatility"]],
            on="date",
            suffixes=("_ercot", "_caiso")
        )
        
        comparison["spread_advantage"] = comparison["tb2_spread_ercot"] - comparison["tb2_spread_caiso"]
        comparison["revenue_advantage"] = comparison["estimated_revenue_ercot"] - comparison["estimated_revenue_caiso"]
        
        return comparison


def calculate_capture_rate(
    actual_revenue: float,
    tb_spread: float,
    capacity_mw: float,
    efficiency: float = 0.88
) -> float:
    """
    Calculate how well a battery captured available arbitrage.
    
    Capture Rate = Actual Revenue / Theoretical Maximum
    
    Good operators achieve 60-80% capture rates.
    """
    theoretical_max = tb_spread * capacity_mw * np.sqrt(efficiency)
    if theoretical_max == 0:
        return 0
    return actual_revenue / theoretical_max


def calculate_equivalent_full_cycles(
    energy_throughput_mwh: float,
    energy_capacity_mwh: float
) -> float:
    """
    Calculate equivalent full cycles from energy throughput.
    
    Useful for understanding battery utilization and degradation.
    """
    if energy_capacity_mwh == 0:
        return 0
    return energy_throughput_mwh / (2 * energy_capacity_mwh)  # Divide by 2 for charge+discharge


if __name__ == "__main__":
    # Test with sample data
    from data_fetcher import generate_sample_data
    
    ercot_df, caiso_df = generate_sample_data(days=30)
    
    analyzer = ArbitrageAnalyzer()
    
    # Calculate TB spreads
    ercot_spreads = analyzer.calculate_daily_tb_spreads(ercot_df)
    print("ERCOT Daily TB Spreads (first 5 days):")
    print(ercot_spreads.head())
    
    # Calculate hourly profile (duck curve)
    caiso_hourly = analyzer.calculate_hourly_profile(caiso_df)
    print("\nCAISO Hourly Profile (duck curve pattern):")
    print(caiso_hourly)
    
    # Estimate revenues
    ercot_rev = analyzer.estimate_daily_revenue(ercot_spreads)
    print(f"\nERCOT estimated monthly revenue (100 MW, 2hr):")
    print(f"  Total: ${ercot_rev['estimated_revenue'].sum():,.0f}")
    print(f"  Avg daily: ${ercot_rev['estimated_revenue'].mean():,.0f}")
    
    # Compare markets
    comparison = analyzer.compare_markets(ercot_df, caiso_df)
    print("\nMarket Comparison:")
    print(f"  ERCOT avg spread advantage: ${comparison['spread_advantage'].mean():.2f}/MWh")
    print(f"  Days ERCOT better: {(comparison['spread_advantage'] > 0).sum()}/{len(comparison)}")
