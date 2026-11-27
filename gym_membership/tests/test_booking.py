from datetime import date, datetime

from odoo.exceptions import ValidationError
from odoo.tests import tagged

from .common import GymCommon


@tagged('post_install', '-at_install')
class TestBooking(GymCommon):

    def test_book_and_count_seats(self):
        membership = self._membership()
        gym_class = self._class(capacity=2)
        self._book(gym_class, membership)
        self.assertEqual(gym_class.seats_taken, 1)
        self.assertEqual(gym_class.seats_available, 1)
        self.assertFalse(gym_class.is_full)

    def test_class_full(self):
        gym_class = self._class(capacity=1)
        self._book(gym_class, self._membership())
        self.assertTrue(gym_class.is_full)
        with self.assertRaises(ValidationError):
            self._book(gym_class, self._membership(partner=self.other_member))

    def test_cancelled_booking_frees_the_seat(self):
        gym_class = self._class(capacity=1)
        booking = self._book(gym_class, self._membership())
        booking.action_cancel()
        self.assertFalse(gym_class.is_full)
        self._book(gym_class, self._membership(partner=self.other_member))

    def test_membership_must_cover_class_date(self):
        membership = self._membership(start=date(2026, 3, 1))
        with self.assertRaises(ValidationError):
            self._book(self._class(start=datetime(2026, 4, 2, 18, 0)), membership)

    def test_draft_membership_cannot_book(self):
        membership = self._membership(activate=False)
        with self.assertRaises(ValidationError):
            self._book(self._class(), membership)

    def test_no_double_booking(self):
        membership = self._membership()
        gym_class = self._class()
        self._book(gym_class, membership)
        with self.assertRaises(ValidationError):
            self._book(gym_class, membership)

    def test_weekly_limit(self):
        # monthly plan allows 2 classes per week (Mon 9 - Sun 15 March 2026)
        membership = self._membership()
        self._book(self._class(start=datetime(2026, 3, 9, 7, 0)), membership)
        self._book(self._class(start=datetime(2026, 3, 11, 7, 0)), membership)
        with self.assertRaises(ValidationError):
            self._book(self._class(start=datetime(2026, 3, 15, 20, 0)), membership)
        # next week starts fresh
        self._book(self._class(start=datetime(2026, 3, 16, 7, 0)), membership)

    def test_unlimited_plan_has_no_weekly_limit(self):
        membership = self._membership(plan=self.unlimited)
        for day in range(9, 14):
            self._book(self._class(start=datetime(2026, 3, day, 7, 0)), membership)
        self.assertEqual(len(membership.booking_ids), 5)

    def test_done_class_marks_no_shows(self):
        gym_class = self._class()
        came = self._book(gym_class, self._membership())
        missed = self._book(gym_class, self._membership(partner=self.other_member))
        came.action_attend()
        gym_class.action_done()
        self.assertEqual(came.state, 'attended')
        self.assertEqual(missed.state, 'no_show')

    def test_cancel_class_cancels_bookings(self):
        gym_class = self._class()
        booking = self._book(gym_class, self._membership())
        gym_class.action_cancel()
        self.assertEqual(booking.state, 'cancelled')
        with self.assertRaises(ValidationError):
            self._book(gym_class, self._membership(partner=self.other_member))
