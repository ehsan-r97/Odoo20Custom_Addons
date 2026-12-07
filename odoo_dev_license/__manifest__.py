# -*- coding: utf-8 -*-
# Copyright (C) 2026-Today: Odoo Community Iran (https://odoo-community.ir/)
# License: LGPL-3 (http://www.gnu.org/licenses/lgpl-3.0.html)
{
    'name': "Odoo Developer License | Odoo Community Iran",
    'summary': "Odoo Developer License",
    'description': """
Odoo Developer License
is intended for development, testing,
and educational environments.
 It is not a replacement for a valid Odoo Enterprise subscription in production environments.
Distributed by Odoo Community Iran (https://odoo-community.ir/)
Original author: Odoo Community Iran - (https://odoo-community.ir/)
* Website: https://odoo-community.ir/
    """,
    'author': "Odoo Community Iran",
    'website': "https://odoo-community.ir/",
    'category': 'Technical',
    'version': '1.0.0',
    'license': 'LGPL-3',
    'depends': ['base', 'mail', 'web_enterprise'],
    'data': [
        'data/update_notification.xml',
        'data/service_cron.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'odoo_dev_license/static/src/webclient/**/*.xml',
        ],
    },
    'images': ['static/description/icon.png', 'static/description/theme_screenshot.png'],
    'installable': True,
    'application': False,
    'auto_install': False,
}
