# demo.py
# a step-by-step live demo: press Enter to move to the next scene

import automation
from adapters import simulated as adapter


def pause(title):
    input(f"\n--- press Enter: {title} ---")


def night(busy=1.0):
    # one business day in the cafe, then the automation runs at closing
    result = adapter.simulate_next_day(busy=busy)
    summary = automation.run_nightly()
    day = result["date"]
    print(f"{day} {day.strftime('%a')} | scale {result['weight_kg']:5.1f} kg | "
          f"status {automation.state['status']:8} | {summary}")
    return result


# setup: 12 weeks of history, then the automation takes over
adapter.reset()
adapter.simulate_next_day()
automation.run_nightly()

pause("scene 1, a normal week")
for _ in range(3):
    night()

pause("scene 2, Friday before a busy weekend")
night()

pause("scene 3, the delivery arrives (nobody logs it)")
night(busy=1.4)
night(busy=1.4)

pause("scene 4, a barista leaves a milk jug on the coffee shelf")
adapter.put_on_shelf(1.8)
night()
night()

pause("scene 5, the manager removes the jug and resolves the hold")
adapter.remove_from_shelf(1.8)
automation.resolve_hold()
for _ in range(3):
    night()

pause("scene 6, the result: 12 weeks with the automation")
stockouts = 0
for _ in range(84):
    result = adapter.simulate_next_day()
    stockouts += result["stockout"]
    automation.run_nightly()
print(f"manual reordering: 3 stockouts")
print(f"automation:        {stockouts} stockouts")
