from odoo import fields, models


class GymPlan(models.Model):
    _name = 'gym.plan'
    _description = 'Membership Plan'
    _order = 'sequence, duration_months'

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    duration_months = fields.Integer(string='Duration (months)', required=True, default=1)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
    currency_id = fields.Many2one(related='company_id.currency_id')
    price = fields.Monetary(currency_field='currency_id')
    weekly_class_limit = fields.Integer(
        string='Classes per Week',
        help='How many classes a member on this plan can book each week. 0 means no limit.',
    )
    description = fields.Text(translate=True)
    membership_count = fields.Integer(compute='_compute_membership_count')

    _duration_positive = models.Constraint(
        'CHECK(duration_months > 0)',
        'The plan duration must be at least one month.',
    )
    _price_positive = models.Constraint(
        'CHECK(price >= 0)',
        'The plan price cannot be negative.',
    )
    _limit_positive = models.Constraint(
        'CHECK(weekly_class_limit >= 0)',
        'The weekly class limit cannot be negative.',
    )

    def _compute_membership_count(self):
        counts = dict(self.env['gym.membership']._read_group(
            [('plan_id', 'in', self.ids), ('state', '=', 'active')],
            ['plan_id'], ['__count'],
        ))
        for plan in self:
            plan.membership_count = counts.get(plan, 0)

    def action_view_memberships(self):
        self.ensure_one()
        action = self.env['ir.actions.act_window']._for_xml_id('gym_membership.gym_membership_action')
        action['domain'] = [('plan_id', '=', self.id)]
        action['context'] = {'default_plan_id': self.id, 'search_default_filter_active': 1}
        return action
