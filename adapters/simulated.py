# connects the automation to simulate cafe

import sys
from datetime import timedelta
from pathlib import Path
import pandas as pd

# let this file find simulator.py
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
import simulator
data_dir = root / "data"
_cafe = None 


def _get_cafe():
    # make the cafe the first time it's needed
    if _cafe is None:
        reset()
    return _cafe

def today():
    #business day that just closed
    return _get_cafe().next_day - timedelta(days=1)

def get_sales(day):
    # POS export for one day
    sales = pd.read_csv(data_dir / "sales.csv")
    return sales[sales["date"] == day.isoformat()].reset_index(drop=True)

def get_doses(day):
    # grinder dose counter for one day
    doses = pd.read_csv(data_dir / "doses.csv")
    row = doses[doses["date"] == day.isoformat()]
    if row.empty:
        raise ValueError(f"no grinder data for {day}")
    return int(row["doses_ground"].iloc[0])

def get_dose_history():
    # every day the grinder has recorded
    return pd.read_csv(data_dir / "doses.csv", parse_dates=["date"])


def read_scale():
    # current weight on the coffee shelf, in kg
    return _get_cafe().read_scale()


def place_order(bags):
    # order bags from the roaster; returns the delivery date
    return _get_cafe().place_order(bags)

def reset(weeks=12):
    # start over: regenerate the same 12 weeks of history (fixed seed)
    global _cafe
    _cafe = simulator.generate_history(weeks=weeks, out_dir=str(data_dir))

def simulate_next_day(busy=1.0):
    # run one business day in the cafe and save it to the csv files
    result = _get_cafe().simulate_day(busy=busy)
    simulator.save_day(result, out_dir=str(data_dir))
    return result

def put_on_shelf(kg):
    _get_cafe().put_on_shelf(kg)

def remove_from_shelf(kg):
    _get_cafe().remove_from_shelf(kg)