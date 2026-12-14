# automation.py
# at night: reads the cafe's data, forecasts usage, and orders beans
# ONLY talks to the adapter, never to the simulator

import math
from datetime import timedelta
import numpy as np
import pandas as pd
from adapters import simulated as adapter

#settings that are entered by manager
grams_per_dose = 18
bag_weight = 5.0 * 0.4536
packaging_weight = 0.05
lead_time = 1
no_delivery_days = [6]
cover_days = 5

safety_stock_kg = 3.0
max_bags = 10
tolerance = 0.15
waste_threshold = 0.08

#fsa states
stocked = "Stocked"
low = "Low"
ordered = "Ordered"
hold = "Hold"

# automation memory
state = {
    "status": stocked,
    "last_weight": None,
    "pending_bags": 0,
    "expected_delivery": None,
}

alerts = []

def alert(message):
    line = f"{adapter.today()}: {message}"
    alerts.append(line)
    print("ALERT:", line)

def beans_on_shelf(weight):
    # scale weighs beans + packaging
    bag_total = bag_weight + packaging_weight
    return weight * bag_weight / bag_total

# what changed on the shelf since last night
def check_shelf(weight):
    #compare tonight's reading w last night's
    #returns kg of beans used today/None
    last = state["last_weight"]
    if last is None:
        return None
    went_up = weight > last + 0.1

    #if delivery arrived
    if went_up and state["status"] == ordered:
        delivered = state["pending_bags"]
        print(f"delivery detected: {delivered} bags")
        state["status"] = stocked
        state["pending_bags"]=0
        state["expected_delivery"] = None
        return beans_on_shelf(last) + delivered * bag_weight - beans_on_shelf(weight)

    #if its heavier but there was no delivery
    if went_up:
        alert("shelf got heavier but no delivery was expected; ordering is paused")
        state["status"] = hold
        return None

    #if beans were used ==  a normal day
    return beans_on_shelf(last) - beans_on_shelf(weight)

def grinder_kg(day):
    #beans used today acc to grinder's dose count
    return adapter.get_doses(day) * grams_per_dose / 1000

def cross_check(used_scale, used_grinder):
    # are the two measurements diff? if so, pause ordering
    difference = abs(used_scale - used_grinder)
    if difference > tolerance * used_grinder:
        alert(f"scale says {used_scale:.2f} kg used but grinder says {used_grinder:.2f} kg; ordering is paused")
        state["status"] = hold
        return False
    return True

# weekday regression
def usage_history():
    # beans used every past day, according to the grinder
    history = adapter.get_dose_history()
    history["kg"] = history["doses_ground"] * grams_per_dose / 1000
    history["weekday"] = history["date"].dt.weekday
    first = history["date"].min()
    history["week"] = (history["date"] - first).dt.days // 7
    return history


def predict_day(history, day, weeks=12):
    # predict one day's usage from the same weekday in past weeks
    same_day = history[history["weekday"] == day.weekday()]
    # only the most recent 12
    same_day = same_day.tail(weeks)
    slope, intercept = np.polyfit(same_day["week"], same_day["kg"], 1)
    week = (pd.Timestamp(day) - history["date"].min()).days // 7
    return slope * week + intercept


def forecast(days):
    # total predicted usage over a list of days
    history = usage_history()
    return sum(predict_day(history, d) for d in days)

# decide if to order and how much

def next_delivery(order_day):
    # the day an order placed on order_day would arrive
    arrival = order_day + timedelta(days=lead_time)
    while arrival.weekday() in no_delivery_days:
        arrival = arrival + timedelta(days=1)
    return arrival

def days_between(start, end):
    # a list a days from start up to end 
    return [start + timedelta(days=i) for i in range((end-start).days)]

def decide_order(stock, today):
    #returns bags to order and kg needed to safely wait another day
    tomorrow = today + timedelta(days=1)

    #if we wait, the next order arrives on this specific day:
    wait_until = next_delivery(tomorrow)
    need = forecast(days_between(tomorrow, wait_until)) + safety_stock_kg

    if stock >= need:
        return 0, need

    #order enough for next cover_days days

    target = forecast(days_between(tomorrow, tomorrow + timedelta(days=cover_days))) + safety_stock_kg
    bags = math.ceil((target - stock) / bag_weight)
    return bags, need

def run_nightly():
    #runs ever night at closing: returns summary of what was done
    today = adapter.today()
    weight = adapter.read_scale()

    #waiting for manager to fix an issue if applicable
    if state["status"] == hold:
        return "on hold, waiting for manager's direction"

    #what happened on todays shelf
    used = check_shelf(weight)
    state["last_weight"] = weight
    if state["status"] == hold:
        return "hold"

    # does scale and grinder match ?
    if used is not None:
        grinder_used = grinder_kg(today)
        data_ok = cross_check(used, grinder_used)
        if not data_ok:
            return "hold"

    # an order is on the way: don't order again
    if state["status"] == ordered:
        if today > state["expected_delivery"]:
            alert("delivery is late; ordering paused until the manager checks")
            state["status"] = hold
            return "hold"
        return "waiting for delivery"

    #how much coffee is there and do we need more?
    stock = beans_on_shelf(weight)
    bags, need = decide_order(stock, today)

    if bags == 0:
       #is it close to the limit? then mark as low
        if stock < need + safety_stock_kg:
           state["status"] = low
        else:
           state["status"] = stocked
        return f"{stock:.1f} kg is enough (need {need:.1f})"

    #safety check, dont place an unusually large amouont
    if bags > max_bags:
        alert(f"order of {bags} bags is unusually large; review is needed")
        state["status"] = hold
        return "hold"

    # safety check, an order can't be negative
    if bags < 0:
        alert(f"calculated an order of {bags} bags, which is impossible; review needed")
        state["status"] = hold
        return "hold"

    #place the order
    arrival = adapter.place_order(bags)
    state["status"] = ordered
    state["pending_bags"] = bags
    state["expected_delivery"] = arrival
    return f"ordered {bags} bags, arriving {arrival}"

def resolve_hold():
    # the manager checked the shelf and fixed the problem
    state["last_weight"] = adapter.read_scale()
    state["status"] = stocked