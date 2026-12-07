# -*- coding: utf-8 -*-
import logging
from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.http import request
from odoo.tools import SQL
from odoo.tools.safe_eval import safe_eval, datetime
from odoo.addons.advanced_web_domain_widget.models.domain_prepare import (
    compute_domain,
    prepare_domain_v2,
)

_logger = logging.getLogger(__name__)

OPERATION_FIELD_MAP = {
    'read': 'read_right',
    'create': 'create_right',
    'write': 'write_right',
    'unlink': 'delete_right',
}


class BaseModelAccess(models.AbstractModel):
    _inherit = 'base'

    def _access_domain(self, operation: str) -> Domain:
        res = super()._access_domain(operation)

        if self.env.su or self.env.context.get('call_by_advance'):
            return res

        model_name = self._name
        if not model_name or model_name not in self.env:
            return res

        try:
            self.env.cr.execute(
                SQL("SELECT value FROM ir_config_parameter WHERE key = 'uninstall_simplify_access_management'")
            )
            if self.env.cr.fetchone():
                return res

            self.env.cr.execute(
                SQL("SELECT state FROM ir_module_module WHERE name = 'simplify_access_management'")
            )
            mod_state = self.env.cr.fetchone()
            if not mod_state or mod_state[0] != 'installed':
                return res

            # 1. Read-only user enforcement (per company)
            cids = self.env.company.id
            try:
                if request and request.httprequest and request.httprequest.cookies.get('cids'):
                    cids = int(request.httprequest.cookies.get('cids').split('-')[0])
            except Exception:
                pass

            if self.env.user.id and cids and operation != 'read':
                self.env.cr.execute(
                    SQL(
                        """
                        SELECT am.id
                        FROM access_management am
                        JOIN access_management_users_rel_ah amusr ON amusr.access_management_id = am.id
                        WHERE am.active = TRUE
                          AND am.readonly = TRUE
                          AND amusr.user_id = %s
                          AND (
                              am.is_apply_on_without_company = TRUE
                              OR EXISTS (
                                  SELECT 1 FROM access_management_comapnay_rel ac
                                  WHERE ac.access_management_id = am.id AND ac.company_id = %s
                              )
                          )
                        LIMIT 1
                        """,
                        self.env.user.id,
                        cids,
                    )
                )
                if self.env.cr.fetchone():
                    return Domain.FALSE

            # 2. Dynamic domain & model access rules (access.domain.ah)
            self.env.cr.execute(SQL("SELECT id FROM ir_model WHERE model = %s", model_name))
            row = self.env.cr.fetchone()
            model_numeric_id = row[0] if row else False
            if model_numeric_id and isinstance(model_numeric_id, int) and self.env.user.id:
                self.env.cr.execute(
                    SQL(
                        """
                        SELECT dm.id
                        FROM access_domain_ah dm
                        JOIN access_management am ON am.id = dm.access_management_id
                        JOIN access_management_users_rel_ah amusr ON amusr.access_management_id = am.id
                        WHERE dm.model_id = %s
                          AND dm.apply_domain = TRUE
                          AND am.active = TRUE
                          AND amusr.user_id = %s
                        """,
                        model_numeric_id,
                        self.env.user.id,
                    )
                )
                ah_ids = [r[0] for r in self.env.cr.fetchall()]
                if not ah_ids:
                    return res

                access_domain_ah_ids = self.env['access.domain.ah'].sudo().browse(ah_ids)
                access_domain_ah_ids -= access_domain_ah_ids.filtered(
                    lambda x: not x.access_management_id.is_apply_on_without_company
                    and self.env.company.id not in x.access_management_id.company_ids.ids
                )
                if not access_domain_ah_ids:
                    return res

                right_field = OPERATION_FIELD_MAP.get(operation)
                if right_field:
                    access_domain_ah_ids = access_domain_ah_ids.filtered(lambda x: x[right_field])
                if not access_domain_ah_ids:
                    return Domain.FALSE

                domain_list = []
                if model_name == 'res.partner':
                    self.env.cr.execute(SQL("SELECT partner_id FROM res_users WHERE partner_id IS NOT NULL"))
                    partner_ids = [r[0] for r in self.env.cr.fetchall()]
                    if partner_ids:
                        domain_list = ['|', ('id', 'in', partner_ids)]

                length = len(access_domain_ah_ids)
                for access in access_domain_ah_ids:
                    clean_domain_str = (access.domain or '[]').replace('.to_utc()', '')
                    dom = safe_eval(
                        clean_domain_str,
                        {
                            'datetime': datetime,
                            'relativedelta': relativedelta,
                            'context_today': lambda: fields.Date.context_today(self),
                        },
                    )
                    if not dom and isinstance(dom, list):
                        if length > 1:
                            domain_list.insert(0, '|')
                        domain_list += [('id', '!=', False)]
                        length -= 1
                    elif dom:
                        for dom_tuple in dom:
                            if isinstance(dom_tuple, tuple):
                                compute_domain(dom_tuple, model_name)
                                if dom_tuple[1] == 'date_filter':
                                    domain_list += prepare_domain_v2(dom_tuple)
                                else:
                                    domain_list.append(dom_tuple)
                            else:
                                domain_list.append(dom_tuple)
                        if length > 1:
                            domain_list.insert(0, '|')
                            length -= 1

                if domain_list:
                    return Domain(domain_list)

        except Exception as e:
            _logger.debug("simplify_access_management _access_domain error on %s: %s", model_name, e)

        return res
