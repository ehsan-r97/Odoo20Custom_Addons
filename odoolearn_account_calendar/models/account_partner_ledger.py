from odoo import api, models
from odoo.tools import SQL


class AccountPartnerLedgerReportHandler(models.AbstractModel):
    _inherit = "account.partner.ledger.report.handler"

    @api.model
    def _get_subformulas_rules(self):
        rules = super()._get_subformulas_rules()
        rules["accounting_date"] = {
            "to_sql": lambda _query: SQL("account_move_line.date"),
            "field": "date",
        }
        return rules
