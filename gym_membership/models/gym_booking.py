from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class GymBooking(models.Model):
    _name = 'gym.booking'
    _description = 'Class Booking'
    _order = 'class_start desc, id desc'
    _rec_name = 'partner_id'

    class_id = fields.Many2one('gym.class', required=True, ondelete='cascade', index=True)
    membership_id = fields.Many2one(
        'gym.membership', required=True, ondelete='restrict', index=True,
        domain="[('state', '=', 'active')]",
    )
    partner_id = fields.Many2one(related='membership_id.partner_id', store=True, string='Member')
    class_start = fields.Datetime(related='class_id.start_datetime', store=True, string='Class Start')
    state = fields.Selection([
        ('booked', 'Booked'),
        ('attended', 'Attended'),
        ('no_show', 'No Show'),
        ('cancelled', 'Cancelled'),
    ], default='booked', required=True)

    @api.constrains('class_id', 'membership_id', 'state')
    def _check_booking(self):
        for booking in self.filtered(lambda b: b.state != 'cancelled'):
            gym_class = booking.class_id
            membership = booking.membership_id

            if gym_class.state == 'cancelled':
                raise ValidationError(self.env._('You cannot book a cancelled class.'))

            class_date = fields.Datetime.context_timestamp(self, gym_class.start_datetime).date()
            if not membership.is_valid_on(class_date):
                raise ValidationError(self.env._(
                    "%(member)s's membership doesn't cover %(date)s.",
                    member=membership.partner_id.display_name, date=class_date,
                ))

            if gym_class.seats_taken > gym_class.capacity:
                raise ValidationError(self.env._('%(cls)s is full.', cls=gym_class.name))

            same_class = self.search_count([
                ('id', '!=', booking.id),
                ('class_id', '=', gym_class.id),
                ('partner_id', '=', booking.partner_id.id),
                ('state', '!=', 'cancelled'),
            ])
            if same_class:
                raise ValidationError(self.env._(
                    '%(member)s is already booked in this class.',
                    member=booking.partner_id.display_name,
                ))

            limit = membership.plan_id.weekly_class_limit
            if limit:
                week_start, week_end = self._week_bounds(class_date)
                used = self.search_count([
                    ('membership_id', '=', membership.id),
                    ('state', '!=', 'cancelled'),
                    ('class_start', '>=', week_start),
                    ('class_start', '<', week_end),
                ])
                if used > limit:
                    raise ValidationError(self.env._(
                        'The %(plan)s plan allows %(limit)s classes per week.',
                        plan=membership.plan_id.name, limit=limit,
                    ))

    def _week_bounds(self, day):
        # Monday 00:00 to next Monday 00:00 in the user's timezone, returned in UTC
        monday = day - timedelta(days=day.weekday())
        start_local = fields.Datetime.context_timestamp(
            self, fields.Datetime.to_datetime(monday)
        )
        offset = start_local.utcoffset() or timedelta(0)
        start_utc = fields.Datetime.to_datetime(monday) - offset
        return start_utc, start_utc + timedelta(days=7)

    def action_attend(self):
        if any(b.state == 'cancelled' for b in self):
            raise UserError(self.env._('A cancelled booking cannot be marked as attended.'))
        self.write({'state': 'attended'})

    def action_cancel(self):
        if any(b.state in ('attended', 'no_show') for b in self):
            raise UserError(self.env._('This class already happened.'))
        self.write({'state': 'cancelled'})
