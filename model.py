"""Learns which crops suit a climate from what Indian districts really grow.

Run: python model.py            (prints the test results and writes site/data.json)

The test hides whole states. Neighbouring districts are alike, so testing on random districts
would make the model look better than it is.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).parent
GROWN = 0.01  # a crop counts as grown if it covers at least 1% of the district's crop area
MIN_DISTRICTS = 20  # crops grown in fewer districts have too few examples to learn from
SIMILAR = 15
MIN_SCORE = 0.4  # lowest model score for suggesting a crop
MIN_GROWERS = 5  # and at least this many of the 15 similar districts must grow it
# Dry districts grow these only with heavy irrigation, which the model cannot see.
THIRSTY = ["Rice", "Sugarcane", "Banana", "Jute"]
THIRSTY_RAIN = 800  # mm a year

NAMES = {
    "Arhar/Tur": "Pigeon pea (tur)", "Bajra": "Pearl millet (bajra)", "Cashewnut": "Cashew",
    "Cotton(Lint)": "Cotton", "Cowpea(Lobia)": "Cowpea (lobia)", "Dry Chillies": "Chilli",
    "Gram": "Chickpea (gram)", "Guar Seed": "Guar", "Horse-Gram": "Horse gram",
    "Jowar": "Sorghum (jowar)", "Khesari": "Grass pea (khesari)", "Masoor": "Lentil (masoor)",
    "Moong(Green Gram)": "Green gram (moong)", "Moth": "Moth bean", "Niger Seed": "Niger seed",
    "Peas & Beans (Pulses)": "Peas and beans", "Ragi": "Finger millet (ragi)",
    "Rapeseed &Mustard": "Mustard and rapeseed", "Sesamum": "Sesame", "Small Millets": "Small millets",
    "Soyabean": "Soybean", "Tapioca": "Cassava (tapioca)", "Urad": "Black gram (urad)",
    "Castor Seed": "Castor", "Mesta": "Mesta (kenaf)",
}
SEASONS = {"Autumn": "Kharif", "Winter": "Rabi"}  # older names some states still use


def load():
    climate = pd.read_csv(ROOT / "data" / "climate.csv")
    crops = pd.read_csv(ROOT / "data" / "crops.csv")
    area = crops.groupby(["state", "district", "crop"]).area.sum().unstack(fill_value=0)
    share = area.div(area.sum(axis=1), axis=0)
    climate = climate.set_index(["state", "district"])
    climate = climate.loc[climate.index.intersection(share.index)]
    share = share.loc[climate.index]
    grown = share >= GROWN
    grown = grown.loc[:, grown.sum() >= MIN_DISTRICTS]
    has_crop = grown.any(axis=1)
    return climate[has_crop], share[has_crop], grown[has_crop], crops


def predict_hidden_states(features, grown, states):
    """Scores every district with a model that never saw that district's state."""
    scores = np.zeros(grown.shape)
    common = np.zeros(grown.shape)
    for train, test in GroupKFold(8).split(features, grown, states):
        model = RandomForestClassifier(400, min_samples_leaf=3, random_state=0, n_jobs=-1)
        model.fit(features[train], grown[train])
        scores[test] = np.column_stack(
            [p[:, 1] if p.shape[1] == 2 else np.zeros(len(test)) for p in model.predict_proba(features[test])])
        common[test] = grown[train].mean(axis=0)
    return scores, common


def measure(scores, grown, main_crop):
    best = np.argsort(-scores, axis=1)
    return {
        "top3_grown": round(float(np.take_along_axis(grown, best[:, :3], 1).mean()), 3),
        "main_crop_in_top5": round(float((best[:, :5] == main_crop[:, None]).any(axis=1).mean()), 3),
    }


def similar_districts(features, states):
    """The districts in other states whose climate is closest."""
    z = StandardScaler().fit_transform(features)
    distance = np.linalg.norm(z[:, None] - z[None], axis=2)
    distance[states[:, None] == states[None]] = np.inf
    return np.argsort(distance, axis=1)[:, :SIMILAR]


