import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts';
import { TrendingUp, TrendingDown, Activity, Zap, Shield, AlertTriangle } from 'lucide-react';
import './App.css';

const API_URL = 'http://localhost:8000/api/recommendations';

function App() {
  const [horizon, setHorizon] = useState('1M');
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [selectedStock, setSelectedStock] = useState(null);
  const [error, setError] = useState(null);
  const [syncedAt, setSyncedAt] = useState(null);

  const fetchRecommendations = async (selectedHorizon) => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_URL}?horizon=${selectedHorizon}`);
      const data = await response.json();
      setRecommendations(data.recommendations || []);
      setSyncedAt(data.syncedAt);
      if (data.recommendations && data.recommendations.length > 0) {
        setSelectedStock(data.recommendations[0]);
      } else {
        setSelectedStock(null);
      }
    } catch (err) {
      console.error("Error fetching data:", err);
      setError("Failed to fetch data from the AI engine.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecommendations(horizon);
  }, [horizon]);

  const handleHorizonChange = (newHorizon) => {
    setHorizon(newHorizon);
  };

  return (
    <div className="app-container">
      <header className="header">
        <div className="title-section">
          <h1 className="text-gradient">Antigravity Trading Intel</h1>
          <p>AI-Powered Nifty 50 Short-Term Projections</p>
          {syncedAt && (
            <div className="sync-status">
              <Activity size={14} color="var(--accent-green)" />
              <span>Last analyzed: {syncedAt}</span>
              <button className="refresh-btn" onClick={() => fetchRecommendations(horizon)} disabled={loading}>
                <Zap size={12} /> Refresh
              </button>
            </div>
          )}
        </div>

        <div className="horizon-filter glass-panel">
          {['1W', '1M', '3M'].map((period) => (
            <button
              key={period}
              className={`filter-btn ${horizon === period ? 'active' : ''}`}
              onClick={() => handleHorizonChange(period)}
            >
              Next {period}
            </button>
          ))}
        </div>
      </header>

      {loading ? (
        <div className="loading-state glass-panel">
          <div className="spinner"></div>
          <p>Training AI Models on Historical Data...</p>
        </div>
      ) : error ? (
        <div className="loading-state glass-panel">
          <AlertTriangle color="var(--accent-red)" size={48} />
          <p>{error}</p>
          <button className="filter-btn active" onClick={() => fetchRecommendations(horizon)}>Retry</button>
        </div>
      ) : (
        <div className="content-grid">
          {/* Top 5 Stocks List */}
          <div className="stocks-list">
            {recommendations.map((stock, index) => {
              const isPositive = stock.predictedReturnPct >= 0;
              const isSelected = selectedStock?.ticker === stock.ticker;

              return (
                <div
                  key={stock.ticker}
                  className={`glass-panel stock-card ${isSelected ? 'selected' : ''}`}
                  onClick={() => setSelectedStock(stock)}
                >
                  <div className="card-header">
                    <div className="ticker">
                      <span style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>#{index + 1}</span>
                      {stock.ticker}
                    </div>
                    <div className="price">₹{stock.currentPrice.toLocaleString()}</div>
                  </div>

                  <div className="card-metrics">
                    <div className="metric">
                      <span className="metric-label">Predicted Return</span>
                      <span className={`metric-value ${isPositive ? 'positive' : 'negative'}`}>
                        {isPositive ? '+' : ''}{stock.predictedReturnPct.toFixed(2)}%
                      </span>
                    </div>
                    <div className="metric">
                      <span className="metric-label">AI Confidence</span>
                      <span className="metric-value" style={{ color: 'var(--accent-purple)' }}>
                        {stock.confidenceScore}%
                      </span>
                    </div>
                  </div>

                  <div className="reason-tag">
                    <Zap size={14} color="var(--accent-purple)" />
                    {stock.reason}
                  </div>
                </div>
              );
            })}
          </div>

          {/* Detailed Forecast Graph */}
          <div className="detailed-view glass-panel">
            {selectedStock ? (
              <>
                <div className="detailed-header">
                  <h2>{selectedStock.ticker} <span style={{ color: 'var(--text-secondary)', fontSize: '1.2rem', fontWeight: 'normal' }}>₹{selectedStock.currentPrice.toLocaleString()}</span></h2>
                  <div className={`prediction-badge ${selectedStock.predictedReturnPct >= 0 ? 'positive' : 'negative'}`}>
                    {selectedStock.predictedReturnPct >= 0 ? <TrendingUp size={20} /> : <TrendingDown size={20} />}
                    Expected {horizon} return: {selectedStock.predictedReturnPct >= 0 ? '+' : ''}{selectedStock.predictedReturnPct.toFixed(2)}%
                  </div>
                </div>

                <div className="chart-container">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={selectedStock.graphData}
                      margin={{ top: 20, right: 30, left: 20, bottom: 20 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="var(--border-color)" vertical={false} />
                      <XAxis 
                        dataKey="date" 
                        stroke="var(--text-secondary)" 
                        tickFormatter={(val) => val.substring(5)} 
                        minTickGap={20}
                      />
                      <YAxis 
                        domain={['auto', 'auto']} 
                        stroke="var(--text-secondary)" 
                        tickFormatter={(val) => `₹${val}`}
                      />
                      <Tooltip
                        contentStyle={{ 
                          backgroundColor: 'var(--bg-card-hover)', 
                          border: '1px solid var(--border-color)',
                          borderRadius: '8px',
                          color: 'white'
                        }}
                        itemStyle={{ color: 'white' }}
                        labelStyle={{ color: 'var(--text-secondary)', marginBottom: '5px' }}
                      />
                      <ReferenceLine x={selectedStock.graphData.find(d => d.predicted !== null && d.actual !== null)?.date} stroke="var(--accent-purple)" strokeDasharray="3 3" />
                      
                      {/* Actual Historical Line */}
                      <Line 
                        type="monotone" 
                        dataKey="actual" 
                        stroke="var(--text-primary)" 
                        strokeWidth={3} 
                        dot={false}
                        name="Actual Price"
                      />
                      
                      {/* Predicted Line */}
                      <Line 
                        type="monotone" 
                        dataKey="predicted" 
                        stroke="var(--accent-purple)" 
                        strokeWidth={3}
                        strokeDasharray="5 5"
                        dot={false}
                        name="AI Prediction"
                      />
                    </LineChart>
                  </ResponsiveContainer>
                </div>

                <div className="ai-insights-box">
                  <h3><Shield size={18} color="var(--accent-green)" /> AI Model Insights</h3>
                  <div className="insights-grid">
                    <div className="insight-item">
                      <span className="label">Algorithm:</span>
                      <span className="value">Random Forest Ensemble</span>
                    </div>
                    <div className="insight-item">
                      <span className="label">Data Source:</span>
                      <span className="value">2-Year Historical Marketplace Data (NSE)</span>
                    </div>
                    <div className="insight-item">
                      <span className="label">Key Indicators:</span>
                      <span className="value">RSI, SMA(5/20/50), Rolling Volatility, Momentum_20d</span>
                    </div>
                    <div className="insight-item">
                      <span className="label">Accuracy Optimization:</span>
                      <span className="value">Feature-weighted regression for real predictions</span>
                    </div>
                  </div>
                </div>
              </>
            ) : (
              <div className="empty-state">Select a stock to view forecast</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
