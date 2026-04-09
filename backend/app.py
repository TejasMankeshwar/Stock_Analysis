from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from services.stock_analysis import get_recommendations

app = FastAPI(title="AI Stock Recommendations MVP")

# Allow CORS for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Replace with actual frontend URL in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"message": "Welcome to the API. Use /api/recommendations?horizon=1M"}

@app.get("/api/recommendations")
def recommendations(horizon: str = "1M"):
    """
    Returns top 5 stock recommendations.
    Valid horizons: 1W, 1M, 3M
    """
    if horizon not in ["1W", "1M", "3M"]:
        horizon = "1M"
    
    from datetime import datetime
    data = get_recommendations(horizon)
    return {
        "horizon": horizon, 
        "recommendations": data,
        "syncedAt": datetime.now().strftime("%I:%M %p")
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
