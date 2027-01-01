"""Turns the raw government crop records into two small files that model.py uses.

Usage: python prepare.py crop-wise-area-production-yield.csv district-centres.json nasa-grid.json

The two JSON files were built once from public sources (see README) and are not needed again,
because the results are saved in data/.
"""
import json
import sys

import pandas as pd

FIRST_YEAR = "2018-2019"
# The source labels these "Tonnes", but the values are clearly bales or, for coconut, nuts.
WRONG_UNIT = ["Cotton(Lint)", "Jute", "Mesta", "Sannhamp", "Coconut"]
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
DAYS = dict(zip(MONTHS, [31, 28.25, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]))
MONSOON, WINTER = MONTHS[5:9], ["NOV", "DEC", "JAN", "FEB"]


def nasa_cell(place):
    """NASA's weather grid is 0.5 by 0.625 degrees, so nearby districts share one cell."""
    return f"{round(place['lat'] / 0.5) * 0.5:.3f},{round(place['lon'] / 0.625) * 0.625:.3f}"


def climate_features(grid):
    def mean(name, months):
        return sum(grid[name][m] for m in months) / len(months)

    def rain(months):
        return sum(grid["PRECTOTCORR"][m] * DAYS[m] for m in months)

    return {
        "temp_year": mean("T2M", MONTHS),
        "temp_coldest_month": min(grid["T2M"][m] for m in MONTHS),
        "temp_hottest_month": max(grid["T2M"][m] for m in MONTHS),
        "temp_monsoon": mean("T2M", MONSOON),
        "temp_winter": mean("T2M", WINTER),
        "rain_monsoon": rain(MONSOON),
        "rain_after_monsoon": rain(MONTHS[9:12]),
        "rain_dry_months": rain(MONTHS[:5]),
        "humidity_monsoon": mean("RH2M", MONSOON),
        "humidity_winter": mean("RH2M", WINTER),
        "humidity_spring": mean("RH2M", MONTHS[2:5]),
        "sun_year": mean("ALLSKY_SFC_SW_DWN", MONTHS),
        "sun_monsoon": mean("ALLSKY_SFC_SW_DWN", MONSOON),
        "elevation": grid["elev"],
    }


def main(raw_path, centres_path, grid_path):
    with open(centres_path) as a, open(grid_path) as b:
        centres, grid = json.load(a), json.load(b)
    rows = []
    for key, place in sorted(centres.items()):
        if nasa_cell(place) in grid:
            state, district = key.split("|")
            rows.append({"state": state, "district": district, "lat": place["lat"], "lon": place["lon"],
                         **climate_features(grid[nasa_cell(place)])})
    climate = pd.DataFrame(rows)
    climate.round(2).to_csv("data/climate.csv", index=False)

    raw = pd.read_csv(raw_path, low_memory=False).rename(
        columns={"state_name": "state", "district_name": "district", "crop_name": "crop"})
    # "Total" repeats the seasonal rows, and "Other ..." is not a crop anyone can plant.
    raw = raw[(raw.year >= FIRST_YEAR) & (raw.season != "Total")
              & ~raw.crop.str.contains("Other|Processed|Dry Ginger")]
    raw = raw.merge(climate[["state", "district"]])
    raw["tonnes"] = raw.production.where(~raw.crop.isin(WRONG_UNIT))
    raw["tonnes_area"] = raw.area.where(raw.tonnes.notna())
    crops = raw.groupby(["state", "district", "crop", "season"], as_index=False)[
        ["area", "tonnes", "tonnes_area"]].sum()
    crops.round(1).to_csv("data/crops.csv", index=False)
    print(len(climate), "districts,", len(crops), "crop rows from", raw.year.min(), "to", raw.year.max())


if __name__ == "__main__":
    main(*sys.argv[1:])
