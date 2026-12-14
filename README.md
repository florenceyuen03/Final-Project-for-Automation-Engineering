# Automated Espresso Bean Reordering

Final project for Automation Engineering.

This project automates espresso bean reordering for a café. Every night at closing, it uses a shelf scale, the grinder's dose count, and POS sales to see how much coffee is left, forecasts how much the café will need, and orders beans when needed.

**Result:** in a 12-week simulation, manual reordering ran out of beans 3 times. The automation ran out 0 times.

## How to run
pip3 install -r requirements.txt
python3 dashboard.py
python3 test_automation.py

## Notes
- The data is simulated. Many POS systems and grinders don't have open APIs, so `simulator.py` generates realistic CSV data instead.
- The automation only talks to `adapters/simulated.py`, so it could connect to real equipment by writing a new adapter, without changing `automation.py`.
