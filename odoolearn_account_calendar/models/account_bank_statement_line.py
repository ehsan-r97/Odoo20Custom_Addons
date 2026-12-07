from odoo import api, fields, models


class AccountBankStatementLine(models.Model):
    _inherit = "account.bank.statement.line"

    @api.model
    def default_get(self, fields_list):
        """Default manual bank transactions to the user's current date."""
        defaults = super().default_get(fields_list)
        if "date" in fields_list and not self.env.context.get("default_date"):
            defaults["date"] = fields.Date.context_today(self)
        return defaults
