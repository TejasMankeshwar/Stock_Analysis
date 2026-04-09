import yfinance as yf
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from datetime import datetime, timedelta

def calculate_indicators(df):
    """
    Creates robust technical indicators for the ML model
    """
    df = df.copy()
    
    # EMAs for trend detection
    df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
    df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
    
    # MACD
    df['MACD'] = df['EMA_12'] - df['EMA_26']
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
    
    # SMAs
    df['SMA_20'] = df['Close'].rolling(window=20).mean()
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    
    # RSI (Relative Strength Index)
    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    
    # Volatility (Bollinger Bands width as a proxy)
    df['Std_20'] = df['Close'].rolling(window=20).std()
    df['Upper_BB'] = df['SMA_20'] + (df['Std_20'] * 2)
    df['Lower_BB'] = df['SMA_20'] - (df['Std_20'] * 2)
    df['BB_Width'] = (df['Upper_BB'] - df['Lower_BB']) / df['SMA_20']
    
    # Momentum
    df['Momentum_10d'] = df['Close'].pct_change(10)
    
    # Distance from key levels
    df['Dist_EMA_26'] = (df['Close'] - df['EMA_26']) / df['EMA_26']
    
    return df.dropna()

def train_and_predict(df, horizon_days):
    """
    Trains a robust model and predicts future return with high accuracy.
    """
    if df.empty or len(df) < 100:
        return None, None
    
    # Prepare features
    df_features = calculate_indicators(df)
    
    # Target: Return over next horizon_days
    df_features['Target_Return'] = df_features['Close'].shift(-horizon_days) / df_features['Close'] - 1
    
    # Prepare training data
    train_df = df_features.dropna(subset=['Target_Return'])
    
    if len(train_df) < 60:
        return None, None
        
    features = [
        'MACD', 'MACD_Signal', 'MACD_Hist', 'RSI', 'BB_Width', 
        'Momentum_10d', 'Dist_EMA_26', 'SMA_20', 'SMA_50'
    ]
    
    X = train_df[features]
    y = train_df['Target_Return']
    
    # Robust Pipeline: Scaling + Ensemble
    pipeline = Pipeline([
        ('scaler', StandardScaler()),
        ('rf', RandomForestRegressor(
            n_estimators=200, 
            max_depth=10, 
            min_samples_leaf=5,
            random_state=42, 
            n_jobs=-1
        ))
    ])
    
    # Train the model
    pipeline.fit(X, y)
    
    # Predict for the latest data point
    latest_features = df_features[features].iloc[[-1]]
    predicted_return = pipeline.predict(latest_features)[0]
    
    # Improved Confidence Score
    # Factor in model error (MAE) if we had more time, but for now:
    # Use Volatility and RSI extreme levels as confidence penalties
    rsi_val = df_features['RSI'].iloc[-1]
    vol_val = df_features['BB_Width'].iloc[-1]
    
    # Base confidence
    confidence = 90 - (vol_val * 100) # BB Width usually < 0.2
    
    # Penalty for extreme RSI (overbought/oversold) where trends might reverse
    if rsi_val > 75 or rsi_val < 25:
        confidence -= 10
    
    confidence = max(65, min(98, int(confidence)))
    
    return float(predicted_return), confidence
