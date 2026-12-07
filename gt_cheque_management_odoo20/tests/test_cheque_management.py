# -*- coding: utf-8 -*-
from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, TransactionCase, tagged


@tagged('post_install', '-at_install')
class TestChequeManagement(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company_b = cls.env['res.company'].create({'name': 'شرکت دوم تست چک'})

        # ایجاد حساب‌های استاندارد برای شرکت اول
        cls.acc_receivable = cls.env['account.account'].create({
            'name': 'حساب‌های دریافتنی تجاری تست',
            'code': 'TST1101',
            'account_type': 'asset_receivable',
            'reconcile': True,
            'company_ids': [Command.link(cls.company.id)],
        })
        cls.acc_payable = cls.env['account.account'].create({
            'name': 'حساب‌های پرداختنی تجاری تست',
            'code': 'TST2101',
            'account_type': 'liability_payable',
            'reconcile': True,
            'company_ids': [Command.link(cls.company.id)],
        })
        cls.acc_notes_recv = cls.env['account.account'].create({
            'name': 'اسناد دریافتنی نزد صندوق تست',
            'code': 'TST1201',
            'account_type': 'asset_current',
            'company_ids': [Command.link(cls.company.id)],
        })
        cls.acc_notes_collection = cls.env['account.account'].create({
            'name': 'اسناد در جریان وصول نزد بانک تست',
            'code': 'TST1202',
            'account_type': 'asset_current',
            'company_ids': [Command.link(cls.company.id)],
        })
        cls.acc_notes_pay = cls.env['account.account'].create({
            'name': 'اسناد پرداختنی صادره تست',
            'code': 'TST2201',
            'account_type': 'liability_current',
            'company_ids': [Command.link(cls.company.id)],
        })
        cls.acc_bank = cls.env['account.account'].create({
            'name': 'حساب جاری بانک ملت تست',
            'code': 'TST1011',
            'account_type': 'asset_cash',
            'company_ids': [Command.link(cls.company.id)],
        })
        cls.journal = cls.env['account.journal'].create({
            'name': 'دفتر روزنامه چک تست',
            'code': 'CHQT',
            'type': 'general',
            'company_id': cls.company.id,
        })

        # تنظیم حساب‌های پیش‌فرض شرکت اول
        cls.company.write({
            'cheque_debit_inc_account_id': cls.acc_notes_recv.id,
            'cheque_deposite_account_id': cls.acc_notes_collection.id,
            'cheque_bank_account_id': cls.acc_bank.id,
            'cheque_credit_out_account_id': cls.acc_notes_pay.id,
            'cheque_journal_id': cls.journal.id,
        })

        # حساب‌ها و دفتر روزنامه شرکت دوم
        cls.acc_b_recv = cls.env['account.account'].create({
            'name': 'دریافتنی شرکت دوم',
            'code': 'TSTB11',
            'account_type': 'asset_receivable',
            'reconcile': True,
            'company_ids': [Command.link(cls.company_b.id)],
        })
        cls.acc_b_notes = cls.env['account.account'].create({
            'name': 'اسناد دریافتنی صندوق شرکت دوم',
            'code': 'TSTB12',
            'account_type': 'asset_current',
            'company_ids': [Command.link(cls.company_b.id)],
        })
        cls.acc_b_bank = cls.env['account.account'].create({
            'name': 'بانک شرکت دوم',
            'code': 'TSTB10',
            'account_type': 'asset_cash',
            'company_ids': [Command.link(cls.company_b.id)],
        })
        cls.journal_b = cls.env['account.journal'].create({
            'name': 'روزنامه چک شرکت دوم',
            'code': 'CHQB',
            'type': 'general',
            'company_id': cls.company_b.id,
        })
        cls.company_b.write({
            'cheque_debit_inc_account_id': cls.acc_b_notes.id,
            'cheque_bank_account_id': cls.acc_b_bank.id,
            'cheque_journal_id': cls.journal_b.id,
        })

        # طرف‌حساب‌ها
        cls.customer = cls.env['res.partner'].create({
            'name': 'مشتری نمونه تست',
            'property_account_receivable_id': cls.acc_receivable.id,
            'property_account_payable_id': cls.acc_payable.id,
        })
        cls.supplier = cls.env['res.partner'].create({
            'name': 'تامین‌کننده نمونه تست',
            'property_account_receivable_id': cls.acc_receivable.id,
            'property_account_payable_id': cls.acc_payable.id,
        })
        cls.partner_b = cls.env['res.partner'].with_company(cls.company_b).create({
            'name': 'مشتری شرکت دوم',
            'company_id': cls.company_b.id,
            'property_account_receivable_id': cls.acc_b_recv.id,
        })

        # کاربران با سطوح دسترسی مختلف
        group_user = cls.env.ref('base.group_user')
        group_chq_user = cls.env.ref('gt_cheque_management_odoo20.group_cheque_user')
        group_chq_mgr = cls.env.ref('gt_cheque_management_odoo20.group_cheque_manager')

        cls.basic_user = cls.env['res.users'].create({
            'name': 'کاربر عادی بدون دسترسی چک',
            'login': 'test_basic_user',
            'email': 'basic@example.com',
            'company_id': cls.company.id,
            'company_ids': [Command.set([cls.company.id])],
            'group_ids': [Command.set([group_user.id])],
        })
        cls.cheque_user = cls.env['res.users'].create({
            'name': 'کاربر چک شرکت الف',
            'login': 'test_cheque_user',
            'email': 'chquser@example.com',
            'company_id': cls.company.id,
            'company_ids': [Command.set([cls.company.id])],
            'group_ids': [Command.set([group_chq_user.id])],
        })
        cls.cheque_user_2 = cls.env['res.users'].create({
            'name': 'کاربر دوم چک شرکت الف',
            'login': 'test_cheque_user_2',
            'email': 'chquser2@example.com',
            'company_id': cls.company.id,
            'company_ids': [Command.set([cls.company.id])],
            'group_ids': [Command.set([group_chq_user.id])],
        })
        cls.cheque_manager = cls.env['res.users'].create({
            'name': 'مدیر چک شرکت الف',
            'login': 'test_cheque_manager',
            'email': 'chqmgr@example.com',
            'company_id': cls.company.id,
            'company_ids': [Command.set([cls.company.id])],
            'group_ids': [Command.set([group_chq_mgr.id])],
        })
        cls.cheque_user_b = cls.env['res.users'].create({
            'name': 'کاربر چک شرکت ب',
            'login': 'test_cheque_user_b',
            'email': 'chquserb@example.com',
            'company_id': cls.company_b.id,
            'company_ids': [Command.set([cls.company_b.id])],
            'group_ids': [Command.set([group_chq_mgr.id])],
        })

    def _account_balance(self, cheque, account):
        lines = cheque.sudo().move_line_ids.filtered(
            lambda l: l.account_id == account and l.move_id.state == 'posted'
        )
        return sum(lines.mapped('debit')) - sum(lines.mapped('credit'))

    def _assert_all_moves_balanced(self, cheque):
        moves = cheque.sudo().move_line_ids.mapped('move_id')
        for move in moves:
            self.assertEqual(move.state, 'posted', f"Move {move.name} should be posted")
            self.assertAlmostEqual(sum(move.line_ids.mapped('debit')), sum(move.line_ids.mapped('credit')))

    def test_01_views_settings_and_form_onchange(self):
        """بررسی بارگذاری همه نماها، تنظیمات حسابداری شرکت و تغییر نوع چک در فرم"""
        Cheque = self.env['cheque.manage'].with_user(self.cheque_manager)
        views = Cheque.get_views([
            (self.env.ref('gt_cheque_management_odoo20.cheque_manage_tree_views').id, 'list'),
            (self.env.ref('gt_cheque_management_odoo20.cheque_manage_outgoing_tree_views').id, 'list'),
            (self.env.ref('gt_cheque_management_odoo20.cheque_manage_view_form').id, 'form'),
            (self.env.ref('gt_cheque_management_odoo20.view_cheque_manage_search').id, 'search'),
        ])
        self.assertIn('views', views)

        # تست فرم تنظیمات حسابداری در Odoo 20
        settings_form = Form(self.env['res.config.settings'].with_company(self.company))
        settings_form.debit_inc_account = self.acc_notes_recv
        settings_form.deposite_account = self.acc_notes_collection
        settings_form.bank_account_id = self.acc_bank
        settings_form.credit_out_account = self.acc_notes_pay
        settings_form.journal_id = self.journal
        settings = settings_form.save()
        settings.execute()

        param_val = self.env['ir.config_parameter'].sudo().get_int(
            f'gt_cheque_management_odoo20.debit_inc_account_{self.company.id}'
        )
        self.assertEqual(param_val, self.acc_notes_recv.id)

        # تست عدم نشت تنظیمات شرکت الف به شرکت ب
        settings_b = Form(self.env['res.config.settings'].with_company(self.company_b)).save()
        self.assertEqual(settings_b.debit_inc_account, self.acc_b_notes)
        self.assertFalse(settings_b.credit_out_account)

        # تست فرم چک و تغییر نوع چک (incoming -> outgoing -> incoming)
        with Form(Cheque) as f:
            f.cheq_type = 'outgoing'
            self.assertEqual(f.credit_account, self.acc_notes_pay)
            self.assertEqual(f.bank_account, self.acc_bank)
            f.cheq_type = 'incoming'
            self.assertEqual(f.debit_account, self.acc_notes_recv)
            self.assertEqual(f.holding_account, self.acc_notes_collection)
            f.payer = self.customer
            f.cheque_no = '۹۸۷۶۵۴'
            f.sayad_no = '۱۲۳۴-۵۶۷۸-۹۰۱۲-۳۴۵۶'
            f.amount = 5000000
        cheque = f.save()
        self.assertEqual(cheque.cheque_no, '987654')
        self.assertEqual(cheque.sayad_no, '1234567890123456')
        self.assertTrue(cheque.seq_no.startswith('CHQ-IN/'))

        # تست باز کردن و ذخیره فرم توسط کاربر چک (بدون دسترسی حسابداری کامل)
        with Form(self.env['cheque.manage'].with_user(self.cheque_user)) as uf:
            uf.payer = self.customer
            uf.cheque_no = '۹۸۷۶۵۵'
            uf.amount = 150000
        u_cheque = uf.save()
        self.assertEqual(u_cheque.cheque_no, '987655')

    def test_02_security_and_multi_company_isolation(self):
        """تست کامل سطوح دسترسی، عدم حذف توسط کاربر عادی و تفکیک چندشرکتی"""
        # کاربر عادی بدون دسترسی چک نباید بتواند چک بخواند یا بسازد
        with self.assertRaises(AccessError):
            self.env['cheque.manage'].with_user(self.basic_user).search([])

        # اما داشبورد راهنما برای کاربر عادی بدون AccessError باز می‌شود
        action = self.env['cheque.guide'].with_user(self.basic_user).action_open_guide()
        guide = self.env['cheque.guide'].with_user(self.basic_user).browse(action['res_id'])
        self.assertGreaterEqual(guide.incoming_count, 0)

        # کاربر چک می‌تواند چک بسازد و ویرایش کند، اما نباید بتواند حذف کند
        chq = self.env['cheque.manage'].with_user(self.cheque_user).create({
            'cheq_type': 'incoming',
            'cheque_no': '100001',
            'payer': self.customer.id,
            'amount': 1000000,
        })
        with self.assertRaises(AccessError):
            chq.unlink()

        # کاربر شرکت ب نباید بتواند چک شرکت الف را بخواند
        self.assertFalse(
            self.env['cheque.manage'].with_user(self.cheque_user_b).search([('id', '=', chq.id)])
        )
        with self.assertRaises(AccessError):
            chq.with_user(self.cheque_user_b).read(['name'])

        # مدیر چک شرکت الف می‌تواند چک پیش‌نویس را حذف کند
        chq.with_user(self.cheque_manager).unlink()

    def test_03_incoming_deposit_cash_full_cycle(self):
        """سناریوی کامل چک دریافتی: ثبت -> خواباندن به بانک -> وصول قطعی و کنترل تراز حساب‌ها"""
        Cheque = self.env['cheque.manage'].with_user(self.cheque_user)
        chq = Cheque.create({
            'cheq_type': 'incoming',
            'cheque_no': '۲۰۲۰۰۱',
            'sayad_no': '۱۱۲۲۳۳۴۴۵۵۶۶۷۷۸۸',
            'payer': self.customer.id,
            'amount': 2500000,
            'bank_name': 'ملت',
        })
        self.assertEqual(chq.cheque_no, '202001')

        # ۱. ثبت اولیه
        chq.action_submit()
        self.assertEqual(chq.state, 'register')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 2500000)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), -2500000)

        # ۲. خواباندن به حساب (بانک هنوز نباید شارژ شود)
        dep_action = chq.action_deposit()
        dep_ctx = dict(dep_action['context'], active_id=chq.id, active_model='cheque.manage')
        dep_wiz = Form(self.env['cheque.deposit.wizard'].with_user(self.cheque_user).with_context(**dep_ctx))
        dep_wiz.memo = 'فیش ۱۰۱'
        dep_wiz.save().deposit_submit()

        self.assertEqual(chq.state, 'deposit')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_collection), 2500000)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_bank), 0)

        # ۳. وصول قطعی در بانک
        cash_action = chq.action_cashed()
        cash_ctx = dict(cash_action['context'], active_id=chq.id, active_model='cheque.manage')
        cash_wiz = Form(self.env['cheque.cash.wizard'].with_user(self.cheque_user).with_context(**cash_ctx))
        cash_wiz.save().cash_submit()

        self.assertEqual(chq.state, 'done')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_collection), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_bank), 2500000)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), -2500000)
        self._assert_all_moves_balanced(chq)

        # بررسی دکمه‌های هوشمند
        self.assertEqual(chq.with_user(self.cheque_manager).journal_item_count, 6)
        self.assertEqual(chq.with_user(self.cheque_manager).button_journal_entries()['res_model'], 'account.move.line')
        self.assertEqual(chq.open_payment_matching_screen()['res_model'], 'account.move.line')

    def test_04_incoming_direct_cash_and_bounce_done(self):
        """سناریوی وصول مستقیم چک دریافتی بدون خواباندن و برگشت چک وصول‌شده"""
        chq = self.env['cheque.manage'].with_user(self.cheque_user).create({
            'cheq_type': 'incoming',
            'cheque_no': '303001',
            'payer': self.customer.id,
            'amount': 1200000,
        })
        chq.action_submit()

        cash_ctx = dict(chq.action_cashed()['context'], active_id=chq.id, active_model='cheque.manage')
        Form(self.env['cheque.cash.wizard'].with_user(self.cheque_user).with_context(**cash_ctx)).save().cash_submit()
        self.assertEqual(chq.state, 'done')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_bank), 1200000)

        # برگشت خوردن چک وصول‌شده باید از بانک کسر و مشتری را مجدداً بدهکار کند
        chq.action_bounce()
        self.assertEqual(chq.state, 'bounce')
        self.assertTrue(chq.bounced)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_bank), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), 0)

        # استرداد لاشه چک برگشتی نباید سند تکراری ثبت کند
        moves_before = len(chq.move_line_ids)
        chq.action_return()
        self.assertEqual(chq.state, 'return')
        self.assertEqual(len(chq.move_line_ids), moves_before)

    def test_05_incoming_transfer_bounce_return_draft_resubmit(self):
        """سناریوی خرج چک به شخص ثالث -> برگشت چک -> استرداد -> بازنشانی به پیش‌نویس -> ثبت مجدد"""
        chq = self.env['cheque.manage'].with_user(self.cheque_user).create({
            'cheq_type': 'incoming',
            'cheque_no': '404001',
            'payer': self.customer.id,
            'amount': 3000000,
        })
        chq.action_submit()

        # واگذاری / خرج چک به تامین‌کننده
        tr_ctx = dict(chq.action_transfer()['context'], active_id=chq.id, active_model='cheque.manage')
        tr_form = Form(self.env['cheque.transfer.wizard'].with_user(self.cheque_user).with_context(**tr_ctx))
        tr_form.contact = self.supplier
        self.assertEqual(tr_form.account_id, self.acc_payable)
        tr_form.memo = 'تسویه فاکتور خرید'
        tr_form.save().transfer_submit()

        self.assertEqual(chq.state, 'transfer')
        self.assertEqual(chq.transferred_to, self.supplier)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_payable), 3000000)

        # برگشت چک خرج‌شده: بدهی ما به تامین‌کننده برمی‌گردد و مشتری به ما بدهکار می‌شود
        chq.action_bounce()
        self.assertEqual(chq.state, 'bounce')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_payable), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)

        # استرداد و بازنشانی به پیش‌نویس
        chq.action_return()
        chq.action_draft()
        self.assertEqual(chq.state, 'draft')
        self.assertFalse(chq.bounced)
        self.assertFalse(chq.transferred_to)
        self.assertFalse(chq.transfer_date)
        self.assertFalse(chq.return_date)

        # ثبت مجدد و سپس استرداد مستقیم غیربرگشتی
        chq.action_submit()
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 3000000)
        chq.action_return()
        self.assertEqual(chq.state, 'return')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), 0)

        # تست ایمنی: بازنشانی از return به draft و ابطال در حالت draft نباید اسناد قبلی را دوباره معکوس کند
        chq.action_draft()
        chq.action_cancel()
        self.assertEqual(chq.state, 'cancel')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), 0)

    def test_06_incoming_deposit_bounce_and_deposit_transfer_and_deposit_return(self):
        """سناریوهای برگشت، واگذاری و استرداد از وضعیت خوابانده به حساب"""
        # الف) خواباندن -> برگشت
        c1 = self.env['cheque.manage'].create({
            'cheq_type': 'incoming', 'cheque_no': '505001', 'payer': self.customer.id, 'amount': 500000,
        })
        c1.action_submit()
        dep_ctx = dict(c1.action_deposit()['context'], active_id=c1.id, active_model='cheque.manage')
        Form(self.env['cheque.deposit.wizard'].with_context(**dep_ctx)).save().deposit_submit()
        c1.action_bounce()
        self.assertAlmostEqual(self._account_balance(c1, self.acc_notes_collection), 0)
        self.assertAlmostEqual(self._account_balance(c1, self.acc_receivable), 0)

        # ب) خواباندن -> واگذاری به شخص ثالث
        c2 = self.env['cheque.manage'].create({
            'cheq_type': 'incoming', 'cheque_no': '505002', 'payer': self.customer.id, 'amount': 700000,
        })
        c2.action_submit()
        dep_ctx2 = dict(c2.action_deposit()['context'], active_id=c2.id, active_model='cheque.manage')
        Form(self.env['cheque.deposit.wizard'].with_context(**dep_ctx2)).save().deposit_submit()
        tr_ctx2 = dict(c2.action_transfer()['context'], active_id=c2.id, active_model='cheque.manage')
        tf2 = Form(self.env['cheque.transfer.wizard'].with_context(**tr_ctx2))
        tf2.contact = self.supplier
        tf2.save().transfer_submit()
        self.assertEqual(c2.state, 'transfer')
        self.assertAlmostEqual(self._account_balance(c2, self.acc_notes_collection), 0)
        self.assertAlmostEqual(self._account_balance(c2, self.acc_payable), 700000)

        # ج) خواباندن -> استرداد مستقیم
        c3 = self.env['cheque.manage'].create({
            'cheq_type': 'incoming', 'cheque_no': '505003', 'payer': self.customer.id, 'amount': 800000,
        })
        c3.action_submit()
        dep_ctx3 = dict(c3.action_deposit()['context'], active_id=c3.id, active_model='cheque.manage')
        Form(self.env['cheque.deposit.wizard'].with_context(**dep_ctx3)).save().deposit_submit()
        c3.action_return()
        self.assertEqual(c3.state, 'return')
        self.assertAlmostEqual(self._account_balance(c3, self.acc_notes_collection), 0)
        self.assertAlmostEqual(self._account_balance(c3, self.acc_receivable), 0)

    def test_07_outgoing_cheque_lifecycles_and_compat_wizard(self):
        """سناریوهای کامل چک پرداختی: پاس شدن، ویزارد سازگاری، برگشت، استرداد و ابطال"""
        chq = self.env['cheque.manage'].with_user(self.cheque_user).create({
            'cheq_type': 'outgoing',
            'cheque_no': '606001',
            'payer': self.supplier.id,
            'amount': 4000000,
        })
        self.assertTrue(chq.seq_no.startswith('CHQ-OUT/'))
        chq.action_submit()
        self.assertAlmostEqual(self._account_balance(chq, self.acc_payable), 4000000)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_pay), -4000000)

        # پاس شدن از بانک با ویزارد سازگاری ChequeOutgoingWizard
        out_wiz = self.env['cheque.outgoing.wizard'].with_user(self.cheque_user).with_context(
            active_id=chq.id, active_model='cheque.manage'
        ).create({
            'cheque_date': fields.Date.today(),
            'bank_acc': self.acc_bank.id,
        })
        out_wiz.cash_out_submit()
        self.assertEqual(chq.state, 'done')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_pay), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_bank), -4000000)

        # برگشت چک پرداختی پاس‌شده
        chq.action_bounce()
        self.assertEqual(chq.state, 'bounce')
        self.assertAlmostEqual(self._account_balance(chq, self.acc_bank), 0)
        self.assertAlmostEqual(self._account_balance(chq, self.acc_payable), 0)

        # چک پرداختی دوم: برگشت از register
        c2 = self.env['cheque.manage'].create({
            'cheq_type': 'outgoing', 'cheque_no': '606002', 'payer': self.supplier.id, 'amount': 900000,
        })
        c2.action_submit()
        c2.action_bounce()
        self.assertAlmostEqual(self._account_balance(c2, self.acc_notes_pay), 0)
        self.assertAlmostEqual(self._account_balance(c2, self.acc_payable), 0)

        # چک پرداختی سوم: استرداد از register
        c3 = self.env['cheque.manage'].create({
            'cheq_type': 'outgoing', 'cheque_no': '606003', 'payer': self.supplier.id, 'amount': 950000,
        })
        c3.action_submit()
        c3.action_return()
        self.assertAlmostEqual(self._account_balance(c3, self.acc_notes_pay), 0)
        self.assertAlmostEqual(self._account_balance(c3, self.acc_payable), 0)

    def test_08_cancel_with_locked_fiscal_period(self):
        """تست ابطال چک در دوره مالی قفل‌شده (مسیر fallback به _reverse_moves)"""
        past_date = fields.Date.today() - timedelta(days=60)
        chq = self.env['cheque.manage'].create({
            'cheq_type': 'incoming',
            'cheque_no': '707001',
            'payer': self.customer.id,
            'amount': 1500000,
            'cheque_receive_date': past_date,
            'cheque_date': past_date,
        })
        chq.action_submit()

        # قفل کردن دوره مالی تا ۳۰ روز پیش تا button_draft خطا دهد
        self.company.fiscalyear_lock_date = fields.Date.today() - timedelta(days=30)
        try:
            chq.action_cancel()
            self.assertEqual(chq.state, 'cancel')
            self.assertAlmostEqual(self._account_balance(chq, self.acc_notes_recv), 0)
            self.assertAlmostEqual(self._account_balance(chq, self.acc_receivable), 0)
        finally:
            self.company.fiscalyear_lock_date = False

    def test_09_validations_constraints_and_error_guards(self):
        """تست تمام محدودیت‌ها، قفل فیلدها، گاردهای وضعیت و خطاهای کاربری"""
        # ایجاد بدون cheq_type در vals باید پیش‌فرض incoming بگیرد
        c_def = self.env['cheque.manage'].create({
            'cheque_no': '808001',
            'payer': self.customer.id,
            'amount': 100000,
        })
        self.assertEqual(c_def.cheq_type, 'incoming')
        self.assertTrue(c_def.seq_no.startswith('CHQ-IN/'))

        # تکرار شماره چک در همان شرکت و همان نوع باید خطا دهد
        with self.assertRaises(ValidationError):
            self.env['cheque.manage'].create({
                'cheq_type': 'incoming', 'cheque_no': '808001', 'payer': self.customer.id, 'amount': 100000,
            })

        # اما همان شماره در نوع outgoing یا در شرکت دوم مجاز است
        c_out_same = self.env['cheque.manage'].create({
            'cheq_type': 'outgoing', 'cheque_no': '808001', 'payer': self.supplier.id, 'amount': 100000,
        })
        self.assertEqual(c_out_same.cheq_type, 'outgoing')

        c_b_same = self.env['cheque.manage'].with_company(self.company_b).create({
            'cheq_type': 'incoming', 'company_id': self.company_b.id,
            'cheque_no': '808001', 'payer': self.partner_b.id, 'amount': 100000,
        })
        self.assertEqual(c_b_same.company_id, self.company_b)

        # اعتبارسنجی صیادی
        with self.assertRaises(ValidationError):
            c_def.write({'sayad_no': '12345'})
        with self.assertRaises(ValidationError):
            c_def.write({'sayad_no': '123456789012345A'})
        c_def.write({'sayad_no': '   '})
        self.assertFalse(c_def.sayad_no)

        # مبلغ نامعتبر
        c_def.amount = 0
        with self.assertRaises(UserError):
            c_def.action_submit()

        c_def.amount = 200000
        # حساب اسناد مساوی حساب طرف حساب
        orig_debit = c_def.debit_account
        c_def.debit_account = self.acc_receivable
        with self.assertRaises(UserError):
            c_def.action_submit()
        c_def.debit_account = orig_debit

        c_def.action_submit()

        # قفل فیلدهای حساس در state != 'draft'
        with self.assertRaises(UserError):
            c_def.write({'amount': 999999})
        with self.assertRaises(UserError):
            c_def.write({'cheque_no': '808999'})
        # نوشتن مقدار تکراری (no-op) نباید خطا دهد
        c_def.write({'amount': 200000})

        # حذف در وضعیت ثبت‌شده ممنوع است
        with self.assertRaises(UserError):
            c_def.with_user(self.cheque_manager).unlink()

        # گارد خواباندن با حساب یکسان با صندوق
        with self.assertRaises(UserError):
            self.env['cheque.deposit.wizard'].with_context(
                active_id=c_def.id, active_model='cheque.manage'
            ).create({
                'bank_account': self.acc_bank.id,
                'holding_account': self.acc_notes_recv.id,
            }).deposit_submit()

        # گارد خروج به صورت مستقیم از state نامعتبر و گارد انتقال چک پرداختی
        c_out_same.action_submit()
        with self.assertRaises(UserError):
            c_out_same.action_deposit()
        with self.assertRaises(UserError):
            c_out_same.action_transfer()

    def test_10_attachments_search_guide_and_qweb_report(self):
        """تست پیوست‌های چندکاربره، فیلترهای جستجو، راهنما و رندر واقعی گزارش QWeb"""
        yesterday = fields.Date.today() - timedelta(days=1)
        today = fields.Date.today()

        chq_overdue = self.env['cheque.manage'].with_user(self.cheque_user).create({
            'cheq_type': 'incoming',
            'cheque_no': '909001',
            'payer': self.customer.id,
            'amount': 650000,
            'cheque_receive_date': yesterday,
            'cheque_date': yesterday,
            'bank_name': 'سامان',
        })
        chq_overdue.action_submit()
        self.assertTrue(chq_overdue.is_overdue)
        self.assertEqual(chq_overdue.days_to_due, -1)

        # پیوست ایجادشده توسط کاربر ۱ باید برای کاربر ۲ قابل خواندن باشد
        att = self.env['ir.attachment'].with_user(self.cheque_user).create({
            'name': 'cheque_front.png',
            'raw': b'fake-image-bytes',
            'cheque_id': chq_overdue.id,
        })
        self.assertEqual(att.res_model, 'cheque.manage')
        self.assertEqual(att.res_id, chq_overdue.id)
        self.assertEqual(chq_overdue.attachment_count, 1)
        self.assertEqual(att.with_user(self.cheque_user_2).name, 'cheque_front.png')

        # تست فیلترهای جستجوی view_cheque_manage_search (استفاده از 'today')
        overdue_found = self.env['cheque.manage'].search([
            ('cheque_date', '<', 'today'),
            ('state', 'in', ('register', 'deposit')),
            ('id', '=', chq_overdue.id),
        ])
        self.assertEqual(overdue_found, chq_overdue)

        chq_today = self.env['cheque.manage'].create({
            'cheq_type': 'incoming', 'cheque_no': '909002', 'payer': self.customer.id,
            'amount': 110000, 'cheque_date': today,
        })
        today_found = self.env['cheque.manage'].search([
            ('cheque_date', '=', 'today'), ('id', '=', chq_today.id)
        ])
        self.assertEqual(today_found, chq_today)

        # تست داشبورد راهنما و تمامی اکشن‌های آن
        guide_action = self.env['cheque.guide'].with_user(self.cheque_user).action_open_guide()
        guide = self.env['cheque.guide'].with_user(self.cheque_user).browse(guide_action['res_id'])
        self.assertGreaterEqual(guide.incoming_count, 2)
        self.assertGreaterEqual(guide.overdue_count, 1)
        self.assertTrue(guide.action_open_incoming_cheques())
        self.assertTrue(guide.action_open_outgoing_cheques())
        overdue_act = guide.action_open_overdue_cheques()
        self.assertTrue(overdue_act)
        self.assertTrue(guide.action_open_reports())

        # تست ویزارد گزارش و اعتبارسنجی تاریخ
        rep_wiz = self.env['cheque.report.wizard'].with_user(self.cheque_user).create({
            'company_id': self.company.id,
            'date_from': today,
            'date_to': yesterday,
        })
        with self.assertRaises(UserError):
            rep_wiz.print_report()

        # گزارش با date_from خالی و فیلتر بانک
        rep_wiz.write({
            'date_from': False,
            'date_to': today,
            'cheq_type': 'incoming',
            'bank_name': 'سامان',
        })
        rows = rep_wiz.print_data()
        self.assertIn(chq_overdue, rows)
        totals = rep_wiz.get_currency_totals(rows)
        self.assertAlmostEqual(totals[self.company.currency_id], 650000)
        rep_act = rep_wiz.print_report()
        self.assertEqual(rep_act['type'], 'ir.actions.report')

        # رندر واقعی QWeb HTML گزارش (با داده و بدون داده)
        report_action = self.env.ref('gt_cheque_management_odoo20.action_cheque_manage_report_document')
        html, _ = self.env['ir.actions.report']._render_qweb_html(
            report_action.report_name, [rep_wiz.id]
        )
        self.assertIn('909001', html.decode('utf-8'))

        rep_empty = self.env['cheque.report.wizard'].create({
            'company_id': self.company.id,
            'date_to': today,
            'bank_name': 'بانک_ناموجود_۹۹۹',
        })
        html_empty, _ = self.env['ir.actions.report']._render_qweb_html(
            report_action.report_name, [rep_empty.id]
        )
        self.assertIn('هیچ چکی منطبق بر فیلترهای انتخابی یافت نشد', html_empty.decode('utf-8'))

    def test_11_copy_batch_fallbacks_read_group_and_ui_forms(self):
        """تست تکثیر چک، عملیات دسته‌ای، جستجوی هوشمند، ویزاردها در Form و باندل جاوااسکریپت"""
        # ۱. تست Duplicate (copy) روی چک پیش‌نویس و ثبت‌شده
        orig = self.env['cheque.manage'].with_user(self.cheque_user).create({
            'cheq_type': 'incoming',
            'cheque_no': '111001',
            'payer': self.customer.id,
            'amount': 123456.78,
        })
        orig.action_submit()
        dup1 = orig.copy()
        dup2 = orig.copy()
        self.assertEqual(dup1.cheque_no, '111001-COPY')
        self.assertEqual(dup2.cheque_no, '111001-COPY-2')
        self.assertEqual(dup1.state, 'draft')

        # تست ویرایش cheque_no به شماره تکراری باید ValidationError بدهد
        with self.assertRaises(ValidationError):
            dup1.write({'cheque_no': '111001'})

        # ۲. تست عملیات دسته‌ای روی چند چک هم‌زمان
        (dup1 | dup2).action_submit()
        self.assertEqual(dup1.state, 'register')
        self.assertEqual(dup2.state, 'register')
        (dup1 | dup2).action_cancel()
        self.assertEqual(dup1.state, 'cancel')
        self.assertEqual(dup2.state, 'cancel')

        # ۳. تست مسیر fallback در ir.config_parameter و جستجوی خودکار وقتی تنظیمات شرکت خالی است
        company_c = self.env['res.company'].create({'name': 'شرکت سوم بدون تنظیم'})
        acc_c_recv = self.env['account.account'].create({
            'name': 'اسناد دریافتنی صندوق شرکت ۳',
            'code': 'TSTC12',
            'account_type': 'asset_current',
            'company_ids': [Command.link(company_c.id)],
        })
        acc_c_hold = self.env['account.account'].create({
            'name': 'اسناد در جریان وصول شرکت ۳',
            'code': 'TSTC13',
            'account_type': 'asset_current',
            'company_ids': [Command.link(company_c.id)],
        })
        acc_c_bank = self.env['account.account'].create({
            'name': 'بانک شرکت ۳',
            'code': 'TSTC10',
            'account_type': 'asset_cash',
            'company_ids': [Command.link(company_c.id)],
        })
        journal_c = self.env['account.journal'].create({
            'name': 'روزنامه شرکت ۳',
            'code': 'CHQC',
            'type': 'general',
            'company_id': company_c.id,
        })
        # ابتدا بدون تنظیم پارامتر (تست جستجوی هوشمند نام 'صندوق' و 'وصول')
        defaults_auto = self.env['cheque.manage']._get_default_accounts(company_c, 'incoming')
        self.assertEqual(defaults_auto['debit_account'], acc_c_recv.id)
        self.assertEqual(defaults_auto['holding_account'], acc_c_hold.id)
        self.assertTrue(defaults_auto['journal_id'])
        self.assertEqual(self.env['account.journal'].browse(defaults_auto['journal_id']).company_id, company_c)

        # حالا تنظیم از طریق ir.config_parameter.set_int
        params = self.env['ir.config_parameter'].sudo()
        params.set_int(f'gt_cheque_management_odoo20.bank_account_id_{company_c.id}', acc_c_bank.id)
        defaults_param = self.env['cheque.manage']._get_default_accounts(company_c, 'outgoing')
        self.assertEqual(defaults_param['bank_account'], acc_c_bank.id)

        # ۴. تست group_by های نمای جستجو (read_group با امضای اودو ۲۰)
        for gb in ['payer', 'state', 'cheque_date:month', 'bank_name', 'holding_account', 'bank_account']:
            groups = self.env['cheque.manage'].read_group([], [gb], ['amount:sum'])
            self.assertIsInstance(groups, list)

        # ۵. تست Form ویزارد گزارش و راهنما به عنوان کاربر چک
        with Form(self.env['cheque.report.wizard'].with_user(self.cheque_user)) as rf:
            rf.cheq_type = 'all'
        rw = rf.save()
        self.assertEqual(rw.print_report()['type'], 'ir.actions.report')

        guide_act = self.env['cheque.guide'].with_user(self.cheque_user).action_open_guide()
        guide_rec = self.env['cheque.guide'].with_user(self.cheque_user).browse(guide_act['res_id'])
        with Form(guide_rec) as gf:
            self.assertGreaterEqual(gf.incoming_count, 1)

        # ۶. تست لود شدن فایل جاوااسکریپت در باندل web.assets_backend و کامپایل باندل
        bundle = self.env['ir.qweb']._get_asset_bundle('web.assets_backend')
        asset_urls = [f['url'] if isinstance(f, dict) else f.url for f in bundle.files]
        self.assertTrue(
            any('gt_cheque_management_odoo20/static/src/js/clipboard_patch.js' in u for u in asset_urls),
            "clipboard_patch.js not found in web.assets_backend bundle!"
        )
        js_bundle = bundle.js()
        self.assertTrue(js_bundle)

        # ۷. تست اجرای اکشن سروری راهنما (ir.actions.server.run) توسط کاربر چک و کاربر عادی
        srv_action = self.env.ref('gt_cheque_management_odoo20.action_cheque_guide')
        res_u = srv_action.with_user(self.cheque_user).run()
        self.assertEqual(res_u['res_model'], 'cheque.guide')
        res_b = srv_action.with_user(self.basic_user).run()
        self.assertEqual(res_b['res_model'], 'cheque.guide')

        # ۸. تست get_views برای همه ویزاردها و راهنما به عنوان کاربر چک
        for model_name, xmlid in [
            ('cheque.deposit.wizard', 'gt_cheque_management_odoo20.cheque_deposit_wizard_view'),
            ('cheque.cash.wizard', 'gt_cheque_management_odoo20.cheque_cash_wizard_view'),
            ('cheque.transfer.wizard', 'gt_cheque_management_odoo20.cheque_transfer_wizard_view'),
            ('cheque.outgoing.wizard', 'gt_cheque_management_odoo20.cheque_outgoing_wizard_view'),
            ('cheque.report.wizard', 'gt_cheque_management_odoo20.cheque_report_wizard_form_view'),
            ('cheque.guide', 'gt_cheque_management_odoo20.cheque_guide_view_form'),
        ]:
            gv = self.env[model_name].with_user(self.cheque_user).get_views([(self.env.ref(xmlid).id, 'form')])
            self.assertIn('views', gv)

        # ۹. تست رندر گزارش PDF (در حالت تست Odoo خروجی html یا pdf برمی‌گرداند)
        report_action = self.env.ref('gt_cheque_management_odoo20.action_cheque_manage_report_document')
        pdf_bytes, fmt = self.env['ir.actions.report']._render_qweb_pdf(
            report_action.report_name, [rw.id]
        )
        self.assertIn(fmt, ('pdf', 'html'))
        self.assertTrue(len(pdf_bytes) > 0)
