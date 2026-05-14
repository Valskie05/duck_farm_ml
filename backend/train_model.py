import pandas as pd
from sklearn.linear_model import LinearRegression
import joblib

# 1. Load the dataset
df = pd.read_csv("duck_farm_production_data.csv")

# 2. Select Features (X) and Target (y)
# We want to predict eggs based on the number of ducks and the quality of feed
X = df[['Duck_Count', 'Pellet_Machine_Output_KG']]
y = df['Daily_Egg_Count']

# 3. Train the Linear Regression model
model = LinearRegression()
model.fit(X, y)
# 4. Save the model to a file
joblib.dump(model, "duck_model.pkl")

print("Success: duck_model.pkl has been created!")