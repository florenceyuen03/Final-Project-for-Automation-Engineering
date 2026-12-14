#math to round 
#date for calendar day
#datetime for day + time
#timedelta for amount of time, eg: one day later
#path for building file paths for csv files

import math
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

seed = 42

# the cafe setup
grams_per_dose= 18
lb_to_kg = 0.4536
bag_weight = 5.0 * lb_to_kg
packaging_weight = 0.05
lead_time = 1 # roaster delivers the next day

#from 0-6, 6 being the day sunday
#no deliveries on sundays
no_delivery_days = [6] 

#average number of items sold per day (mon-sun)
weekday_item_sale = [150, 115, 120, 140, 175, 280, 200]
weekly_growth = 0.02 # cafe will get busier every wk by 2%

# menu items (grinder dose used, percentage of items)
menu = {
    "latte":      (1, 0.32),
    "cappuccino": (1, 0.12),
    "flat white": (1, 0.10),
    "americano":  (1, 0.15),
    "espresso":   (1, 0.06),
    "cortado":    (1, 0.07),
    "cold brew":  (0, 0.10),
    "tea":        (0, 0.08),
}

sizes = ["small", "medium", "large"]
open_hour, close_hour = 8, 19

# number of transactions that get voided, accounts for any accidents in pos
void_rate = 0.01 

class Cafe:
    # a simulated cafe 
    # use simulate_day() to run one business day

    def __init__(self, start_day, start_bags=10, random_seed=seed):
        # random num generator, seeded so every run can be the same
        self.rng = np.random.default_rng(random_seed)

        # first day of simulation
        self.start_day = start_day

        #next day of simulation
        self.next_day = start_day

        #kg of beans on shelf at the start
        self.beans_kg = start_bags * bag_weight

        # weight of non-coffee stuff (misc items like some other packaging or cafe item)
        self.extra_kg = 0.0

        #arrival date -> number of bags
        self.deliveries = {}

    def read_scale(self):
        #shelf scale: beans + packaging + anything else on it
        #count bags on shelf: open bag is still counted (ceiling)
        bags_on_shelf = math.ceil(self.beans_kg / bag_weight)

        weight = (self.beans_kg 
                + packaging_weight * bags_on_shelf 
                + self.extra_kg 
                + self.rng.normal(0, 0.005)) #+- sensor noise

        return round(max(weight, 0.0), 3)

    def place_order(self, bags):
        #mock roaster store, returns the date the bags will arrive at the cafe
        today = self.next_day - timedelta(days=1) # day that just closed
        arrival = today + timedelta(days=lead_time)

        #push to next day if the day is not deliverable
        while arrival.weekday() in no_delivery_days:
            arrival = arrival + timedelta(days=1)

        self.deliveries[arrival] = self.deliveries.get(arrival, 0) + bags
        return arrival

    def put_on_shelf(self, kg):
        # something that isn't coffee on scale shelf
        self.extra_kg += kg

    def remove_from_shelf(self, kg):
        #something that is removed
        self.extra_kg -= kg
        if self.extra_kg < 0:
            self.extra_kg = 0.0

    def simulate_day(self, busy=1.0):
        #simulate one day. busy=1.5 = 50% more customers than usual

        day = self.next_day
        weekday = day.weekday()
        week = (day - self.start_day).days // 7

        #deliveries arrive in morningn -> shelf
        delivered = self.deliveries.pop(day, 0)
        self.beans_kg += delivered * bag_weight

        # customers = weekday pattern x growth trend x noise
        mean = weekday_item_sale[weekday] * (1 + weekly_growth) ** week * busy
        n = self.rng.poisson(mean)
        sales = self._make_sales(day, n)

        #doses ground = doses for drinks + waste
        sold = sales[sales["status"] == "completed"]
        expected_doses = int(sold["item_name"].map(lambda i: menu[i][0]).sum())
        dial_in = int(self.rng.integers(3, 6))
        remakes = int(self.rng.binomial(expected_doses, 0.03))
        doses_ground = expected_doses + dial_in + remakes

        #beans come off shelf
        used_kg = doses_ground * grams_per_dose / 1000
        stockout = used_kg > self.beans_kg
        self.beans_kg = max(self.beans_kg - used_kg, 0.0)

        # close up
        self.next_day = day + timedelta(days=1)


        return {
            "date": day,
            "sales": sales,
            "doses_ground": doses_ground,
            "weight_kg": self.read_scale(),
            "delivered_bags": delivered,
            "stockout": stockout,
        }

    def _make_sales(self, day, n):
    #builds pos rows for n customers on one day

        #what the customer bought
        names = list(menu)
        shares = np.array([menu[i][1] for i in names])
        items = self.rng.choice(names, size=n, p=shares / shares.sum())

        #when the item was bought
        rush = self.rng.normal(9.0, 1.2, size=n)
        spread = self.rng.uniform(open_hour, close_hour, size=n)
        hours = np.where(self.rng.random(n) < 0.6, rush, spread)
        hours = np.clip(hours, open_hour, close_hour - 0.01)  # only while open

        # turn hours (like 9.25) into timestamps (like 2026-09-14 09:15)
        stamps = [datetime.combine(day, datetime.min.time()) + timedelta(hours=float(h))
                    for h in np.sort(hours)]

        # 3. build the table
        return pd.DataFrame({
            "date": day.isoformat(),
            "timestamp": [s.strftime("%Y-%m-%d %H:%M") for s in stamps],
            "item_name": items,
            "size": self.rng.choice(sizes, size=n),
            "quantity":1,
            "status": np.where(self.rng.random(n) < void_rate, "voided", "completed"),
        })

def save_day(result, out_dir="data"):
    #append simulated day to csv files
    out = Path(out_dir)
    out.mkdir(exist_ok = True)
    day = result["date"].isoformat()

    #file gets its own table
    rows = {
        "sales.csv": result["sales"],
        "doses.csv": pd.DataFrame([{"date": day, "doses_ground": result["doses_ground"]}]),
        "scale.csv": pd.DataFrame([{"date": day, "weight_kg": result["weight_kg"]}]),
    }

    # add each table to the end of its file
    for name, frame in rows.items():
        path = out / name
        frame.to_csv(path, mode="a", header=not path.exists(), index=False)

def generate_history(weeks=12, start_day=date(2026, 9, 14), out_dir="data"):
    # simulate past weeks and save them as csv files
    # before the automation existed, a person reordered by hand

    # start fresh: delete old files so data isn't added twice
    out = Path(out_dir)
    for name in ("sales.csv", "doses.csv", "scale.csv"):
        (out / name).unlink(missing_ok=True)

    cafe = Cafe(start_day)
    stockouts = 0

    for _ in range(weeks * 7):
        result = cafe.simulate_day()
        save_day(result, out_dir)
        stockouts += result["stockout"]

        # the old manual process: a person eyeballs the shelf
        if cafe.beans_kg < 6 and not cafe.deliveries:
            cafe.place_order(8)

    print(f"manual reordering ran out of beans {stockouts} times")
    return cafe

if __name__ == "__main__":
    cafe = generate_history()

    sales = pd.read_csv("data/sales.csv")
    doses = pd.read_csv("data/doses.csv")
    scale = pd.read_csv("data/scale.csv")

    print(f"saved {len(doses)} days and {len(sales)} sales")
    print(f"next day to simulate: {cafe.next_day}")
    print()
    print(doses.head(3))    # first 3 days
    print()
    print(scale.tail(3))    # last 3 days