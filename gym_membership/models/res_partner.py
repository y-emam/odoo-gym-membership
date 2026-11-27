from odoo import api, fields, models


class ResPartner(models.Model):
    _inherit = 'res.partner'

    gym_membership_ids = fields.One2many('gym.membership', 'partner_id', string='Gym Memberships')
    current_gym_membership_id = fields.Many2one(
        'gym.membership', compute='_compute_current_gym_membership', string='Current Membership',
    )
    is_gym_member = fields.Boolean(
        compute='_compute_current_gym_membership', search='_search_is_gym_member', string='Gym Member',
    )

    @api.depends('gym_membership_ids.state', 'gym_membership_ids.start_date', 'gym_membership_ids.end_date')
    def _compute_current_gym_membership(self):
        today = fields.Date.context_today(self)
        for partner in self:
            current = partner.gym_membership_ids.filtered(lambda m: m.is_valid_on(today))[:1]
            partner.current_gym_membership_id = current
            partner.is_gym_member = bool(current)

    def _search_is_gym_member(self, operator, value):
        if operator not in ('=', '!='):
            return NotImplemented
        today = fields.Date.context_today(self)
        valid_now = [
            ('state', '=', 'active'),
            ('start_date', '<=', today),
            ('end_date', '>=', today),
        ]
        positive = (operator == '=') == bool(value)
        return [('gym_membership_ids', 'any' if positive else 'not any', valid_now)]

    def action_view_gym_memberships(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('gym_membership.gym_membership_action')
        action['domain'] = [('partner_id', '=', self.id)]
        action['context'] = {'default_partner_id': self.id}
        return action
