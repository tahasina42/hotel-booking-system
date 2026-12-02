import os
import tempfile
import unittest
from datetime import date, timedelta
from app import create_app
from app.db import get_db
from app.services import validate_dates, BookingError, create_booking, available_quantity

class BookingServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(delete=False)
        self.tmp.close()
        self.app = create_app({
            "TESTING": True,
            "DATABASE": self.tmp.name,
            "SECRET_KEY": "test-secret"
        })
        self.ctx = self.app.app_context()
        self.ctx.push()
        self.db = get_db()
        self.user_id = self.db.execute("SELECT id FROM users WHERE role='customer'").fetchone()
        if self.user_id is None:
            cur = self.db.execute(
                "INSERT INTO users(name,email,password_hash,role) VALUES('Test','test@example.com','x','customer')"
            )
            self.db.commit()
            self.user_id = cur.lastrowid
        else:
            self.user_id = self.user_id["id"]
        self.room_id = self.db.execute("SELECT id FROM rooms LIMIT 1").fetchone()["id"]

    def tearDown(self):
        self.ctx.pop()
        os.unlink(self.tmp.name)

    def test_valid_dates_return_number_of_nights(self):
        start = (date.today() + timedelta(days=5)).isoformat()
        end = (date.today() + timedelta(days=8)).isoformat()
        days, guests = validate_dates(start, end, "2")
        self.assertEqual(days, 3)
        self.assertEqual(guests, 2)

    def test_checkout_must_be_after_checkin(self):
        start = (date.today() + timedelta(days=5)).isoformat()
        with self.assertRaises(BookingError):
            validate_dates(start, start, "1")

    def test_past_checkin_is_rejected(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        with self.assertRaises(BookingError):
            validate_dates(yesterday, tomorrow, "1")

    def test_booking_is_created_with_calculated_total(self):
        start = (date.today() + timedelta(days=10)).isoformat()
        end = (date.today() + timedelta(days=12)).isoformat()
        ref = create_booking(self.user_id, self.room_id, start, end, 1)
        booking = self.db.execute("SELECT * FROM bookings WHERE reference=?", (ref,)).fetchone()
        room = self.db.execute("SELECT price_per_night FROM rooms WHERE id=?", (self.room_id,)).fetchone()
        self.assertIsNotNone(booking)
        self.assertEqual(booking["total_price"], room["price_per_night"] * 2)

if __name__ == "__main__":
    unittest.main()
