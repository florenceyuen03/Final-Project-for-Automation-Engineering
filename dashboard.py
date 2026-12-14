# dashboard.py
# a simple web page for the live demo: shows what the manager would see,
# and has buttons that act out the demo scenes
# run it with:  python3 dashboard.py

from datetime import timedelta

from flask import Flask, redirect, render_template

import automation
from adapters import simulated as adapter

app = Flask(__name__)

#log of what the automation did per night
nights = []
#is the demo milk jug on the shelf
jug_on_shelf = False


def run_night(busy=1.0):
    # one business day in the cafe, then the automation runs at closing
    result = adapter.simulate_next_day(busy=busy)
    summary = automation.run_nightly()
    nights.append({
        "date": result["date"].strftime("%a %b %d"),
        "weight": result["weight_kg"],
        "status": automation.state["status"],
        "summary": summary,
        "stockout": result["stockout"],
    })


def start_over():
    # regenerate the history and give the automation a fresh memory
    global jug_on_shelf
    adapter.reset()
    #handover day: last manual order arrives
    adapter.simulate_next_day()
    automation.state.update({
        "status": automation.stocked,
        "last_weight": None,
        "pending_bags": 0,
        "expected_delivery": None,
    })
    automation.alerts.clear()
    nights.clear()
    jug_on_shelf = False
    #first night, records the scale reading
    automation.run_nightly()


@app.route("/")
def home():
    weight = adapter.read_scale()
    today = adapter.today()

    # forecast for the next 3 days, one weekday model each
    history = automation.usage_history()
    forecast = []
    for i in range(1, 4):
        day = today + timedelta(days=i)
        kg = automation.predict_day(history, day)
        forecast.append({"day": day.strftime("%a"), "kg": kg})

    return render_template(
        "dashboard.html",
        today=today.strftime("%A, %B %d"),
        weight=weight,
        beans=automation.beans_on_shelf(weight),
        state=automation.state,
        forecast=forecast,
        alerts=list(reversed(automation.alerts)),
        nights=list(reversed(nights[-10:])),
        jug_on_shelf=jug_on_shelf,
    )


# buttons!

@app.post("/next-day")
def next_day():
    run_night()
    return redirect("/")


@app.post("/busy-day")
def busy_day():
    run_night(busy=1.5)
    return redirect("/")


@app.post("/milk-jug")
def milk_jug():
    global jug_on_shelf
    if jug_on_shelf:
        adapter.remove_from_shelf(1.8)
    else:
        adapter.put_on_shelf(1.8)
    jug_on_shelf = not jug_on_shelf
    return redirect("/")


@app.post("/resolve-hold")
def resolve_hold():
    automation.resolve_hold()
    return redirect("/")


@app.post("/reset")
def reset():
    start_over()
    return redirect("/")


if __name__ == "__main__":
    start_over()
    app.run(port=5001, debug=False)
