# SmartCrop

Recommends crops for a field from its weather and soil values, **with or without a lab soil test**.

**Website:** https://muskanjarwal.github.io/Crop-Yield-Prediction-using-Environmental-Factors/

## Why

The first version (`crop prediction.ipynb`) reached 97.5% accuracy with KNN. But this dataset is very clean, and most models score highly on it. So this version asks more useful questions: does it work without a soil test, and does it hold up when readings are slightly wrong?

## Results

5-fold cross-validation on 2,200 samples and 22 crops:

| Inputs | Reading error | First choice | Top 3 |
|---|---|---|---|
| With soil test | 0% | 98.6% | 100% |
| With soil test | 10% | 96.0% | 100% |
| Without soil test | 0% | 86.8% | 98.9% |
| Without soil test | 10% | 69.8% | 93.9% |

Allowing for a 10% reading error inside the model raised first-choice accuracy on imperfect readings from 83.5% to 96.0%. The cost is about 1 percentage point on perfect readings with a soil test.

## How it works

1. `model.py` stores the average and spread of each condition for each crop (Gaussian Naive Bayes).
2. It saves them to a 5 KB file, `site/model.json`.
3. `site/predict.js` runs the model in the browser, so there is no server.
4. If a value is outside the data, or no crop fits, the site says so instead of guessing.

## Run it

```sh
pip install -r requirements.txt
python model.py                       # measure and export the model
python -m pytest && node --test tests/
python -m http.server -d site         # open http://localhost:8000
```

## Limits

- The data is unusually clean and balanced. These results will not carry over directly to real farms.
- It does not consider season, region, water supply, price or pests.
- The dataset does not clearly define its units for nutrients or the time period for rainfall.
