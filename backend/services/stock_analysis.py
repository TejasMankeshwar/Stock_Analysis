import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta, time
from services.ml_engine import train_and_predict
import time as time_module

# Subset of Nifty 50 for fast MVP response
TICKERS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS", 
    "ICICIBANK.NS", "SBIN.NS", "BHARTIARTL.NS", "ITC.NS", 
    "LT.NS", "BAJFINANCE.NS"
]

# Simple in-memory cache
_DATA_CACHE = {
    "data": None,
    "timestamp": 0
}
CACHE_EXPIRY = 300 # 5 minutes

def get_recommendations(horizon_str: str):
    """
    Returns top 5 stock recommendations based on horizon.
    horizon_str: '1W', '1M', '3M'
    """
    global _DATA_CACHE
    
    # Define mapping to days for prediction and visualization
    horizon_days = {"1W": 7, "1M": 30, "3M": 90}.get(horizon_str, 30)
    results = []
    
    current_time = time_module.time()
    
    # Use cache if valid
    if _DATA_CACHE["data"] is not None and (current_time - _DATA_CACHE["timestamp"]) < CACHE_EXPIRY:
        all_training_data = _DATA_CACHE["data"]
    else:
        # Fetch 2 years of data for all tickers at once for ML training and UI display
        all_training_data = yf.download(TICKERS, period="2y", interval="1d", group_by="ticker", progress=False)
        _DATA_CACHE["data"] = all_training_data
        _DATA_CACHE["timestamp"] = current_time

    for ticker in TICKERS:
        try:
            # Extract ticker-specific data
            ticker_df = all_training_data[ticker].dropna() if len(TICKERS) > 1 else all_training_data.dropna()
            
            if ticker_df.empty:
                continue
                
            # Get real predictions from ML model
            expected_return_pct, confidence_score = train_and_predict(ticker_df, horizon_days)
            
            if expected_return_pct is None:
                continue
                
            closes = ticker_df['Close'].values
            dates = ticker_df.index
            current_price = closes[-1]
            
            # Generate graph data
            graph_data = []
            
            # Add last 30 days of actuals
            for d, px in zip(dates[-30:], closes[-30:]):
                graph_data.append({
                    "date": d.strftime("%Y-%m-%d"),
                    "actual": round(float(px), 2),
                    "predicted": None
                })
                
            # Generate future predictions based on ML model output
            future_dates = [dates[-1] + timedelta(days=i) for i in range(1, horizon_days + 1)]
            
            # Use predicted return for the end point
            # Robust linear path without random noise as per user request
            predicted_end_price = current_price * (1 + expected_return_pct)
            daily_step = (predicted_end_price - current_price) / horizon_days
            
            current_pred = current_price
            for d in future_dates:
                current_pred += daily_step
                graph_data.append({
                    "date": d.strftime("%Y-%m-%d"),
                    "actual": None,
                    "predicted": round(float(current_pred), 2)
                })
                
            # Connect the last actual point to the predicted line for a continuous graph
            graph_data[-horizon_days-1]["predicted"] = round(float(current_price), 2)
            
            # Context-aware reason string
            if expected_return_pct > 0.05:
                reason = "Strong setup with high predicted growth"
            elif expected_return_pct > 0:
                reason = "Steady positive trend confirmed by model"
            else:
                reason = "Wait-and-watch: Minimal predicted move"
                
            if confidence_score > 85:
                reason = f"High confidence build: {reason}"
            elif confidence_score < 70:
                reason = f"Speculative: {reason}"
                
            results.append({
                "ticker": ticker.replace(".NS", ""),
                "currentPrice": round(float(current_price), 2),
                "predictedReturnPct": round(float(expected_return_pct) * 100, 2),
                "confidenceScore": int(confidence_score),
                "reason": reason,
                "graphData": graph_data
            })
            
        except Exception as e:
            print(f"Error processing {ticker}: {e}")
            pass
            
    # Sort by predicted return descending
    results.sort(key=lambda x: x["predictedReturnPct"], reverse=True)
    
    return results[:5]
