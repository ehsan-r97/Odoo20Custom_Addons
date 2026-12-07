# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.
# Copyright (C) 2024-Today: Sina Mohammadi - OdooLearn (https://odoolearn.ir/)
# Author: Sina Mohammadi (سینا محمدی)
# License: LGPL-3 (http://www.gnu.org/licenses/lgpl-3.0.html)

from odoo import models


class Http(models.AbstractModel):
    _inherit = 'ir.http'

    def session_info(self):
        """
        Suppress Enterprise subscription expiration warning in frontend webclient.
        Ensures smooth and clean user experience without countdown warnings.
        """
        result = super().session_info()
        # Suppress enterprise expiration warning banner on home menu and navbar
        result['warning'] = False
        return result
