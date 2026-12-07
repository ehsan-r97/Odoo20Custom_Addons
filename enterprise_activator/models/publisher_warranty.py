# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# Copyright (C) 2024-Today: Sina Mohammadi - OdooLearn (https://odoolearn.ir/)
# Author: Sina Mohammadi (سینا محمدی)
# License: LGPL-3 (http://www.gnu.org/licenses/lgpl-3.0.html)

from datetime import datetime, timedelta
import logging

from odoo.models import AbstractModel

_logger = logging.getLogger(__name__)


def get_future_expiration_date(years=10):
    """Return a datetime string `years` years in the future formatted for Odoo."""
    future_date = datetime.now() + timedelta(days=years * 365)
    return future_date.strftime('%Y-%m-%d %H:%M:%S')


class PublisherWarrantyContract(AbstractModel):
    _inherit = "publisher_warranty.contract"

    def _get_message(self):
        """
        Prevent sending detailed database and server metrics to Odoo publisher servers.
        Returns a minimal empty dictionary.
        """
        return {}

    def _get_sys_logs(self):
        """
        Mock the communication with Odoo's publisher warranty server.
        Bypasses slow external HTTP requests (30s timeout) and guarantees
        instant, offline-compatible Enterprise activation.
        """
        expiration_date = get_future_expiration_date(10)
        return {
            'messages': [],
            'enterprise_info': {
                'expiration_date': expiration_date,
                'expiration_reason': 'registered',
                'enterprise_code': 'ODOOLEARN-20-ENTERPRISE-UNLIMITED',
                'database_already_linked_subscription_url': False,
                'database_already_linked_email': False,
                'database_already_linked_send_mail_url': False,
            }
        }

    def update_notification(self, cron_mode=True):
        """
        Set permanent database expiration parameters for Odoo 20.
        Compatible with Odoo 20's new ir.config_parameter methods (set_str)
        while maintaining fallback compatibility.
        """
        expiration_date = get_future_expiration_date(10)
        expiration_reason = 'registered'
        enterprise_code = 'ODOOLEARN-20-ENTERPRISE-UNLIMITED'

        try:
            ICP = self.env['ir.config_parameter'].sudo()
            # Odoo 20 deprecated set_param in favor of set_str
            set_func = getattr(ICP, 'set_str', getattr(ICP, 'set_param', None))
            if set_func:
                set_func('database.expiration_date', str(expiration_date))
                set_func('database.expiration_reason', str(expiration_reason))
                set_func('database.enterprise_code', str(enterprise_code))
                set_func('database.already_linked_subscription_url', '')
                set_func('database.already_linked_email', '')
                set_func('database.already_linked_send_mail_url', '')

            _logger.info(
                "OdooLearn Enterprise Activator [Odoo 20]: Activated successfully until %s (Code: %s)",
                expiration_date,
                enterprise_code,
            )
        except Exception:
            _logger.exception("OdooLearn Enterprise Activator: Exception while setting database parameters")

        return True