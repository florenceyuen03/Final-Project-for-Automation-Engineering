from adapters import simulated as cafe

cafe.reset()
day = cafe.today()
print("last day of history:", day)
print("scale:", cafe.read_scale(), "kg")
print("doses that day:", cafe.get_doses(day))
print("items sold that day:", len(cafe.get_sales(day)))
print()

cafe.simulate_next_day()
print("simulated", cafe.today(), "| doses:", cafe.get_doses(cafe.today()),
      "| scale:", cafe.read_scale(), "kg")

arrival = cafe.place_order(6)
print("ordered 6 bags, arriving", arrival)

for _ in range(2):
    r = cafe.simulate_next_day()
    print(r["date"], "| delivered:", r["delivered_bags"], "| scale:", r["weight_kg"], "kg")

print()
cafe.put_on_shelf(1.8)
print("milk jug on shelf -> scale:", cafe.read_scale(), "kg")
cafe.remove_from_shelf(1.8)
print("history rows:", len(cafe.get_dose_history()))