# SmartCrop

Pick any of 707 Indian districts to see what grows there now, and which other crops suit its climate.

**Website:** https://muskanjarwal.github.io/Crop-Yield-Prediction-using-Environmental-Factors/

## Why I rebuilt it

The first version (`first-version/`) scored 97.5% on a popular crop dataset. When I tested that dataset against real districts, its suggestions were worse than guessing. So I started again with government crop records and NASA climate data.

Share of each model's top 3 crops that are really grown in the district, using the 11 crops in both datasets:

| Model | Result |
|---|---|
| First version's dataset | 35.4% |
| Guessing India's most common crops | 59.2% |
| **New model** | **67.9%** |

With all 38 crops:

| | New model | Guessing |
|---|---|---|
| Top 3 crops really grown there | **80.1%** | 67.3% |
| District's main crop is in the top 5 | **87.6%** | 76.8% |

Every score comes from a model that never saw that district's state. Neighbouring districts are alike, so a random split would look better than it should.

## How it works

1. `prepare.py` combines five years of crop area for each district with 14 climate features.
2. `model.py` trains a Random Forest model to predict which crops a climate supports, then tests it on hidden states.
3. A crop is suggested if the model scores it well, it covers under 1% of the district's crop area, and at least 5 of the 15 districts with the closest climate in other states grow it.
4. Results are saved to `site/data.json`, so the website needs no server.

## Soil test page

[This page](https://muskanjarwal.github.io/Crop-Yield-Prediction-using-Environmental-Factors/soil.html) suggests crops from nitrogen, phosphorus, potassium, pH and weather. It is a demo: the model (Gaussian Naive Bayes, `soil_model.py`) learned from the first version's practice dataset. In 5-fold cross-validation its first choice is right 98.6% of the time, or 96.0% when every reading has a random error of about 10%. Those scores are for the practice data, not real farms.

## Run it

```sh
pip install -r requirements.txt
python model.py                    # test the model and rebuild the website data
python compare_first_version.py
python soil_model.py               # rebuild the soil test model
python -m pytest && node --test tests/soil.test.mjs
python -m http.server -d site      # open http://localhost:8000
```

`data/` already holds the prepared files. To rebuild them, see `prepare.py`.

## Limits

- The district planner uses climate only. It does not know soil, irrigation, prices or pests.
- "Grown there" is not proof that a crop is the best choice, and a suggestion is not proof that it will succeed.
- Rice, sugarcane, banana and jute are never suggested where rainfall is under 800 mm, because those areas depend on irrigation.
- 31 districts are missing, mostly new ones without a boundary in the source map.
- Yields are hidden for cotton, jute, mesta, sunn hemp and coconut, because the source gives the wrong unit.

## Data

- Crops: Directorate of Economics and Statistics, through [India Data Portal](https://ckandev.indiadataportal.com/dataset/area-production-yield-apy), ODC-BY. Years 2018-19 to 2022-23.
- Climate: [NASA POWER](https://power.larc.nasa.gov/) averages, 2001 to 2025.
- District centres were calculated from [india-maps-data](https://github.com/udit-001/india-maps-data).
