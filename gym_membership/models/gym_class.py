from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError


class GymClass(models.Model):
    _name = 'gym.class'
    _description = 'Gym Class'
    _inherit = ['mail.thread']
    _order = 'start_datetime'

    name = fields.Char(required=True, tracking=True)
    coach_id = fields.Many2one('res.users', string='Coach', tracking=True, default=lambda self: self.env.user)
    start_datetime = fields.Datetime(string='Start', required=True, tracking=True)
    duration = fields.Float(string='Duration (hours)', default=1.0)
    end_datetime = fields.Datetime(string='End', compute='_compute_end_datetime', store=True)
    capacity = fields.Integer(required=True, default=15)
    location = fields.Char()
    state = fields.Selection([
        ('scheduled', 'Scheduled'),
        ('done', 'Done'),
        ('cancelled', 'Cancelled'),
    ], default='scheduled', required=True, tracking=True)
    booking_ids = fields.One2many('gym.booking', 'class_id', string='Bookings')
    seats_taken = fields.Integer(compute='_compute_seats', store=True)
    seats_available = fields.Integer(compute='_compute_seats', store=True)
    is_full = fields.Boolean(compute='_compute_seats', store=True)

    _capacity_positive = models.Constraint(
        'CHECK(capacity > 0)',
        'A class needs at least one seat.',
    )
    _duration_positive = models.Constraint(
        'CHECK(duration > 0)',
        'The class duration must be positive.',
    )

    @api.depends('start_datetime', 'duration')
    def _compute_end_datetime(self):
        for gym_class in self:
            if gym_class.start_datetime:
                gym_class.end_datetime = gym_class.start_datetime + timedelta(hours=gym_class.duration)
            else:
                gym_class.end_datetime = False

    @api.depends('capacity', 'booking_ids.state')
    def _compute_seats(self):
        for gym_class in self:
            taken = len(gym_class.booking_ids.filtered(lambda b: b.state != 'cancelled'))
            gym_class.seats_taken = taken
            gym_class.seats_available = max(gym_class.capacity - taken, 0)
            gym_class.is_full = taken >= gym_class.capacity

    def action_done(self):
        for gym_class in self:
            if gym_class.state != 'scheduled':
                raise UserError(self.env._('Only scheduled classes can be marked as done.'))
        self.write({'state': 'done'})
        # anyone still "booked" after the class didn't show up
        self.booking_ids.filtered(lambda b: b.state == 'booked').write({'state': 'no_show'})

    def action_cancel(self):
        if any(c.state == 'done' for c in self):
            raise UserError(self.env._('A class that already happened cannot be cancelled.'))
        self.write({'state': 'cancelled'})
        self.booking_ids.filtered(lambda b: b.state == 'booked').write({'state': 'cancelled'})
