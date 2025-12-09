"""
Data fetching module for ERCOT and CAISO market data.
Uses the gridstatus library to pull real ISO data.
"""

import pandas as pd
import gridstatus
from datetime import datetime, timedelta
from typing import Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class MarketDataFetcher:
    """Fetches and processes market data from ERCOT and CAISO."""
    
    def __init__(self):
        self.ercot = gridstatus.Ercot()
        self.caiso = gridstatus.CAISO()
        
    def get_ercot_prices(
        self, 
        start: str, 
        end: str, 
        location: str = "HB_HOUSTON"
    ) -> pd.DataFrame:
        """
        Fetch ERCOT settlement point prices.
        
        Args:
            start: Start date (e.g., "2024-01-01")
            end: End date (e.g., "2024-01-31")
            location: Settlement point (HB_HOUSTON, HB_NORTH, HB_SOUTH, HB_WEST)
        
        Returns:
            DataFrame with timestamp and price columns
        """
        logger.info(f"Fetching ERCOT prices for {location} from {start} to {end}")
        
        try:
            # Get real-time SPP data
            df = self.ercot.get_spp(
                start=start,
                end=end,
                location_type="zone"
            )
            
            # Filter to specific location if provided
            if location and "Location" in df.columns:
                df = df[df["Location"] == location].copy()
            
            # Standardize column names
            df = df.rename(columns={
                "Time": "timestamp",
                "Interval Start": "timestamp",
                "SPP": "price",
                "LMP": "price"
            })
            
            if "timestamp" not in df.columns:
                df["timestamp"] = df.index
                
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df["market"] = "ERCOT"
            df["location"] = location
            
            return df[["timestamp", "price", "market", "location"]].reset_index(drop=True)
            
        except Exception as e:
            logger.error(f"Error fetching ERCOT data: {e}")
            raise
    
    def get_caiso_prices(
        self, 
        start: str, 
        end: str, 
        location: str = "TH_SP15_GEN-APND"
    ) -> pd.DataFrame:
        """
        Fetch CAISO LMP prices.
        
        Args:
            start: Start date
            end: End date  
            location: Pricing node (TH_NP15_GEN-APND, TH_SP15_GEN-APND, TH_ZP26_GEN-APND)
        
        Returns:
            DataFrame with timestamp and price columns
        """
        logger.info(f"Fetching CAISO prices for {location} from {start} to {end}")
        
        try:
            df = self.caiso.get_lmp(
                date=start,
                end=end,
                market="DAY_AHEAD_HOURLY",
                locations=[location]
            )
            
            df = df.rename(columns={
                "Time": "timestamp",
                "Interval Start": "timestamp",
                "LMP": "price"
            })
            
            if "timestamp" not in df.columns:
                df["timestamp"] = df.index
                
            df["timestamp"] = pd.to_datetime(df["timestamp"])
            df["market"] = "CAISO"
            df["location"] = location
            
            return df[["timestamp", "price", "market", "location"]].reset_index(drop=True)
            
        except Exception as e:
            logger.error(f"Error fetching CAISO data: {e}")
            raise
    
    def get_caiso_storage(self, start: str, end: str) -> pd.DataFrame:
        """
        Fetch CAISO battery storage charge/discharge data.
        
        Returns:
            DataFrame with storage output data
        """
        logger.info(f"Fetching CAISO storage data from {start} to {end}")
        
        try:
            df = self.caiso.get_storage(date=start, end=end)
            df["timestamp"] = pd.to_datetime(df["Time"] if "Time" in df.columns else df.index)
            return df
        except Exception as e:
            logger.error(f"Error fetching CAISO storage data: {e}")
            raise
    
    def get_ercot_load(self, start: str, end: str) -> pd.DataFrame:
        """Fetch ERCOT system load data."""
        logger.info(f"Fetching ERCOT load from {start} to {end}")
        
        try:
            df = self.ercot.get_load(start=start, end=end)
            df["timestamp"] = pd.to_datetime(df["Time"] if "Time" in df.columns else df.index)
            return df
        except Exception as e:
            logger.error(f"Error fetching ERCOT load: {e}")
            raise
    
    def get_caiso_load(self, start: str, end: str) -> pd.DataFrame:
        """Fetch CAISO system load data."""
        logger.info(f"Fetching CAISO load from {start} to {end}")
        
        try:
            df = self.caiso.get_load(start=start, end=end)
            df["timestamp"] = pd.to_datetime(df["Time"] if "Time" in df.columns else df.index)
            return df
        except Exception as e:
            logger.error(f"Error fetching CAISO load: {e}")
            raise
            
    def get_caiso_net_load(self, start: str, end: str) -> pd.DataFrame:
        """
        Fetch CAISO net load (demand minus solar/wind) - the 'duck curve' data.
        """
        logger.info(f"Fetching CAISO net load from {start} to {end}")
        
        try:
            df = self.caiso.get_load(start=start, end=end)
            # Net load shows the duck curve pattern
            if "Net Load" in df.columns:
                return df
            return df
        except Exception as e:
            logger.error(f"Error fetching CAISO net load: {e}")
            raise


def generate_sample_data(days: int = 30) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Generate sample data for testing/demo when API is unavailable.
    Creates realistic price patterns based on typical market behavior.
    """
    import numpy as np
    
    np.random.seed(42)
    
    # Generate hourly timestamps
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    timestamps = pd.date_range(start=start_date, end=end_date, freq="H")
    
    # ERCOT: Higher volatility, occasional spikes
    ercot_base = 35 + 15 * np.sin(np.arange(len(timestamps)) * 2 * np.pi / 24)  # Daily pattern
    ercot_noise = np.random.normal(0, 10, len(timestamps))
    ercot_spikes = np.random.choice([0, 50, 100, 200], len(timestamps), p=[0.95, 0.03, 0.015, 0.005])
    ercot_prices = np.maximum(0, ercot_base + ercot_noise + ercot_spikes)
    
    # CAISO: Duck curve pattern - low midday (solar), high evening ramp
    hour_of_day = pd.Series(timestamps).dt.hour
    caiso_duck = np.where(
        (hour_of_day >= 10) & (hour_of_day <= 15),
        20 + np.random.normal(0, 5, len(timestamps)),  # Low midday (solar peak)
        np.where(
            (hour_of_day >= 17) & (hour_of_day <= 21),
            60 + np.random.normal(0, 10, len(timestamps)),  # High evening ramp
            35 + np.random.normal(0, 8, len(timestamps))  # Other hours
        )
    )
    caiso_prices = np.maximum(0, caiso_duck)
    
    ercot_df = pd.DataFrame({
        "timestamp": timestamps,
        "price": ercot_prices,
        "market": "ERCOT",
        "location": "HB_HOUSTON"
    })
    
    caiso_df = pd.DataFrame({
        "timestamp": timestamps,
        "price": caiso_prices,
        "market": "CAISO", 
        "location": "SP15"
    })
    
    return ercot_df, caiso_df


if __name__ == "__main__":
    # Test with sample data
    ercot_df, caiso_df = generate_sample_data(days=7)
    print("ERCOT sample:")
    print(ercot_df.head())
    print(f"\nERCOT price range: ${ercot_df['price'].min():.2f} - ${ercot_df['price'].max():.2f}")
    
    print("\nCAISO sample:")
    print(caiso_df.head())
    print(f"\nCAISO price range: ${caiso_df['price'].min():.2f} - ${caiso_df['price'].max():.2f}")
