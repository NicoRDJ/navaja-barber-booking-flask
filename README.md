# Navaja · booking app

Appointment book for a fictional barber shop.

> Concept project: the brand, products and data are fictional.

![Preview](docs/preview.jpg)

## Features

- Double bookings are impossible: each half hour is a unique row written in one transaction
- Server-side validation of dates, hours and input
- Password-protected admin list, off unless ADMIN_PASSWORD is set
- Unit tests

## Stack

Python · Flask · SQLite · JavaScript

## Run it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python app.py            # http://localhost:5000
python -m unittest discover -s tests
```
