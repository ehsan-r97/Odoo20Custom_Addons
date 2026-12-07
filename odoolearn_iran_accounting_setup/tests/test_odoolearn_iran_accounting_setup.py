# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError
from odoo import Command


@tagged('post_install', '-at_install')
class TestOdooLearnIranAccountingSetup(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        iran_country = cls.env.ref('base.ir', raise_if_not_found=False) or cls.env['res.country'].search([('code', '=', 'IR')], limit=1)
        cls.company_iran = cls.env['res.company'].create({
            'name': 'شرکت نمونه پارس (تست اودولرن)',
            'country_id': iran_country.id if iran_country else False,
        })
        cls.company_foreign = cls.env['res.company'].create({
            'name': 'Foreign Branch Test Co.',
        })

        # Test users
        cls.accountant_user = cls.env['res.users'].create({
            'name': 'حسابدار تستی اودولرن',
            'login': 'test_odoolearn_accountant',
            'email': 'accountant@odoolearn.ir',
            'group_ids': [(6, 0, [cls.env.ref('account.group_account_manager').id])],
            'company_ids': [(6, 0, [cls.company_iran.id, cls.company_foreign.id])],
            'company_id': cls.company_iran.id,
        })

        cls.portal_user = cls.env['res.users'].create({
            'name': 'کاربر عادی پورتال بدون دسترسی حسابداری',
            'login': 'test_odoolearn_portal_user',
            'email': 'portal@odoolearn.ir',
            'group_ids': [(6, 0, [cls.env.ref('base.group_portal').id])],
            'company_ids': [(6, 0, [cls.company_iran.id])],
            'company_id': cls.company_iran.id,
        })

    def test_01_install_clean_database(self):
        """Test 1: Check that models and reference groups exist and are accessible."""
        tax_group = (
            self.env.ref('odoolearn_iran_accounting_setup.tax_group_vat_ir', raise_if_not_found=False)
            or self.env.ref('iran_accounting_setup.tax_group_vat_ir', raise_if_not_found=False)
        )
        self.assertTrue(tax_group, "Tax group for Iran VAT should exist in the database.")
        self.assertEqual(tax_group.name, 'مالیات بر ارزش افزوده و عوارض')

        payment_term = (
            self.env.ref('odoolearn_iran_accounting_setup.account_payment_term_iran_cash', raise_if_not_found=False)
            or self.env.ref('iran_accounting_setup.account_payment_term_iran_cash', raise_if_not_found=False)
        )
        self.assertTrue(payment_term, "Cash payment term for Iran should exist.")
        self.assertEqual(payment_term.name, 'نقدی')

    def test_02_first_time_setup_execution(self):
        """Test 2: First-time setup wizard run successfully creates CoA, Groups, Taxes, Journals, and logs."""
        wizard = self.env['odoolearn.iran.accounting.setup.wizard'].with_user(self.accountant_user).create({
            'company_id': self.company_iran.id,
            'apply_base_settings': True,
            'apply_coa': True,
            'apply_taxes': True,
            'apply_journals': True,
            'apply_partner_defaults': True,
            'apply_product_defaults': True,
            'apply_inventory_defaults': True,
            'apply_fiscal_positions': True,
            'apply_payment_terms': True,
            'vat_sales_rate': 10.0,
            'vat_purchase_rate': 10.0,
        })

        # Test wizard steps navigation through the preliminary steps to step_preview
        intermediate_steps = [
            'step_diagnosis',
            'step_base_settings',
            'step_chart_of_accounts',
            'step_taxes',
            'step_journals',
            'step_partner_defaults',
            'step_inventory_valuation',
            'step_fiscal_positions',
        ]
        for step in intermediate_steps:
            self.assertEqual(wizard.state, step)
            wizard.action_next_step()

        self.assertEqual(wizard.state, 'step_preview')
        wizard.action_apply_setup()
        self.assertEqual(wizard.state, 'step_finished')

        # Check currency & decimal places
        irr = self.env['res.currency'].search([('name', '=', 'IRR')], limit=1)
        self.assertTrue(irr, "Currency IRR must exist.")
        self.assertEqual(irr.decimal_places, 0, "IRR must have 0 decimal places.")
        self.assertEqual(irr.rounding, 1.0, "IRR must have rounding of 1.0.")
        self.assertEqual(self.company_iran.currency_id, irr, "Company currency must be set to IRR.")

        # Check fiscal country
        self.assertEqual(self.company_iran.country_id.code, 'IR', "Company country must be Iran (IR).")
        if 'account_fiscal_country_id' in self.company_iran._fields:
            self.assertEqual(self.company_iran.account_fiscal_country_id.code, 'IR', "Domestic fiscal country must be IR.")

        # Check solar fiscal year end
        if 'fiscalyear_last_month' in self.company_iran._fields:
            self.assertEqual(str(self.company_iran.fiscalyear_last_month), '3', "Fiscal year last month must be March (3).")
            self.assertEqual(self.company_iran.fiscalyear_last_day, 20, "Fiscal year last day must be 20 (29 Esfand).")

        # Check accounts in company
        accounts = self.env['account.account'].with_company(self.company_iran).search([('company_ids', 'in', [self.company_iran.id])])
        self.assertGreaterEqual(len(accounts), 30, "At least 30 accounts should be created for Iran CoA.")

        # Check account groups in company
        groups = self.env['account.group'].with_company(self.company_iran).search([('company_id', '=', self.company_iran.id)])
        self.assertGreaterEqual(len(groups), 4, "At least 4 account groups should be created for Iran.")

        # Check specific critical accounts
        rec_acc = self.env['account.account'].with_company(self.company_iran).search([
            ('company_ids', 'in', [self.company_iran.id]),
            ('code', '=', '111301')
        ], limit=1)
        self.assertTrue(rec_acc, "Account 111301 (Receivables) must exist.")
        self.assertEqual(rec_acc.account_type, 'asset_receivable')

        pay_acc = self.env['account.account'].with_company(self.company_iran).search([
            ('company_ids', 'in', [self.company_iran.id]),
            ('code', '=', '211001')
        ], limit=1)
        self.assertTrue(pay_acc, "Account 211001 (Payables) must exist.")
        self.assertEqual(pay_acc.account_type, 'liability_payable')

        # Check journals count and specific journals
        journals = self.env['account.journal'].with_company(self.company_iran).search([('company_id', '=', self.company_iran.id)])
        self.assertGreaterEqual(len(journals), 10, "At least 10 journals should be created for Iran setup.")

        cheques_rec = self.env['account.journal'].with_company(self.company_iran).search([
            ('company_id', '=', self.company_iran.id),
            ('code', '=', 'CHQR')
        ], limit=1)
        self.assertTrue(cheques_rec, "Promissory notes receivable journal (CHQR) must exist.")
        self.assertEqual(cheques_rec.type, 'general')
        self.assertTrue(cheques_rec.default_account_id, "CHQR must have default account set.")

        # Check taxes and tax repartition line accounts
        sales_tax = self.env['account.tax'].with_company(self.company_iran).search([
            ('company_id', '=', self.company_iran.id),
            ('type_tax_use', '=', 'sale'),
            ('amount', '=', 10.0)
        ], limit=1)
        self.assertTrue(sales_tax, "Sales VAT 10% tax must exist.")
        vat_payable_acc = self.env['account.account'].with_company(self.company_iran).search([
            ('company_ids', 'in', [self.company_iran.id]),
            ('code', '=', '211101')
        ], limit=1)
        if vat_payable_acc:
            tax_rep = sales_tax.invoice_repartition_line_ids.filtered(lambda l: l.repartition_type == 'tax')
            self.assertTrue(tax_rep.account_id, "Tax repartition line must have account assigned.")
            self.assertEqual(tax_rep.account_id, vat_payable_acc, "Sales VAT must post to 211101.")

        # Check log creation
        logs = self.env['odoolearn.iran.accounting.log'].search([('company_id', '=', self.company_iran.id)])
        self.assertTrue(logs, "An execution log entry should have been created.")
        self.assertEqual(logs[0].state, 'success')

        # Check dashboard diagnostics & inventory status
        dashboard = self.env['odoolearn.iran.accounting.dashboard'].create({'company_id': self.company_iran.id})
        self.assertEqual(dashboard.overall_status, 'fully_configured')
        diag = self.company_iran.get_iran_accounting_diagnostics()
        self.assertEqual(diag['inventory_status'], 'ok', "Inventory valuation status should be ok (green).")
        self.assertEqual(diag['fiscalyear_status'], 'ok', "Fiscal year status should be ok.")
        self.assertEqual(diag['groups_status'], 'ok', "Account groups status should be ok.")
        self.assertIn('ایران', dashboard.dashboard_html)

    def test_03_idempotency_no_duplicates(self):
        """Test 3: Re-running setup wizard multiple times must NOT duplicate any records."""
        options = {
            'apply_base_settings': True,
            'apply_coa': True,
            'apply_taxes': True,
            'apply_journals': True,
            'apply_partner_defaults': True,
            'apply_product_defaults': True,
            'apply_inventory_defaults': True,
            'apply_fiscal_positions': True,
            'apply_payment_terms': True,
        }

        # Run 1
        res1 = self.env['odoolearn.iran.accounting.config'].apply_iran_setup(self.company_iran, options)
        initial_acc_count = len(self.env['account.account'].with_company(self.company_iran).search([('company_ids', 'in', [self.company_iran.id])]))
        initial_tax_count = len(self.env['account.tax'].search([('company_id', '=', self.company_iran.id)]))
        initial_j_count = len(self.env['account.journal'].search([('company_id', '=', self.company_iran.id)]))

        # Run 2
        res2 = self.env['odoolearn.iran.accounting.config'].apply_iran_setup(self.company_iran, options)
        second_acc_count = len(self.env['account.account'].with_company(self.company_iran).search([('company_ids', 'in', [self.company_iran.id])]))
        second_tax_count = len(self.env['account.tax'].search([('company_id', '=', self.company_iran.id)]))
        second_j_count = len(self.env['account.journal'].search([('company_id', '=', self.company_iran.id)]))

        self.assertEqual(initial_acc_count, second_acc_count, "No duplicate accounts should be created on second run.")
        self.assertEqual(initial_tax_count, second_tax_count, "No duplicate taxes should be created on second run.")
        self.assertEqual(initial_j_count, second_j_count, "No duplicate journals should be created on second run.")
        self.assertEqual(res2['accounts_created'], 0, "accounts_created on second run should be 0.")
        self.assertGreater(res2['accounts_reused'], 0, "accounts_reused should be positive on second run.")

    def test_04_existing_accounting_preservation(self):
        """Test 4: Running setup does not break existing company transactions or partners."""
        partner = self.env['res.partner'].create({
            'name': 'مشتری قدیمی دیتابیس',
            'company_id': self.company_iran.id,
        })
        self.assertTrue(partner.id, "Existing partner must exist.")

        self.env['odoolearn.iran.accounting.config'].apply_iran_setup(self.company_iran, {'apply_coa': True, 'apply_partner_defaults': True})

        self.assertTrue(partner.exists(), "Partner must remain completely intact.")
        self.assertTrue(partner.property_account_receivable_id, "Partner default receivable account should now be populated.")

    def test_05_fiscal_positions_tax_mapping(self):
        """Test 5: Verifies that fiscal positions have working automated tax mapping lines."""
        self.env['odoolearn.iran.accounting.config'].apply_iran_setup(self.company_iran, {
            'apply_coa': True,
            'apply_taxes': True,
            'apply_fiscal_positions': True,
        })

        fp_exempt = self.env['account.fiscal.position'].search([
            ('company_id', '=', self.company_iran.id),
            ('name', 'ilike', 'معاف'),
        ], limit=1)
        self.assertTrue(fp_exempt, "Exempt fiscal position must exist.")
        self.assertTrue(fp_exempt.tax_ids, "Exempt fiscal position must have tax mapping lines.")
        self.assertEqual(fp_exempt.tax_ids[0].tax_dest_id.amount, 0.0, "Mapped tax in exempt fiscal position must be 0%.")

    def test_06_access_rights(self):
        """Test 6: Non-accounting users cannot access or run configuration wizard."""
        with self.assertRaises(AccessError):
            self.env['odoolearn.iran.accounting.setup.wizard'].with_user(self.portal_user).create({
                'company_id': self.company_iran.id,
            })
