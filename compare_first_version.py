"""Tests the first version's dataset on real districts.

Both models rank only the crops found in both datasets, using temperature, humidity and rainfall
in the monsoon months. Run: python compare_first_version.py
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

import model

SAME_CROP = {
    "rice": "Rice", "maize": "Maize", "chickpea": "Gram", "lentil": "Masoor", "blackgram": "Urad",
    "mungbean": "Moong(Green Gram)", "pigeonpeas": "Arhar/Tur", "cotton": "Cotton(Lint)",
    "jute": "Jute", "coconut": "Coconut", "banana": "Banana",
}

first = pd.read_csv(model.ROOT / "first-version" / "Agri.csv")
first = first[first.label.isin(SAME_CROP)]
climate, share, grown, _ = model.load()
states = climate.index.get_level_values(0).to_numpy()
crops = list(SAME_CROP.values())
actual = grown[crops].to_numpy()
grows_any = actual.any(axis=1)

old = RandomForestClassifier(300, random_state=0).fit(first[["temperature", "humidity", "rainfall"]].to_numpy(), first.label)
real = np.column_stack([climate.temp_monsoon, climate.humidity_monsoon, climate.rain_monsoon / 4])
scores = old.predict_proba(real)[:, [list(old.classes_).index(c) for c in SAME_CROP]]
new, common = model.predict_hidden_states(climate.drop(columns=["lat", "lon"]).to_numpy(), grown.to_numpy(), states)
columns = [list(grown.columns).index(c) for c in crops]
for name, s in {"First version": scores, "Most common crops": common[:, columns], "New model": new[:, columns]}.items():
    top = np.argsort(-s[grows_any], axis=1)[:, :3]
    print(f"{name:<20}{np.take_along_axis(actual[grows_any], top, 1).mean():.1%} of top 3 crops are really grown")
