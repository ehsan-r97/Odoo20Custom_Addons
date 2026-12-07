from odoo.tests import TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestAccountJournalPersianDashboard(TransactionCase):

    def test_sale_journal_graph_labels_are_jalali(self):
        sale_journal = self.env['account.journal'].with_context(lang='fa_IR').search([('type', '=', 'sale')], limit=1)
        if not sale_journal:
            sale_journal = self.env['account.journal'].with_context(lang='fa_IR').create({
                'name': 'آزمایشی فروش',
                'type': 'sale',
                'code': 'TSALE',
            })

        graph_data = sale_journal._get_sale_purchase_graph_data()
        self.assertTrue(graph_data)
        self.assertIn(sale_journal.id, graph_data)
        data = graph_data[sale_journal.id][0]
        if data.get('type') == 'monthly_total':
            labels = data.get('labels', [])
            self.assertTrue(len(labels) >= 6)
        else:
            values = data.get('values', [])
            self.assertTrue(len(values) >= 6)
            labels = [v['label'] for v in values if isinstance(v, dict) and 'label' in v]
            if labels:
                self.assertIn('سررسید گذشته', labels)
                self.assertIn('این هفته', labels)
                self.assertIn('سررسید نشده', labels)

        # Must not contain Gregorian month names
        gregorian_names = {'اکتبر', 'سپتامبر', 'نوامبر', 'دسامبر', 'ژانویه', 'فوریه', 'مارس', 'آوریل', 'مه', 'ژوئن', 'ژوئیه', 'اوت', 'October', 'September'}
        for lbl in labels:
            words = set(lbl.split())
            intersection = words & gregorian_names
            self.assertFalse(intersection, f"Found Gregorian month in {lbl}: {intersection}")

    def test_bank_journal_graph_data(self):
        bank_journal = self.env['account.journal'].with_context(lang='fa_IR').search([('type', '=', 'bank')], limit=1)
        if not bank_journal:
            bank_journal = self.env['account.journal'].with_context(lang='fa_IR').create({
                'name': 'آزمایشی بانک',
                'type': 'bank',
                'code': 'TBANK',
            })

        graph_data = bank_journal._get_bank_cash_graph_data()
        self.assertTrue(graph_data)
        self.assertIn(bank_journal.id, graph_data)
        data = graph_data[bank_journal.id][0]
        self.assertIn('values', data)
        self.assertTrue(len(data['values']) > 0)

    def test_multi_company_journal_graphs(self):
        """P2-09: Ensure graph calculation handles multiple journals across different companies."""
        company1 = self.env.company
        company1.jalali_calendar_enabled = True

        comp2 = self.env['res.company'].create({
            'name': 'Second Test Company',
            'jalali_calendar_enabled': False,
        })

        j1 = self.env['account.journal'].search([('type', '=', 'sale'), ('company_id', '=', company1.id)], limit=1)
        j2 = self.env['account.journal'].create({
            'name': 'Comp2 Sale Journal',
            'type': 'sale',
            'code': 'C2SJ',
            'company_id': comp2.id,
        })

        journals = j1 | j2
        # Calling on multi-company journals recordset must work seamlessly
        res = journals._get_sale_purchase_graph_data()
        self.assertIn(j1.id, res)
        self.assertIn(j2.id, res)
