# Navaja · barber shop booking app

Online booking for a barber shop: pick a service, a day, a barber and a free half hour. The tools were modelled and rendered in Blender.

> Concept project: the shop, the barbers and the data are fictional.

![Preview](docs/preview.jpg)

## What is in it

- **Three step booking** with a day strip and an appointment book per barber
- **Double bookings are impossible:** each half hour is a unique row, written in one transaction
- **Calendar file** generated in the browser after booking
- **Front desk page** with bookings by day and expected takings, off unless `ADMIN_PASSWORD` is set
- Server-side validation and unit tests

## Stack

Python · Flask · SQLite · JavaScript · Blender (Cycles)

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py            # http://localhost:5000
python -m unittest discover -s tests
```

To render the tools again, see `tools/render.py`.
