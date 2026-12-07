# -*- coding: utf-8 -*-
from odoo import api, models
from odoo.http import request


class Http(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        result = super().session_info()
        company = self.env.company
        if company:
            result['jalali_calendar'] = {
                'enabled': bool(getattr(company, 'jalali_calendar_enabled', True)),
                'digits': getattr(company, 'jalali_calendar_digits', 'persian') or 'persian',
                'show_gregorian': bool(getattr(company, 'jalali_show_gregorian_secondary', True)),
            }
        return result

    @api.model
    def get_frontend_session_info(self):
        result = super().get_frontend_session_info()
        company = self.env.company
        if company:
            result['jalali_calendar'] = {
                'enabled': bool(getattr(company, 'jalali_calendar_enabled', True)),
                'digits': getattr(company, 'jalali_calendar_digits', 'persian') or 'persian',
                'show_gregorian': bool(getattr(company, 'jalali_show_gregorian_secondary', True)),
            }
        return result
