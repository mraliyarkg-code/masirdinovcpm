
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

PAYMENT_PACKAGES = {
    "pkg_paid_5":      {"stars": 15,   "type": "paid_attempts",     "amount": 5,  "name_ru": "5 попыток",         "name_en": "5 attempts"},
    "pkg_paid_10":     {"stars": 25,   "type": "paid_attempts",     "amount": 10, "name_ru": "10 попыток",        "name_en": "10 attempts"},
    "pkg_paid_40":     {"stars": 50,   "type": "paid_attempts",     "amount": 40, "name_ru": "40 попыток",        "name_en": "40 attempts"},
    "pkg_paid_100":    {"stars": 100,  "type": "paid_attempts",     "amount": 100,"name_ru": "100 попыток",       "name_en": "100 attempts"},
    "pkg_monthly_100": {"stars": 150,  "type": "monthly_limit_100", "amount": 0,  "name_ru": "Подписка 100 штук за месяц",  "name_en": "100 Clones / Month"},
    "pkg_monthly_200": {"stars": 200,  "type": "monthly_limit_200", "amount": 0,  "name_ru": "Подписка 200 штук за месяц",  "name_en": "200 Clones / Month"},
    "pkg_monthly_inf": {"stars": 500,  "type": "monthly_unlimited", "amount": 0,  "name_ru": "Месячный безлимит", "name_en": "Monthly Unlimited"},
    "pkg_lifetime_inf":{"stars": 1000, "type": "lifetime_unlimited","amount": 0,  "name_ru": "Вечный безлимит",   "name_en": "Lifetime Unlimited"},
}
