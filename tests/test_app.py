import os
import sys
import tempfile
import unittest
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app, first_open_day  # noqa: E402

NOW = lambda: datetime(2027, 3, 1, 8, 0)  # a Monday
BOOKING = {"barber": "camila", "service": "full", "start": "10:00", "date": "2027-03-02", "name": "Test Client", "phone": "3000000000"}


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = create_app(os.path.join(self.tmp.name, "t.db"), now=NOW).test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def book(self, **changes):
        return self.client.post("/api/bookings", json={**BOOKING, **changes})

    def test_long_service_takes_two_slots(self):
        self.assertEqual(self.book().status_code, 201)
        busy = self.client.get("/api/day?date=2027-03-02").get_json()["busy"]
        self.assertEqual(sorted(busy["camila"]), ["10:00", "10:30"])

    def test_overlap_is_rejected_and_leaves_nothing_behind(self):
        self.book(start="10:30", service="cut")
        self.assertEqual(self.book().status_code, 409)
        busy = self.client.get("/api/day?date=2027-03-02").get_json()["busy"]
        self.assertEqual(busy["camila"], ["10:30"])

    def test_invalid_requests(self):
        for changes in ({"date": "2027-03-07"}, {"date": "2027-02-01"}, {"start": "18:30"}, {"name": ""}, {"phone": "1"}, {"barber": "x"}):
            self.assertEqual(self.book(**changes).status_code, 400, changes)

    def test_opens_on_the_next_working_day(self):
        self.assertEqual(first_open_day(datetime(2027, 3, 7, 10, 0)).isoformat(), "2027-03-08")  # Sunday
        self.assertEqual(first_open_day(datetime(2027, 3, 6, 19, 0)).isoformat(), "2027-03-08")  # Saturday night
        self.assertEqual(first_open_day(datetime(2027, 3, 1, 8, 0)).isoformat(), "2027-03-01")

    def test_admin_is_off_without_password(self):
        os.environ.pop("ADMIN_PASSWORD", None)
        self.assertEqual(self.client.get("/admin").status_code, 404)

    def test_admin_requires_the_password(self):
        os.environ["ADMIN_PASSWORD"] = "test-only-value"
        try:
            self.assertEqual(self.client.get("/admin").status_code, 401)
            self.assertEqual(self.client.get("/admin", auth=("admin", "test-only-value")).status_code, 200)
        finally:
            os.environ.pop("ADMIN_PASSWORD")


if __name__ == "__main__":
    unittest.main()