def export(climate, share, grown, crops, scores, metrics):
    names = list(share.columns)
    column = {crop: i for i, crop in enumerate(names)}
    model_crops = [column[c] for c in grown.columns]
    by_season = crops.assign(season=crops.season.replace(SEASONS)).groupby(
        ["state", "district", "crop", "season"]).area.sum()
    season = by_season.reset_index().sort_values("area").drop_duplicates(
        ["state", "district", "crop"], keep="last").set_index(["state", "district", "crop"]).season
    totals = crops.groupby(["state", "district", "crop"])[["tonnes", "tonnes_area"]].sum()
    yields = (totals.tonnes / totals.tonnes_area.where(totals.tonnes_area > 0)).unstack()
    yields = yields.reindex(index=climate.index, columns=names).where(share >= GROWN)
    shares, grown_all, yield_values = share.to_numpy(), (share >= GROWN).to_numpy(), yields.to_numpy()

    def rounded(value):
        return None if np.isnan(value) or value == 0 else round(float(value), 2)

    def median(values):
        values = values[~np.isnan(values)]
        return rounded(np.median(values)) if len(values) else None

    states = climate.index.get_level_values(0).to_numpy()
    similar = similar_districts(climate.drop(columns=["lat", "lon"]).to_numpy(), states)
    districts = []
    for i, (state, district) in enumerate(climate.index):
        row = climate.iloc[i]
        local = [[int(c), round(100 * shares[i, c], 1), season[(state, district, names[c])],
                  rounded(yield_values[i, c])]
                 for c in np.argsort(-shares[i])[:6] if grown_all[i, c]]
        rain = row.rain_monsoon + row.rain_after_monsoon + row.rain_dry_months
        ideas, too_thirsty = [], []
        for j in np.argsort(-scores[i]):
            c = model_crops[j]
            growers = [int(s) for s in similar[i] if grown_all[s, c]]
            if scores[i, j] < MIN_SCORE or grown_all[i, c] or len(growers) < MIN_GROWERS:
                continue
            if names[c] in THIRSTY and rain < THIRSTY_RAIN:
                too_thirsty.append(c)
            else:
                ideas.append([c, len(growers), growers[:3], median(yield_values[growers, c])])
        districts.append({
            "state": state, "name": district, "lat": row.lat, "lon": row.lon,
            "temp": round(row.temp_year, 1), "rain": round(rain),
            "humidity": round(row.humidity_monsoon), "crops": local, "ideas": ideas[:4], "tooThirsty": too_thirsty,
        })
    return {"metrics": metrics, "similar": SIMILAR, "crops": [NAMES.get(n, n) for n in names],
            "typicalYield": [median(yield_values[:, c]) for c in range(len(names))], "districts": districts}


def main():
    climate, share, grown, crops = load()
    features = climate.drop(columns=["lat", "lon"]).to_numpy()
    states = climate.index.get_level_values(0).to_numpy()
    actual = grown.to_numpy()
    main_crop = share[grown.columns].to_numpy().argmax(axis=1)
    scores, common = predict_hidden_states(features, actual, states)
    metrics = {"districts": len(climate), "states": len(set(states)), "crops": len(grown.columns),
               "model": measure(scores, actual, main_crop), "common": measure(common, actual, main_crop)}
    data = export(climate, share, grown, crops, scores, metrics)
    (ROOT / "site" / "data.json").write_text(json.dumps(data, separators=(",", ":")))

    print(json.dumps(metrics, indent=2))
    suggested = scores >= MIN_SCORE
    print(f"Crops scoring {MIN_SCORE} or more that are really grown: {actual[suggested].mean():.1%}")
    print("Districts with at least one new crop idea:", sum(bool(d["ideas"]) for d in data["districts"]))


if __name__ == "__main__":
    main()
