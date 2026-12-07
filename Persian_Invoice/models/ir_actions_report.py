# -*- coding: utf-8 -*-
from odoo import models


class IrActionsReport(models.Model):
    _inherit = 'ir.actions.report'

    def _render_qweb_pdf(self, report_ref, res_ids=None, data=None):
        report_sudo = self._get_report(report_ref)
        if report_sudo.report_name and report_sudo.report_name.startswith('Persian_Invoice.'):
            self = self.with_context(persian_paper_res_ids=res_ids or [])
        return super()._render_qweb_pdf(report_ref, res_ids=res_ids, data=data)

    def get_paperformat(self):
        if self.report_name and self.report_name.startswith('Persian_Invoice.') and self.model in ('sale.order', 'account.move'):
            res_ids = self.env.context.get('persian_paper_res_ids') or []
            orientation = None
            if res_ids:
                rec = self.env[self.model].browse(res_ids[0])
                if rec.exists():
                    doc_kind = 'quotation' if self.model == 'sale.order' else 'invoice'
                    cfg = rec._resolve_persian_print_config(doc_kind=doc_kind)
                    orientation = cfg.get('paper_orientation')
            if not orientation:
                profile = self.env.company.persian_default_profile_id
                orientation = profile.paper_orientation if profile else 'Landscape'
            if orientation == 'Portrait':
                pf = self.env.ref('Persian_Invoice.paperformat_A4_portrait', raise_if_not_found=False)
                if pf:
                    return pf
            else:
                pf = self.env.ref('Persian_Invoice.paperformat_A4_landscape', raise_if_not_found=False)
                if pf:
                    return pf
        return super().get_paperformat()
