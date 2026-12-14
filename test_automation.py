import automation
from adapters import simulated as adapter

adapter.reset()
adapter.simulate_next_day()      # handover day: the last manual order arrives
automation.run_nightly()         # first night: records the scale reading

stockouts = 0
orders = 0

for night in range(84):          # run the automation for 12 weeks
    result = adapter.simulate_next_day()
    stockouts += result["stockout"]
    summary = automation.run_nightly()
    if summary.startswith("ordered"):
        orders += 1
    if night < 10:               # show the first 10 nights
        print(result["date"], result["date"].strftime("%a"), "|", summary)

print()
print("manual reordering: 3 stockouts")
print(f"automation:        {stockouts} stockouts, {orders} orders, alerts: {automation.alerts}")