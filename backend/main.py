import io
import joblib
import pandas as pd
import numpy as np

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from sklearn.linear_model import LinearRegression

app = FastAPI(title="Duck AI: Decision Support API")

# --- 1. CORS Configuration ---
# Enables your Flutter web/mobile app to communicate with this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

MODEL_STORAGE = "duck_models.pkl"
CONFIG_STORAGE = "farm_config.pkl"

# Global state for models and pricing
models = {}
farm_config = {
    "egg_price": 7.0,
    "feed_cost": 35.0
}


def save_state():
    joblib.dump(models, MODEL_STORAGE)
    joblib.dump(farm_config, CONFIG_STORAGE)


# Load existing state on startup
try:
    models = joblib.load(MODEL_STORAGE)
    farm_config = joblib.load(CONFIG_STORAGE)
    print("System state loaded.")
except:
    print("No models found. Upload CSV to begin training.")


@app.get("/")
def home():
    """Confirms the API is online"""
    return {
        "message": "Duck Farm Production API is online"
    }


@app.post("/upload-csv")
async def train_system(file: UploadFile = File(...)):
    """Trains multiple ML models based on the comprehensive CSV"""

    global models, farm_config

    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))

        # 1. Update Pricing Configuration from the CSV
        # We assume the last row contains the current market prices
        if 'Egg_Price_PHP' in df.columns:
            farm_config["egg_price"] = float(df['Egg_Price_PHP'].iloc[-1])

        # 2. Define Features (X) and Targets (Y)
        X = df[['Duck_Count']]

        targets = {
            'feeds': 'Commercial_Feeds_KG',
            'machine_input': 'Machine_Input_KG',
            'waste': 'Waste_Pellets_KG',
            'restaurants': 'Restaurants_Needed',
            'eggs': 'Lay_Eggs'
        }

        # Train a Linear Regression model for every target variable
        for key, column in targets.items():
            if column in df.columns:
                model = LinearRegression()
                model.fit(X, df[[column]])
                models[key] = model

        save_state()

        return {
            "status": "Success",
            "trained_targets": list(models.keys()),
            "config": farm_config
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Training Error: {str(e)}"
        )


@app.get("/predict")
async def predict_analysis(duck_count: int, money_on_hand: float):
    """Generates a comprehensive prediction for operational and financial scaling"""

    if not models:
        raise HTTPException(
            status_code=400,
            detail="Models not trained. Please upload CSV."
        )

    X_input = np.array([[duck_count]])

    # Generate Predictions
    # We round these for business logic
    pred_eggs = int(max(0, models['eggs'].predict(X_input)[0][0]))

    pred_feeds = round(
        float(models['feeds'].predict(X_input)[0][0]),
        2
    )

    pred_machine = round(
        float(models['machine_input'].predict(X_input)[0][0]),
        2
    )

    pred_waste = round(
        float(models['waste'].predict(X_input)[0][0]),
        2
    )

    pred_restaurants = int(
        np.ceil(models['restaurants'].predict(X_input)[0][0])
    )

    # Financial Calculations
    income = pred_eggs * farm_config["egg_price"]
    expenses = pred_feeds * farm_config["feed_cost"]

    net_income = income - expenses
    new_money = money_on_hand + net_income

    return {
        "duck_count": duck_count,

        "operational_forecast": {
            "commercial_feeds_kg": pred_feeds,
            "machine_input_kg": pred_machine,
            "waste_pellets_kg": pred_waste,
            "restaurants_needed": pred_restaurants,
            "predicted_eggs": pred_eggs
        },

        "financial_forecast": {
            "income": round(income, 2),
            "expenses": round(expenses, 2),
            "net_income": round(net_income, 2),
            "starting_balance": round(money_on_hand, 2),
            "ending_balance": round(new_money, 2)
        }
    }


@app.get("/forecast-chart")
async def get_chart_data(
    start_ducks: int,
    increase_per_day: int,
    days: int = 7
):
    """Provides time-series data for the Flutter Bar/Line charts"""

    chart_data = []
    current_ducks = start_ducks

    for i in range(days):
        X_val = np.array([[current_ducks]])

        eggs = int(models['eggs'].predict(X_val)[0][0])
        income = eggs * farm_config["egg_price"]

        chart_data.append({
            "day": i + 1,
            "duck_count": current_ducks,
            "predicted_income": round(income, 2)
        })

        # Simulates scaling up the farm
        current_ducks += increase_per_day

    return chart_data


if __name__ == "__main__":
    import uvicorn

    # Listens on port 8000 for local network access
    uvicorn.run(app, host="0.0.0.0", port=8000)