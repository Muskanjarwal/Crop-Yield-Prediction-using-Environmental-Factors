import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import soil_model  # noqa: E402

X, y = soil_model.load()


def test_accuracy_stays_at_the_published_level():
    assert soil_model.evaluate(X, y)[0] > 0.98


def test_margin_helps_when_readings_are_imperfect():
    with_margin = soil_model.evaluate(X, y, error=0.1)[0]
    assert with_margin > soil_model.evaluate(X, y, error=0.1, margin=0)[0] + 0.1


def test_website_uses_the_current_model():
    assert json.loads((ROOT / "site" / "soil-model.json").read_text()) == soil_model.export(X, y)
