import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import model  # noqa: E402

X, y = model.load()


def test_accuracy_stays_at_the_published_level():
    assert model.evaluate(X, y)[0] > 0.98
    assert model.evaluate(X.drop(columns=model.SOIL_TEST), y)[1] > 0.98


def test_margin_helps_when_readings_are_imperfect():
    assert model.evaluate(X, y, error=0.1)[0] > model.evaluate(X, y, error=0.1, margin=0)[0] + 0.1


def test_website_uses_the_current_model():
    assert json.loads((ROOT / "site" / "model.json").read_text()) == model.export(X, y)
