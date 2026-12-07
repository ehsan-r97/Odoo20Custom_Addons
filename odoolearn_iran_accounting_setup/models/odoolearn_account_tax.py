# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

import logging
from odoo import models

_logger = logging.getLogger(__name__)


class AccountTax(models.Model):
    _inherit = 'account.tax'

    def _load_records_write(self, values):
        """Ensure repartition lines are replaced cleanly on chart template updates to avoid duplication."""
        if any(f in values for f in ('repartition_line_ids', 'invoice_repartition_line_ids', 'refund_repartition_line_ids')):
            for tax in self:
                # Only attempt to clean up unlinked repartition lines if tax has no move lines posted
                try:
                    if tax.repartition_line_ids:
                        # Check if any repartition line is used in account moves
                        has_moves = False
                        if 'account.move.line' in self.env:
                            has_moves = bool(self.env['account.move.line'].sudo().search_count([
                                ('tax_repartition_line_id', 'in', tax.repartition_line_ids.ids)
                            ], limit=1))
                        if not has_moves:
                            tax.repartition_line_ids.unlink()
                except Exception as e:
                    _logger.warning("Could not unlink existing tax repartition lines before reload: %s", e)
        super()._load_records_write(values)
