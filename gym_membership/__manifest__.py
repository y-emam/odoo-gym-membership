{
    'name': 'Gym Membership',
    'version': '19.0.1.0.0',
    'category': 'Services',
    'summary': 'Membership plans, renewals and class booking for gyms',
    'description': """
Manage a gym inside Odoo:
- membership plans with duration, price and a weekly class limit
- memberships per member with activation, cancellation and renewal
- classes with coach, schedule and capacity
- bookings that check the membership, the class capacity and the weekly limit
- a daily job that expires finished memberships
""",
    'author': 'Yasser Emam',
    'website': 'https://github.com/y-emam/odoo-gym-membership',
    'license': 'LGPL-3',
    'depends': ['mail'],
    'data': [
        'security/gym_security.xml',
        'security/ir.model.access.csv',
        'data/gym_data.xml',
        'views/gym_plan_views.xml',
        'views/gym_membership_views.xml',
        'views/gym_class_views.xml',
        'views/gym_booking_views.xml',
        'views/res_partner_views.xml',
        'views/gym_menus.xml',
    ],
    'demo': [
        'data/gym_demo.xml',
    ],
    'application': True,
    'installable': True,
}
