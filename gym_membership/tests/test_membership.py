from datetime import date

from freezegun import freeze_time

from odoo.exceptions import UserError, ValidationError
from odoo.tests import tagged

from .common import GymCommon


@tagged('post_install', '-at_install')
class TestMembership(GymCommon):

    def test_reference_and_end_date(self):
        membership = self._membership(start=date(2026, 1, 31), activate=False)
        self.assertTrue(membership.name.startswith('MEM/'))
        # one month from Jan 31 lands on Feb 28, minus one day
        self.assertEqual(membership.end_date, date(2026, 2, 27))

        yearly = self._membership(partner=self.other_member, plan=self.unlimited,
                                  start=date(2026, 1, 1), activate=False)
        self.assertEqual(yearly.end_date, date(2026, 12, 31))

    @freeze_time('2026-03-05')
    def test_activate(self):
        membership = self._membership(activate=False)
        membership.action_activate()
        self.assertEqual(membership.state, 'active')
        self.assertEqual(membership.days_left, 26)
        with self.assertRaises(UserError):
            membership.action_activate()

    @freeze_time('2026-05-01')
    def test_cannot_activate_finished_membership(self):
        membership = self._membership(start=date(2026, 1, 1), activate=False)
        with self.assertRaises(UserError):
            membership.action_activate()

    def test_no_overlapping_active_memberships(self):
        self._membership(start=date(2026, 3, 1))
        with self.assertRaises(ValidationError):
            self._membership(start=date(2026, 3, 15))
        # a different member is fine, and so is a draft for the same member
        self._membership(partner=self.other_member, start=date(2026, 3, 15))
        self._membership(start=date(2026, 3, 15), activate=False)

    @freeze_time('2026-03-20')
    def test_renew_active_membership_starts_after_current_one(self):
        membership = self._membership(start=date(2026, 3, 1))
        action = membership.action_renew()
        renewal = self.env['gym.membership'].browse(action['res_id'])
        self.assertEqual(renewal.start_date, date(2026, 4, 1))
        self.assertEqual(renewal.end_date, date(2026, 4, 30))
        self.assertEqual(renewal.state, 'draft')
        self.assertEqual(renewal.renewed_from_id, membership)

    @freeze_time('2026-06-10')
    def test_renew_expired_membership_starts_today(self):
        membership = self._membership(start=date(2026, 3, 1))
        membership.state = 'expired'
        action = membership.action_renew()
        renewal = self.env['gym.membership'].browse(action['res_id'])
        self.assertEqual(renewal.start_date, date(2026, 6, 10))
        self.assertEqual(renewal.state, 'active')

    def test_cron_expires_and_starts_renewal(self):
        membership = self._membership(start=date(2026, 3, 1))
        still_running = self._membership(partner=self.other_member, plan=self.unlimited, start=date(2026, 3, 1))
        with freeze_time('2026-03-20'):
            renewal = self.env['gym.membership'].browse(membership.action_renew()['res_id'])
        with freeze_time('2026-04-01'):
            self.env['gym.membership']._cron_expire_memberships()
        self.assertEqual(membership.state, 'expired')
        self.assertEqual(renewal.state, 'active')
        self.assertEqual(still_running.state, 'active')

    @freeze_time('2026-03-09')
    def test_cancel_drops_upcoming_bookings_only(self):
        membership = self._membership(plan=self.unlimited, start=date(2026, 3, 1))
        past = self._book(self._class(start='2026-03-02 18:00:00'), membership)
        past.action_attend()
        upcoming = self._book(self._class(start='2026-03-12 18:00:00'), membership)
        membership.action_cancel()
        self.assertEqual(membership.state, 'cancelled')
        self.assertEqual(past.state, 'attended')
        self.assertEqual(upcoming.state, 'cancelled')

    @freeze_time('2026-03-09')
    def test_partner_is_gym_member(self):
        self._membership(start=date(2026, 3, 1))
        self.assertTrue(self.member.is_gym_member)
        self.assertFalse(self.other_member.is_gym_member)
        members = self.env['res.partner'].search([('is_gym_member', '=', True)])
        self.assertIn(self.member, members)
        self.assertNotIn(self.other_member, members)
        non_members = self.env['res.partner'].search([('is_gym_member', '=', False)])
        self.assertIn(self.other_member, non_members)
        self.assertNotIn(self.member, non_members)
