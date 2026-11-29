"""Download the ECMWF S2S GRIB files listed in the notebook's plan table.

Run this yourself from a terminal (python get_data.py) AFTER checking the plan
table printed by the Config cell of enso_leads.ipynb. The Config cell writes
events.csv; this script reads it, so dates are only ever edited in one place.

NOTE: you must have credentials from
https://ecds.ecmwf.int/datasets/s2s-forecasts?tab=download in your cdsapi config file.
"""
import os
import pandas as pd

# Build paths from this script's folder so it works no matter where it is run from
HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "DATA")
EVENTS_CSV = os.path.join(HERE, "events.csv")

LEADS = [7, 14, 21, 28]                       # must match the notebook's Config cell
VARIABLES = ["snow_fall_water_equivalent"]    # snowfall only; wind is out of scope

# 0 to 840 h (35 days) covers the end of the 7-day window even for the 28-day lead
STEPS = [str(h) for h in range(0, 841, 24)]


def plan_init_dates(events):
    """Same logic as the notebook: init = target_start minus each lead (placeholders skipped)."""
    inits = []
    for _, ev in events.iterrows():
        if ev.target_start == "TBD":
            print(f"skipping placeholder row: {ev.phase}")
            continue
        for lead in LEADS:
            inits.append(pd.Timestamp(ev.target_start) - pd.Timedelta(days=lead))
    return inits


def main():
    import cdsapi                              # imported here so the module can be read without it
    os.makedirs(DATA_DIR, exist_ok=True)
    events = pd.read_csv(EVENTS_CSV, dtype=str)
    client = cdsapi.Client()

    for init in plan_init_dates(events):
        target = os.path.join(DATA_DIR, f"s2s_{init:%Y%m%d}.grib")
        if os.path.exists(target):
            print("exists, skipping:", target)
            continue

        request = {
            "origin": "ecmwf",
            "year": f"{init:%Y}",
            "month": f"{init:%m}",
            "day": f"{init:%d}",
            "time": "00:00",
            "level_type": "single_level",
            "variable": VARIABLES,
            "forecast_type": "perturbed_forecast",
            "leadtime_hour": STEPS,
            "data_format": "grib",
            "area": [43, -110, 36, -101],
        }
        print("requesting", target)
        try:
            # Download to a temporary name first: a half-finished file would
            # otherwise "exist" next time and be skipped forever.
            client.retrieve("s2s-forecasts", request).download(target + ".part")
            os.replace(target + ".part", target)
        except Exception as err:               # one failed request should not stop the rest
            print(f"FAILED {target}: {err}")


if __name__ == "__main__":
    main()
