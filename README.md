# Odoo Gym Membership

An Odoo 19 module for running a small gym: membership plans, member sign-ups and renewals, a weekly class schedule, and class booking with the usual rules (capacity, valid membership, weekly limit per plan).

## What it does

- **Plans**: duration in months, price, and how many classes per week a member can book (0 = no limit).
- **Memberships**: draft → active → expired, plus cancel and renew. The end date is computed from the plan. A member can't have two active memberships that overlap.
- **Renewals**: renewing an active membership creates a draft that starts the day after the current one ends. Renewing an expired one starts today.
- **Classes**: coach, time, location and capacity, in a calendar view. Marking a class done turns everyone who didn't check in into a no-show. Cancelling a class cancels its bookings.
- **Bookings**: checked on save. The membership has to be active on the class date, the class can't be full, the same member can't book the same class twice, and the plan's weekly limit is respected (Monday to Sunday, in the user's timezone).
- **Daily cron**: expires finished memberships and activates renewals that were waiting for them.
- **Contacts**: a "Gym" smart button on the contact form and a "Gym Members" filter.
- **Access rights**: two groups, Front Desk and Manager. Only managers can edit plans or delete records.

## Install

1. Clone this repo and add it to your `addons_path`:
   ```
   ./odoo-bin --addons-path=addons,/path/to/odoo-gym-membership -d mydb -i gym_membership
   ```
2. Add `--with-demo` if you want sample plans, members and a week of classes.

Depends only on `mail` (for the chatter).

## Tests

19 tests cover the end date math, overlaps, renewals, the cron, capacity, double booking, the weekly limit and no-shows.

```
./odoo-bin --addons-path=addons,/path/to/odoo-gym-membership -d testdb -i gym_membership --test-tags /gym_membership --stop-after-init
```

## Structure

```
gym_membership/
├── models/      gym.plan, gym.membership, gym.class, gym.booking, res.partner
├── views/       list, form, search and calendar views, menus
├── security/    groups, access rights, multi-company rules
├── data/        membership sequence, daily cron, demo data
└── tests/
```

## Ideas for later

- Generate an invoice when a membership is activated (`account`)
- Member portal to book classes from the website
- QR check-in at the front desk
