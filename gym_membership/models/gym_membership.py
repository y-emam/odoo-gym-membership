from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class GymMembership(models.Model):
    _name = 'gym.membership'
    _description = 'Gym Membership'
    _inherit = ['mail.thread']
    _order = 'start_date desc, id desc'

    name = fields.Char(string='Reference', readonly=True, copy=False, default='New')
    partner_id = fields.Many2one('res.partner', string='Member', required=True, tracking=True, index=True)
    plan_id = fields.Many2one('gym.plan', required=True, tracking=True)
    company_id = fields.Many2one(related='plan_id.company_id', store=True)
    currency_id = fields.Many2one(related='plan_id.currency_id')
    price = fields.Monetary(related='plan_id.price', currency_field='currency_id')
    start_date = fields.Date(required=True, default=fields.Date.context_today, tracking=True)
    end_date = fields.Date(compute='_compute_end_date', store=True, readonly=False, tracking=True, copy=False)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ], default='draft', required=True, tracking=True, copy=False)
    days_left = fields.Integer(compute='_compute_days_left')
    booking_ids = fields.One2many('gym.booking', 'membership_id', string='Bookings')
    booking_count = fields.Integer(compute='_compute_booking_count')
    renewed_from_id = fields.Many2one('gym.membership', readonly=True, copy=False)
    note = fields.Text()

    @api.depends('start_date', 'plan_id.duration_months')
    def _compute_end_date(self):
        for membership in self:
            if membership.start_date and membership.plan_id:
                membership.end_date = (
                    membership.start_date
                    + relativedelta(months=membership.plan_id.duration_months)
                    - relativedelta(days=1)
                )
            else:
                membership.end_date = False

    @api.depends('end_date', 'state')
    def _compute_days_left(self):
        today = fields.Date.context_today(self)
        for membership in self:
            if membership.state == 'active' and membership.end_date:
                membership.days_left = max((membership.end_date - today).days, 0)
            else:
                membership.days_left = 0

    @api.depends('booking_ids')
    def _compute_booking_count(self):
        for membership in self:
            membership.booking_count = len(membership.booking_ids)

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for membership in self:
            if membership.end_date and membership.end_date < membership.start_date:
                raise ValidationError(self.env._('The end date cannot be before the start date.'))

    @api.constrains('partner_id', 'start_date', 'end_date', 'state')
    def _check_overlap(self):
        for membership in self.filtered(lambda m: m.state == 'active'):
            overlapping = self.search_count([
                ('id', '!=', membership.id),
                ('partner_id', '=', membership.partner_id.id),
                ('state', '=', 'active'),
                ('start_date', '<=', membership.end_date),
                ('end_date', '>=', membership.start_date),
            ])
            if overlapping:
                raise ValidationError(self.env._(
                    '%(member)s already has an active membership in this period.',
                    member=membership.partner_id.display_name,
                ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('gym.membership') or 'New'
        return super().create(vals_list)

    def is_valid_on(self, date):
        self.ensure_one()
        return self.state == 'active' and self.start_date <= date <= self.end_date

    def action_activate(self):
        for membership in self:
            if membership.state != 'draft':
                raise UserError(self.env._('Only draft memberships can be activated.'))
            if membership.end_date < fields.Date.context_today(self):
                raise UserError(self.env._('This membership has already ended, change the start date first.'))
        self.write({'state': 'active'})

    def action_cancel(self):
        if any(m.state == 'expired' for m in self):
            raise UserError(self.env._('Expired memberships cannot be cancelled.'))
        self.write({'state': 'cancelled'})
        upcoming = self.booking_ids.filtered(
            lambda b: b.state == 'booked' and b.class_id.start_datetime >= fields.Datetime.now()
        )
        upcoming.write({'state': 'cancelled'})

    def action_reset_to_draft(self):
        self.filtered(lambda m: m.state == 'cancelled').write({'state': 'draft'})

    def action_renew(self):
        self.ensure_one()
        if self.state not in ('active', 'expired'):
            raise UserError(self.env._('Only active or expired memberships can be renewed.'))
        today = fields.Date.context_today(self)
        start = max(self.end_date + relativedelta(days=1), today)
        renewal = self.copy({
            'start_date': start,
            'renewed_from_id': self.id,
            'note': False,
        })
        if self.state == 'expired':
            renewal.action_activate()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'gym.membership',
            'res_id': renewal.id,
            'view_mode': 'form',
        }

    def action_view_bookings(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('gym_membership.gym_booking_action')
        action['domain'] = [('membership_id', '=', self.id)]
        action['context'] = {'default_membership_id': self.id}
        return action

    @api.model
    def _cron_expire_memberships(self):
        today = fields.Date.context_today(self)
        finished = self.search([('state', '=', 'active'), ('end_date', '<', today)])
        finished.write({'state': 'expired'})
        # a renewal that was waiting for the old membership to end can start now
        waiting = self.search([
            ('state', '=', 'draft'),
            ('renewed_from_id', 'in', finished.ids),
            ('start_date', '<=', today),
        ])
        for renewal in waiting:
            renewal.action_activate()
        return finished
