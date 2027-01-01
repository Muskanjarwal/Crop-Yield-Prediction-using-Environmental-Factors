"""Trains the crop model, measures it, and writes site/model.json for the website.

Run: python model.py

The model is Gaussian Naive Bayes: for each crop it stores the average and spread of each
condition. It also assumes every reading may be off by 10%, which makes it far more reliable
when measurements are not perfect.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).parent
SOIL_TEST = ["N", "P", "K"]
MARGIN = 0.10


def load():
    data = pd.read_csv(ROOT / "Agri.csv")
    return data.drop(columns="label"), data["label"].to_numpy()


def train(X, y, margin=MARGIN):
    """Returns (crops, mean, sd), where mean and sd have one row per crop."""
    values = X.to_numpy(float)
    crops = np.unique(y)
    mean = np.array([values[y == crop].mean(0) for crop in crops])
    variance = np.array([values[y == crop].var(0) for crop in crops])
    return crops, mean, np.sqrt(variance + (margin * mean) ** 2 + 1e-9 * values.var(0))


def rank(model, values):
    """Crop indexes for each row, best first."""
    _, mean, sd = model
    z = (np.asarray(values, float)[:, None] - mean) / sd
    return np.argsort((0.5 * z**2 + np.log(sd)).sum(2), axis=1, kind="stable")


def evaluate(X, y, error=0.0, margin=MARGIN):
    """5-fold cross-validated top-1 and top-3 accuracy, with optional random reading errors."""
    rng = np.random.default_rng(0)
    first = top3 = 0
    for fit, test in StratifiedKFold(5, shuffle=True, random_state=0).split(X, y):
        model = train(X.iloc[fit], y[fit], margin)
        values = X.iloc[test].to_numpy(float)
        best = model[0][rank(model, values * (1 + rng.normal(0, error, values.shape)))]
        first += (best[:, 0] == y[test]).sum()
        top3 += (best[:, :3] == y[test][:, None]).any(1).sum()
    return round(first / len(y), 4), round(top3 / len(y), 4)


def export(X, y):
    crops, mean, sd = train(X, y)
    groups = X.groupby(y)
    return {
        "features": list(X.columns),
        "crops": list(crops),
        "mean": mean.round(5).tolist(),
        "sd": sd.round(5).tolist(),
        "low": groups.quantile(0.05).round(2).to_numpy().tolist(),
        "high": groups.quantile(0.95).round(2).to_numpy().tolist(),
        "min": X.min().round(2).tolist(),
        "max": X.max().round(2).tolist(),
    }


def main():
    X, y = load()
    print(f"{'Inputs':<22}{'Reading error':<15}{'First choice':<14}Top 3")
    for name, columns in {"With soil test": X, "Without soil test": X.drop(columns=SOIL_TEST)}.items():
        for error in (0.0, 0.1):
            first, top3 = evaluate(columns, y, error)
            print(f"{name:<22}{error:<15.0%}{first:<14.1%}{top3:.1%}")
    first, top3 = evaluate(X, y, 0.1, margin=0)
    print(f"{'  no 10% margin':<22}{0.1:<15.0%}{first:<14.1%}{top3:.1%}")

    (ROOT / "site" / "model.json").write_text(json.dumps(export(X, y)))
    model = train(X, y)
    sample = X.sample(60, random_state=1)
    best = model[0][rank(model, sample)][:, :3]
    (ROOT / "tests" / "expected.json").write_text(
        json.dumps([{"values": v, "top3": b} for v, b in zip(sample.to_numpy().tolist(), best.tolist())]))


if __name__ == "__main__":
    main()
