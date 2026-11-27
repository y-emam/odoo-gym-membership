from datetime import date, datetime

from odoo.tests.common import TransactionCase


class GymCommon(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tz='UTC'))
        cls.member = cls.env['res.partner'].create({'name': 'Omar Test'})
        cls.other_member = cls.env['res.partner'].create({'name': 'Sara Test'})
        cls.monthly = cls.env['gym.plan'].create({
            'name': 'Monthly',
            'duration_months': 1,
            'price': 40,
            'weekly_class_limit': 2,
        })
        cls.unlimited = cls.env['gym.plan'].create({
            'name': 'Unlimited',
            'duration_months': 12,
            'price': 360,
        })

    def _membership(self, partner=None, plan=None, start=date(2026, 3, 1), activate=True):
        membership = self.env['gym.membership'].create({
            'partner_id': (partner or self.member).id,
            'plan_id': (plan or self.monthly).id,
            'start_date': start,
        })
        if activate:
            membership.state = 'active'
        return membership

    def _class(self, start=datetime(2026, 3, 10, 18, 0), capacity=10, name='HIIT'):
        return self.env['gym.class'].create({
            'name': name,
            'start_datetime': start,
            'capacity': capacity,
        })

    def _book(self, gym_class, membership):
        return self.env['gym.booking'].create({
            'class_id': gym_class.id,
            'membership_id': membership.id,
        })
