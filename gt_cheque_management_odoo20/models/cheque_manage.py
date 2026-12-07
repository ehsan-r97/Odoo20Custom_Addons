# -*- coding: utf-8 -*-
##############################################################################
#
#    Cheque Management Module (مدیریت چک‌های دریافتی و پرداختی)
#    Optimized for Odoo 20 with Full Iranian Banking Standards
#    License: LGPL-3
#
##############################################################################

from odoo import fields, models, api, Command, _
from odoo.exceptions import UserError, ValidationError


def sanitize_digits(val):
    """تبدیل اعداد فارسی و عربی به ارقام انگلیسی و حذف فاصله‌های اضافی."""
    if not val:
        return ''
    trans = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
    return str(val).translate(trans).strip()


def clean_sayad_no(val):
    """پالایش شناسه صیادی و تبدیل مقدار خالی به False."""
    cleaned = sanitize_digits(val).replace(' ', '').replace('-', '')
    return cleaned or False


class ChequeManage(models.Model):
    _name = "cheque.manage"
    _description = "مدیریت چک"
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'cheque_date asc, id desc'
    _check_company_auto = True

    _unique_cheque_no_company = models.Constraint(
        'unique (cheque_no, company_id, cheq_type)',
        'شماره سریال چک در این شرکت و نوع چک قبلاً ثبت شده است!',
    )

    @api.model
    def _get_param_record_id(self, param_keys, model_name, company):
        """خواندن شناسه رکورد از پارامترهای سیستم با بررسی وجود و تطابق شرکت."""
        params = self.env['ir.config_parameter'].sudo()
        for key in param_keys:
            rec_id = params.get_int(key)
            if rec_id and rec_id > 0:
                rec = self.env[model_name].browse(rec_id).exists()
                if not rec:
                    continue
                if model_name == 'account.account' and company.id in rec.company_ids.ids:
                    return rec.id
                if model_name == 'account.journal' and rec.company_id.id == company.id:
                    return rec.id
        return False

    @api.model
    def _get_default_accounts(self, company, cheq_type):
        """استخراج حساب‌ها و دفتر روزنامه پیش‌فرض برای شرکت و نوع چک مشخص."""
        cid = company.id
        debit_acc_id = (
            company.cheque_debit_inc_account_id.id
            if cheq_type == 'incoming' and company.cheque_debit_inc_account_id
            else False
        )
        credit_acc_id = (
            company.cheque_credit_out_account_id.id
            if cheq_type == 'outgoing' and company.cheque_credit_out_account_id
            else False
        )
        holding_acc_id = (
            company.cheque_deposite_account_id.id
            if cheq_type == 'incoming' and company.cheque_deposite_account_id
            else False
        )
        bank_acc_id = company.cheque_bank_account_id.id if company.cheque_bank_account_id else False
        j_id = company.cheque_journal_id.id if company.cheque_journal_id else False

        if cheq_type == 'incoming' and not debit_acc_id:
            debit_acc_id = self._get_param_record_id([
                f'gt_cheque_management_odoo20.debit_inc_account_{cid}',
                'gt_cheque_management_odoo20.debit_inc_account',
                f'gt_cheque_management.debit_inc_account_{cid}',
                'gt_cheque_management.debit_inc_account',
            ], 'account.account', company)

        if cheq_type == 'outgoing' and not credit_acc_id:
            credit_acc_id = self._get_param_record_id([
                f'gt_cheque_management_odoo20.credit_out_account_{cid}',
                'gt_cheque_management_odoo20.credit_out_account',
                f'gt_cheque_management.credit_out_account_{cid}',
                'gt_cheque_management.credit_out_account',
            ], 'account.account', company)

        if cheq_type == 'incoming' and not holding_acc_id:
            holding_acc_id = self._get_param_record_id([
                f'gt_cheque_management_odoo20.deposite_account_{cid}',
                'gt_cheque_management_odoo20.deposite_account',
                f'gt_cheque_management.deposite_account_{cid}',
                'gt_cheque_management.deposite_account',
            ], 'account.account', company)

        if not bank_acc_id:
            bank_acc_id = self._get_param_record_id([
                f'gt_cheque_management_odoo20.bank_account_id_{cid}',
                'gt_cheque_management_odoo20.bank_account_id',
                f'gt_cheque_management.bank_account_id_{cid}',
                'gt_cheque_management.bank_account_id',
            ], 'account.account', company)

        if not j_id:
            j_id = self._get_param_record_id([
                f'gt_cheque_management_odoo20.journal_id_{cid}',
                'gt_cheque_management_odoo20.journal_id',
                f'gt_cheque_management.journal_id_{cid}',
                'gt_cheque_management.journal_id',
            ], 'account.journal', company)

        # جستجوی پشتیبان در سطح شرکت
        if not j_id:
            found_journal = self.env['account.journal'].search([
                ('company_id', '=', cid),
                ('type', '=', 'general'),
            ], limit=1) or self.env['account.journal'].search([
                ('company_id', '=', cid),
                ('type', 'in', ('bank', 'cash')),
            ], limit=1)
            j_id = found_journal.id if found_journal else False

        if not debit_acc_id and cheq_type == 'incoming':
            found_acc = self.env['account.account'].search([
                ('company_ids', 'in', [cid]),
                ('account_type', 'in', ('asset_current', 'asset_receivable')),
                ('name', 'ilike', 'صندوق'),
            ], limit=1) or self.env['account.account'].search([
                ('company_ids', 'in', [cid]),
                ('account_type', '=', 'asset_current'),
            ], limit=1)
            debit_acc_id = found_acc.id if found_acc else False

        if not holding_acc_id and cheq_type == 'incoming':
            found_holding = self.env['account.account'].search([
                ('company_ids', 'in', [cid]),
                ('account_type', 'in', ('asset_current', 'asset_receivable')),
                ('name', 'ilike', 'وصول'),
            ], limit=1)
            holding_acc_id = found_holding.id if found_holding else False

        if not bank_acc_id and cheq_type == 'outgoing':
            found_bank = self.env['account.account'].search([
                ('company_ids', 'in', [cid]),
                ('account_type', '=', 'asset_cash'),
            ], limit=1)
            bank_acc_id = found_bank.id if found_bank else False

        if not credit_acc_id and cheq_type == 'outgoing':
            found_acc = self.env['account.account'].search([
                ('company_ids', 'in', [cid]),
                ('account_type', 'in', ('liability_current', 'liability_payable')),
            ], limit=1)
            credit_acc_id = found_acc.id if found_acc else False

        return {
            'debit_account': debit_acc_id,
            'holding_account': holding_acc_id,
            'credit_account': credit_acc_id,
            'bank_account': bank_acc_id if cheq_type == 'outgoing' else False,
            'journal_id': j_id,
        }

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        cheq_type = res.get('cheq_type') or self.env.context.get('default_cheq_type') or 'incoming'
        company = self.env['res.company'].browse(res['company_id']) if res.get('company_id') else self.env.company
        defaults = self._get_default_accounts(company, cheq_type)
        res.setdefault('cheq_type', cheq_type)
        for fname, val in defaults.items():
            if fname in fields_list and not res.get(fname):
                res[fname] = val
        return res

    # --- شناسه و عناوین ---
    seq_no = fields.Char(string='شماره سریال سیستم', copy=False, default='/', readonly=True, index=True)
    name = fields.Char(string='عنوان / بابت چک', default='بابت تسویه حساب', required=True, tracking=True)
    cheque_no = fields.Char(string='شماره سریال چک', copy=False, required=True, tracking=True, index=True)
    sayad_no = fields.Char(string='شناسه صیادی (۱۶ رقم)', copy=False, tracking=True, index=True)
    sayad_status = fields.Selection([
        ('none', 'نامشخص / غیرصیادی'),
        ('registered', 'ثبت شده در سامانه صیاد'),
        ('confirmed', 'تایید شده توسط گیرنده'),
        ('rejected', 'رد شده در سامانه صیاد'),
    ], string='وضعیت سامانه صیاد', default='none', tracking=True)

    # --- اطلاعات بانکی صادرکننده ---
    bank_name = fields.Char(string='بانک صادرکننده', tracking=True)
    bank_branch = fields.Char(string='نام یا کد شعبه')
    account_number = fields.Char(string='شماره حساب صادرکننده')

    # --- طرف حساب، شرکت و مبالغ با قید شرکت ---
    cheq_type = fields.Selection([
        ('incoming', 'چک دریافتی (اسناد دریافتنی)'),
        ('outgoing', 'چک پرداختی (اسناد پرداختنی)')
    ], string='نوع چک', default='incoming', required=True, tracking=True)

    company_id = fields.Many2one('res.company', string='شرکت', required=True, default=lambda self: self.env.company)
    company_currency_id = fields.Many2one('res.currency', related='company_id.currency_id', string='واحد پول', readonly=True, store=True)

    payer = fields.Many2one('res.partner', string='طرف حساب', required=True, tracking=True, check_company=True)
    partner_id = fields.Many2one('res.partner', string='مخاطب', related='payer', store=True)
    transferred_to = fields.Many2one('res.partner', string='واگذار شده به (خرج چک)', tracking=True, copy=False, check_company=True)
    transfer_date = fields.Date(string='تاریخ واگذاری / خرج چک', copy=False, tracking=True)

    amount = fields.Monetary(string='مبلغ چک', required=True, tracking=True, currency_field='company_currency_id')

    # --- سرفصل‌های دقیق حسابداری دوبل با بررسی تطابق شرکت ---
    debit_account = fields.Many2one(
        'account.account',
        string='حساب اسناد دریافتنی (نزد صندوق / شرکت)',
        check_company=True,
        help='حساب معین اسناد دریافتنی تجاری نزد صندوق که چک در بدو ورود در آن نگهداری می‌شود (مثلاً کد ۲۰۲۰۱۰)'
    )
    holding_account = fields.Many2one(
        'account.account',
        string='حساب اسناد در جریان وصول (نزد بانک)',
        tracking=True,
        check_company=True,
        help='حساب معین اسناد تجاری در جریان وصول نزد بانک که در هنگام خواباندن چک به حساب بدهکار می‌شود (مثلاً کد ۲۰۲۰۲۰)'
    )
    bank_account = fields.Many2one(
        'account.account',
        string='حساب جاری بانک اصلی',
        tracking=True,
        check_company=True,
        help='حساب جاری بانک شرکت (مانند بانک ملی یا ملت) که در زمان وصول وجه چک به آن واریز یا از آن برداشت می‌گردد'
    )
    credit_account = fields.Many2one(
        'account.account',
        string='حساب اسناد پرداختنی (چک‌های صادره شرکت)',
        check_company=True,
        help='حساب معین اسناد پرداختنی تجاری شرکت جهت ثبت چک‌های صادره (مثلاً کد ۴۰۲۰۱۰)'
    )
    journal_id = fields.Many2one('account.journal', string='دفتر روزنامه عملیات چک', required=True, check_company=True)
    move_line_ids = fields.One2many('account.move.line', 'cheque_id', string='اسناد حسابداری', readonly=True, copy=False)

    # --- تاریخ‌ها ---
    cheque_receive_date = fields.Date(string='تاریخ صدور / دریافت چک', default=fields.Date.context_today, required=True, tracking=True)
    cheque_date = fields.Date(string='تاریخ سررسید چک', default=fields.Date.context_today, required=True, tracking=True)
    cashed_date = fields.Date(string='تاریخ وصول / پاس شدن', copy=False, tracking=True)
    return_date = fields.Date(string='تاریخ برگشت / استرداد', copy=False, tracking=True)

    # --- وضعیت و کنترل ---
    state = fields.Selection([
        ('draft', 'پیش‌نویس'),
        ('register', 'ثبت شده (نزد شرکت)'),
        ('deposit', 'خوابانده به حساب (بانک)'),
        ('done', 'وصول شده (پاس شده)'),
        ('transfer', 'واگذار شده (خرج چک)'),
        ('bounce', 'برگشت خورده (نکول)'),
        ('return', 'مسترد شده (عودت لاشه)'),
        ('cancel', 'ابطال شده'),
    ], string='وضعیت چک', default='draft', copy=False, tracking=True, index=True)

    bounced = fields.Boolean(string='برگشت خورده', default=False, copy=False)
    description = fields.Text(string='توضیحات و یادداشت‌ها')

    # --- محاسباتی و هوشمند ---
    attachment_count = fields.Integer(string='تعداد پیوست‌ها', compute='_compute_attachment_count', readonly=True)
    journal_item_count = fields.Integer(string='تعداد ردیف‌های سند', compute='_compute_journal_item_count', readonly=True)
    cheq_attachment_ids = fields.One2many('ir.attachment', 'cheque_id', string='تصاویر و پیوست‌ها', copy=False)

    is_overdue = fields.Boolean(string='سررسید گذشته؟', compute='_compute_overdue', store=False)
    days_to_due = fields.Integer(string='روزهای مانده تا سررسید', compute='_compute_overdue', store=False)

    @api.depends('seq_no', 'cheque_no', 'name')
    def _compute_display_name(self):
        for rec in self:
            rec.display_name = f"{rec.seq_no or ''} - {rec.cheque_no or ''} ({rec.name or ''})".strip(' -')

    @api.depends('cheq_attachment_ids')
    def _compute_attachment_count(self):
        for record in self:
            record.attachment_count = len(record.cheq_attachment_ids)

    @api.depends('move_line_ids')
    def _compute_journal_item_count(self):
        for item in self:
            item.journal_item_count = len(item.move_line_ids)

    @api.depends('cheque_date', 'state')
    def _compute_overdue(self):
        today = fields.Date.today()
        for record in self:
            if record.cheque_date and record.state in ('draft', 'register', 'deposit'):
                delta = (record.cheque_date - today).days
                record.days_to_due = delta
                record.is_overdue = delta < 0
            else:
                record.days_to_due = 0
                record.is_overdue = False

    @api.constrains('cheque_no', 'company_id', 'cheq_type')
    def _check_unique_cheque(self):
        for rec in self:
            if rec.cheque_no and rec.cheque_no.strip():
                domain = [
                    ('cheque_no', '=', rec.cheque_no.strip()),
                    ('company_id', '=', rec.company_id.id),
                    ('cheq_type', '=', rec.cheq_type),
                    ('id', '!=', rec.id),
                ]
                if self.search_count(domain) > 0:
                    type_str = 'دریافتی' if rec.cheq_type == 'incoming' else 'پرداختی'
                    raise ValidationError(_("چک با شماره سریال «%s» قبلاً در چک‌های %s این شرکت ثبت شده است!") % (rec.cheque_no, type_str))

    @api.constrains('sayad_no')
    def _check_sayad_no(self):
        for rec in self:
            if rec.sayad_no:
                clean_no = sanitize_digits(rec.sayad_no).replace(' ', '').replace('-', '')
                if clean_no and (not clean_no.isdigit() or len(clean_no) != 16):
                    raise ValidationError(_("شناسه صیادی باید دقیقاً ۱۶ رقم عددی باشد! مقدار وارد شده: «%s» (%s رقم)") % (rec.sayad_no, len(clean_no)))

    @api.onchange('cheq_type', 'company_id')
    def onchange_cheq_type(self):
        company = self.company_id or self.env.company
        cheq_type = self.cheq_type or 'incoming'
        defaults = self._get_default_accounts(company, cheq_type)
        if self.state == 'draft':
            self.journal_id = defaults['journal_id']
            if cheq_type == 'incoming':
                self.debit_account = defaults['debit_account']
                self.holding_account = defaults['holding_account']
                self.credit_account = False
                self.bank_account = False
            else:
                self.credit_account = defaults['credit_account']
                self.bank_account = defaults['bank_account']
                self.debit_account = False
                self.holding_account = False
        return {'domain': {'payer': [('company_id', 'in', (False, company.id))]}}

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('cheque_no'):
                vals['cheque_no'] = sanitize_digits(vals['cheque_no'])
            if 'sayad_no' in vals:
                vals['sayad_no'] = clean_sayad_no(vals['sayad_no'])
            if vals.get('account_number'):
                vals['account_number'] = sanitize_digits(vals['account_number']).replace(' ', '')
            if not vals.get('name'):
                cheque_no = vals.get('cheque_no', '')
                vals['name'] = f"بابت چک {cheque_no}".strip() if cheque_no else 'بابت تسویه حساب'

            cheq_type = vals.get('cheq_type') or self.env.context.get('default_cheq_type') or 'incoming'
            vals.setdefault('cheq_type', cheq_type)
            company_id = vals.get('company_id') or self.env.company.id
            company = self.env['res.company'].browse(company_id)

            # بررسی تکراری نبودن شماره چک پیش از درج در پایگاه داده برای نمایش خطای دقیق فارسی
            if vals.get('cheque_no'):
                dup = self.sudo().search_count([
                    ('cheque_no', '=', vals['cheque_no']),
                    ('company_id', '=', company_id),
                    ('cheq_type', '=', cheq_type),
                ])
                if dup > 0:
                    type_str = 'دریافتی' if cheq_type == 'incoming' else 'پرداختی'
                    raise ValidationError(_("چک با شماره سریال «%s» قبلاً در چک‌های %s این شرکت ثبت شده است!") % (vals['cheque_no'], type_str))

            # تکمیل حساب‌ها و دفتر روزنامه متناسب با cheq_type واقعی رکورد (حل باگ ایجاد مستقیم outgoing)
            defaults = self._get_default_accounts(company, cheq_type)
            for fname, val in defaults.items():
                if fname not in vals:
                    vals[fname] = val

            if not vals.get('seq_no') or vals.get('seq_no') == '/':
                seq_code = 'cheque.manage.incoming' if cheq_type == 'incoming' else 'cheque.manage.outgoing'
                vals['seq_no'] = self.env['ir.sequence'].with_company(company_id).next_by_code(seq_code) or '/'
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('cheque_no'):
            vals['cheque_no'] = sanitize_digits(vals['cheque_no'])
        if 'sayad_no' in vals:
            vals['sayad_no'] = clean_sayad_no(vals['sayad_no'])
        if vals.get('account_number'):
            vals['account_number'] = sanitize_digits(vals['account_number']).replace(' ', '')

        # قفل فیلدهای حساس مالی و هویتی در خارج از حالت پیش‌نویس (فقط در صورت تغییر واقعی مقدار موجود)
        locked_fields = {'amount', 'payer', 'cheq_type', 'company_id', 'debit_account', 'credit_account', 'cheque_no'}
        candidate_fields = [f for f in locked_fields if f in vals]
        if candidate_fields:
            for rec in self:
                if rec.state == 'draft':
                    continue
                changed = []
                for f in candidate_fields:
                    cur = rec[f]
                    cur_val = cur.id if hasattr(cur, 'id') else cur
                    new_val = vals[f]
                    if cur_val and new_val != cur_val:
                        changed.append(f)
                if changed:
                    raise UserError(_(
                        "امکان تغییر مشخصات هویتی و مالی چک (فیلدهای: %s) پس از ثبت اولیه و صدور اسناد حسابداری وجود ندارد!\n"
                        "برای تغییر این اطلاعات، ابتدا باید چک را ابطال نموده و مجدداً ثبت نمایید."
                    ) % ", ".join(changed))

        if any(k in vals for k in ('cheque_no', 'company_id', 'cheq_type')):
            for rec in self:
                new_no = vals.get('cheque_no', rec.cheque_no)
                new_cid = vals.get('company_id', rec.company_id.id)
                new_type = vals.get('cheq_type', rec.cheq_type)
                if new_no and self.sudo().search_count([
                    ('cheque_no', '=', new_no),
                    ('company_id', '=', new_cid),
                    ('cheq_type', '=', new_type),
                    ('id', '!=', rec.id),
                ]) > 0:
                    type_str = 'دریافتی' if new_type == 'incoming' else 'پرداختی'
                    raise ValidationError(_("چک با شماره سریال «%s» قبلاً در چک‌های %s این شرکت ثبت شده است!") % (new_no, type_str))

        return super().write(vals)

    def copy_data(self, default=None):
        default = dict(default or {})
        vals_list = super().copy_data(default=default)
        if 'cheque_no' not in default:
            for rec, vals in zip(self, vals_list):
                base_no = rec.cheque_no or 'CHQ'
                candidate = f"{base_no}-COPY"
                idx = 2
                while self.sudo().search_count([
                    ('cheque_no', '=', candidate),
                    ('company_id', '=', vals.get('company_id', rec.company_id.id)),
                    ('cheq_type', '=', vals.get('cheq_type', rec.cheq_type)),
                ]) > 0:
                    candidate = f"{base_no}-COPY-{idx}"
                    idx += 1
                vals['cheque_no'] = candidate
        return vals_list

    # -------------------------------------------------------------------------
    # متدهای کمکی حسابداری
    # -------------------------------------------------------------------------

    def _ensure_journal(self):
        self.ensure_one()
        if not self.journal_id:
            self.journal_id = self.env['account.journal'].search([
                ('company_id', '=', self.company_id.id),
                ('type', 'in', ('general', 'bank', 'cash')),
            ], limit=1)
        if not self.journal_id:
            raise UserError(_("دفتر روزنامه معتبری برای شرکت «%s» یافت نشد.") % self.company_id.name)
        if self.journal_id.company_id != self.company_id:
            raise UserError(_("شرکت دفتر روزنامه انتخاب‌شده با شرکت چک مطابقت ندارد!"))
        return self.journal_id

    def _get_partner_account(self, partner, acc_type):
        self.ensure_one()
        partner_company = partner.with_company(self.company_id)
        if acc_type == 'asset_receivable':
            acc = partner_company.property_account_receivable_id
            err_msg = _("حساب معین دریافتنی برای طرف حساب «%s» تعریف نشده است.") % partner.name
        else:
            acc = partner_company.property_account_payable_id
            err_msg = _("حساب معین پرداختنی برای طرف حساب «%s» تعریف نشده است.") % partner.name
        if not acc:
            acc = self.env['account.account'].search([
                ('company_ids', 'in', [self.company_id.id]),
                ('account_type', '=', acc_type),
            ], limit=1)
        if not acc:
            raise UserError(err_msg)
        return acc

    def _create_posted_move(self, move_date, ref, line_vals_list):
        self.ensure_one()
        self.check_access('write')
        journal = self._ensure_journal()
        move = self.env['account.move'].sudo().with_company(self.company_id).create({
            'date': move_date or fields.Date.today(),
            'journal_id': journal.id,
            'company_id': self.company_id.id,
            'ref': ref,
            'line_ids': [Command.create(vals) for vals in line_vals_list],
        })
        move.action_post()
        return move

    # -------------------------------------------------------------------------
    # عملیات‌های گردش کار (Workflow Actions with Strict Server-Side Validation)
    # -------------------------------------------------------------------------

    def action_submit(self):
        """گام ۱: ثبت اولیه چک و صدور سند دریافت/صدور چک."""
        for rec in self:
            if rec.state != 'draft':
                raise UserError(_("تنها چک‌های در وضعیت «پیش‌نویس» قابل ثبت اولیه هستند! وضعیت فعلی چک: «%s»") % dict(self._fields['state'].selection).get(rec.state, rec.state))

            if not rec.journal_id:
                raise UserError(_("لطفاً دفتر روزنامه مربوط به عملیات چک را انتخاب نمایید!"))
            if rec.amount <= 0:
                raise UserError(_("مبلغ چک باید بزرگتر از صفر باشد!"))

            if not rec.seq_no or rec.seq_no == '/':
                seq_code = 'cheque.manage.incoming' if rec.cheq_type == 'incoming' else 'cheque.manage.outgoing'
                rec.seq_no = self.env['ir.sequence'].with_company(rec.company_id.id).next_by_code(seq_code) or '/'

            if rec.cheq_type == 'incoming':
                if not rec.debit_account:
                    raise UserError(_("لطفاً حساب اسناد دریافتنی (نزد صندوق) را مشخص فرمایید."))
                partner_acc = rec._get_partner_account(rec.payer, 'asset_receivable')
                if rec.debit_account == partner_acc:
                    raise UserError(_("حساب اسناد دریافتنی نمی‌تواند با حساب معین دریافتنی طرف حساب یکسان باشد!"))

                line_desc = f"دریافت چک {rec.seq_no} - سریال {rec.cheque_no} - {rec.payer.name}"
                debit_line = {
                    'account_id': rec.debit_account.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': rec.amount,
                    'credit': 0.0,
                    'date_maturity': rec.cheque_date,
                    'cheque_id': rec.id,
                }
                credit_line = {
                    'account_id': partner_acc.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': 0.0,
                    'credit': rec.amount,
                    'date_maturity': rec.cheque_date,
                    'cheque_id': rec.id,
                }
            else:
                if not rec.credit_account:
                    raise UserError(_("لطفاً حساب اسناد پرداختنی (چک‌های صادره) را مشخص فرمایید."))
                partner_acc = rec._get_partner_account(rec.payer, 'liability_payable')
                if rec.credit_account == partner_acc:
                    raise UserError(_("حساب اسناد پرداختنی نمی‌تواند با حساب معین پرداختنی تامین‌کننده یکسان باشد!"))

                line_desc = f"صدور چک {rec.seq_no} - سریال {rec.cheque_no} - به نام {rec.payer.name}"
                debit_line = {
                    'account_id': partner_acc.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': rec.amount,
                    'credit': 0.0,
                    'date_maturity': rec.cheque_date,
                    'cheque_id': rec.id,
                }
                credit_line = {
                    'account_id': rec.credit_account.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': 0.0,
                    'credit': rec.amount,
                    'date_maturity': rec.cheque_date,
                    'cheque_id': rec.id,
                }

            move_id = rec._create_posted_move(
                rec.cheque_receive_date or fields.Date.today(),
                f"ثبت چک: {rec.seq_no} / {rec.cheque_no}",
                [debit_line, credit_line],
            )
            rec.write({'state': 'register'})
            rec.message_post(body=_("چک با موفقیت ثبت شد و سند حسابداری شماره %s صادر گردید.") % move_id.name)
        return True

    def action_deposit(self):
        """باز کردن پنجره خواباندن چک به حساب بانک جهت وصول (مخصوص چک‌های دریافتی)."""
        self.ensure_one()
        if self.cheq_type != 'incoming':
            raise UserError(_("عملیات خواباندن به حساب فقط مخصوص چک‌های دریافتی می‌باشد."))
        if self.state != 'register':
            raise UserError(_("تنها چک‌های در وضعیت «ثبت شده (نزد شرکت)» امکان خواباندن به حساب را دارند! وضعیت فعلی چک: «%s»") % dict(self._fields['state'].selection).get(self.state, self.state))

        return {
            'name': _('واگذاری به بانک (خواباندن به حساب)'),
            'res_model': 'cheque.deposit.wizard',
            'view_mode': 'form',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'default_company_id': self.company_id.id,
                'default_deposit_date': fields.Date.today(),
                'default_bank_account': self.bank_account.id if self.bank_account else False,
                'default_holding_account': self.holding_account.id if self.holding_account else False,
            }
        }

    def action_cashed(self):
        """باز کردن پنجره وصول چک."""
        self.ensure_one()
        if self.state == 'done':
            raise UserError(_("این چک قبلاً وصول و پاس شده است."))
        if self.cheq_type == 'incoming' and self.state not in ('register', 'deposit'):
            raise UserError(_("چک دریافتی تنها در وضعیت‌های «ثبت شده» یا «خوابانده به حساب» قابل وصول است."))
        if self.cheq_type == 'outgoing' and self.state != 'register':
            raise UserError(_("چک پرداختی تنها در وضعیت «ثبت شده» قابل وصول و پاس شدن است."))

        return {
            'name': _('وصول و نقد شدن چک'),
            'res_model': 'cheque.cash.wizard',
            'view_mode': 'form',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'default_company_id': self.company_id.id,
                'default_cheque_date': fields.Date.today(),
                'default_bank_acc': self.bank_account.id if self.bank_account else False,
            }
        }

    def action_transfer(self):
        """باز کردن پنجره واگذاری و خرج کردن چک به شخص ثالث."""
        self.ensure_one()
        if self.cheq_type != 'incoming':
            raise UserError(_("واگذاری و خرج چک تنها برای چک‌های دریافتی مجاز است."))
        if self.state not in ('register', 'deposit'):
            raise UserError(_("چک تنها در وضعیت «ثبت شده» یا «خوابانده به حساب» قابل واگذاری به شخص ثالث است. وضعیت فعلی چک: «%s»") % dict(self._fields['state'].selection).get(self.state, self.state))

        return {
            'name': _('واگذاری / خرج چک به شخص ثالث'),
            'res_model': 'cheque.transfer.wizard',
            'view_mode': 'form',
            'type': 'ir.actions.act_window',
            'target': 'new',
            'context': {
                'default_company_id': self.company_id.id,
                'default_transfer_date': fields.Date.today(),
            }
        }

    def action_bounce(self):
        """برگشت خوردن چک (واخواست) با منطق حسابداری دوبل اصلاحی متناسب با آخرین وضعیت."""
        today = fields.Date.today()
        for rec in self:
            if rec.state not in ('register', 'deposit', 'done', 'transfer'):
                raise UserError(_("چک در وضعیت «%s» قابل برگشت خوردن نمی‌باشد!") % dict(self._fields['state'].selection).get(rec.state, rec.state))

            if rec.cheq_type == 'incoming':
                partner_acc = rec._get_partner_account(rec.payer, 'asset_receivable')

                if rec.state == 'done':
                    credit_acc = rec.bank_account or self.env['account.account'].search([
                        ('company_ids', 'in', [rec.company_id.id]),
                        ('account_type', '=', 'asset_cash'),
                    ], limit=1)
                    if not credit_acc:
                        raise UserError(_("حساب جاری بانک برای کسر وجه چک برگشتی وصول‌شده مشخص نشده است."))
                    credit_line_desc = f"برگشت چک وصول‌شده {rec.seq_no} ({rec.cheque_no}) - کسر از حساب بانک"
                elif rec.state == 'deposit':
                    credit_acc = rec.holding_account or rec.debit_account
                    credit_line_desc = f"برگشت چک در جریان وصول {rec.seq_no} ({rec.cheque_no}) - کسر از اسناد نزد بانک"
                elif rec.state == 'transfer':
                    if not rec.transferred_to:
                        raise UserError(_("اطلاعات شخص ثالث واگذارشده ثبت نشده است."))
                    credit_acc = rec._get_partner_account(rec.transferred_to, 'liability_payable')
                    credit_line_desc = f"برگشت چک واگذارشده {rec.seq_no} ({rec.cheque_no}) - تعهد مجدد به {rec.transferred_to.name}"
                else:
                    credit_acc = rec.debit_account
                    credit_line_desc = f"برگشت چک دریافتی {rec.seq_no} ({rec.cheque_no}) - کسر از اسناد صندوق"

                if not credit_acc:
                    raise UserError(_("حساب مبدا جهت تسویه سند چک مشخص نشده است."))

                debit_line = {
                    'account_id': partner_acc.id,
                    'partner_id': rec.payer.id,
                    'name': f"برگشت چک دریافتی {rec.seq_no} ({rec.cheque_no}) - بدهکار شدن مجدد مشتری",
                    'debit': rec.amount,
                    'credit': 0.0,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }
                credit_line = {
                    'account_id': credit_acc.id,
                    'partner_id': rec.transferred_to.id if rec.state == 'transfer' else rec.payer.id,
                    'name': credit_line_desc,
                    'debit': 0.0,
                    'credit': rec.amount,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }
            else:
                partner_acc = rec._get_partner_account(rec.payer, 'liability_payable')

                if rec.state == 'done':
                    debit_acc = rec.bank_account or self.env['account.account'].search([
                        ('company_ids', 'in', [rec.company_id.id]),
                        ('account_type', '=', 'asset_cash'),
                    ], limit=1)
                    debit_line_desc = f"برگشت چک پرداختی پاس‌شده {rec.seq_no} ({rec.cheque_no}) - بازگشت وجه به بانک"
                else:
                    debit_acc = rec.credit_account
                    debit_line_desc = f"برگشت چک پرداختی {rec.seq_no} ({rec.cheque_no}) - لغو تعهد اسناد پرداختنی"

                if not debit_acc:
                    raise UserError(_("حساب مربوط به چک پرداختی مشخص نشده است."))

                debit_line = {
                    'account_id': debit_acc.id,
                    'partner_id': rec.payer.id,
                    'name': debit_line_desc,
                    'debit': rec.amount,
                    'credit': 0.0,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }
                credit_line = {
                    'account_id': partner_acc.id,
                    'partner_id': rec.payer.id,
                    'name': f"برگشت چک پرداختی {rec.seq_no} ({rec.cheque_no}) - بستانکار شدن مجدد تامین‌کننده",
                    'debit': 0.0,
                    'credit': rec.amount,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }

            move_id = rec._create_posted_move(
                today,
                f"برگشت چک: {rec.seq_no} ({rec.cheque_no})",
                [debit_line, credit_line],
            )
            rec.write({
                'state': 'bounce',
                'bounced': True,
                'return_date': today,
            })
            rec.message_post(body=_("چک با موفقیت برگشت خورد و سند حسابداری اصلاحی شماره %s با اصلاح صحیح سرفصل‌ها ثبت گردید.") % move_id.name)
        return True

    def action_return(self):
        """استرداد لاشه چک به طرف حساب."""
        today = fields.Date.today()
        for rec in self:
            if rec.state not in ('register', 'deposit', 'bounce'):
                raise UserError(_("استرداد لاشه تنها برای چک‌های در وضعیت «ثبت شده»، «خوابانده شده» یا «برگشت خورده» امکان‌پذیر است!"))

            if rec.bounced:
                rec.write({'state': 'return', 'return_date': today})
                rec.message_post(body=_("لاشه چک برگشتی به طرف حساب مسترد گردید."))
                continue

            if rec.cheq_type == 'incoming':
                source_acc = (rec.holding_account if rec.state == 'deposit' else rec.debit_account) or rec.debit_account or rec.holding_account
                if not source_acc:
                    raise UserError(_("حساب مبدا چک مشخص نشده است!"))
                partner_acc = rec._get_partner_account(rec.payer, 'asset_receivable')
                line_desc = f"استرداد لاشه چک دریافتی {rec.seq_no} ({rec.cheque_no})"
                debit_line = {
                    'account_id': partner_acc.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': rec.amount,
                    'credit': 0.0,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }
                credit_line = {
                    'account_id': source_acc.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': 0.0,
                    'credit': rec.amount,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }
            else:
                source_acc = rec.credit_account or self.env['account.account'].search([
                    ('company_ids', 'in', [rec.company_id.id]),
                    ('account_type', '=', 'liability_payable'),
                ], limit=1)
                if not source_acc:
                    raise UserError(_("حساب اسناد پرداختنی مشخص نشده است!"))
                partner_acc = rec._get_partner_account(rec.payer, 'liability_payable')
                line_desc = f"استرداد لاشه چک پرداختی {rec.seq_no} ({rec.cheque_no})"
                debit_line = {
                    'account_id': source_acc.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': rec.amount,
                    'credit': 0.0,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }
                credit_line = {
                    'account_id': partner_acc.id,
                    'partner_id': rec.payer.id,
                    'name': line_desc,
                    'debit': 0.0,
                    'credit': rec.amount,
                    'date_maturity': today,
                    'cheque_id': rec.id,
                }

            move_id = rec._create_posted_move(
                today,
                f"استرداد چک: {rec.seq_no}",
                [debit_line, credit_line],
            )
            rec.write({'state': 'return', 'return_date': today})
            rec.message_post(body=_("لاشه چک مسترد گردید و سند معکوس شماره %s ثبت شد.") % move_id.name)
        return True

    def action_cancel(self):
        """ابطال چک با فرآیند ایمن لغو اسناد."""
        today = fields.Date.today()
        for rec in self:
            if rec.state not in ('draft', 'register'):
                raise UserError(_("تنها چک‌های در وضعیت «پیش‌نویس» یا «ثبت شده» امکان ابطال دارند. برای چک‌های وصول‌شده یا خرج‌شده ابتدا باید فرآیند استرداد یا برگشت انجام شود."))

            if rec.state == 'register':
                rec.check_access('write')
                moves = rec.move_line_ids.sudo().mapped('move_id')
                for move in moves:
                    if move.state == 'posted':
                        try:
                            with self.env.cr.savepoint():
                                move.line_ids.remove_move_reconcile()
                                move.button_draft()
                                move.button_cancel()
                        except Exception:
                            try:
                                move._reverse_moves(
                                    default_values_list=[{'ref': f"ابطال چک {rec.seq_no}", 'date': today}],
                                    cancel=True,
                                )
                            except Exception as e:
                                raise UserError(_("امکان لغو سند حسابداری شماره %s وجود ندارد: %s") % (move.name, str(e)))
                    elif move.state == 'draft':
                        move.button_cancel()

            rec.write({'state': 'cancel'})
            rec.message_post(body=_("چک باطل شد و اسناد حسابداری آن لغو گردیدند."))
        return True

    def action_draft(self):
        """بازنشانی به پیش‌نویس همراه با پاکسازی داده‌های عملیاتی قبلی."""
        for rec in self:
            if rec.state not in ('cancel', 'return'):
                raise UserError(_("تنها چک‌های باطل شده یا مسترد شده امکان بازگشت به پیش‌نویس دارند."))
            rec.write({
                'state': 'draft',
                'bounced': False,
                'cashed_date': False,
                'return_date': False,
                'transfer_date': False,
                'transferred_to': False,
            })
            rec.message_post(body=_("چک به وضعیت پیش‌نویس بازگردانده شد و سوابق عملیاتی قبلی بازنشانی گردیدند."))
        return True

    def unlink(self):
        for rec in self:
            if rec.state not in ('draft', 'cancel'):
                raise UserError(_("امکان حذف چک در وضعیت «%s» وجود ندارد! تنها چک‌های پیش‌نویس یا ابطال شده قابل حذف هستند.") % dict(self._fields['state'].selection).get(rec.state, rec.state))
        return super().unlink()

    def button_journal_entries(self):
        """مشاهده کلیه ردیف‌های اسناد حسابداری صادر شده به ازای این چک."""
        self.ensure_one()
        return {
            'name': _('اسناد حسابداری چک - %s') % (self.seq_no or self.name),
            'view_mode': 'list,form',
            'res_model': 'account.move.line',
            'type': 'ir.actions.act_window',
            'domain': [('cheque_id', '=', self.id)],
        }

    def open_payment_matching_screen(self):
        """باز کردن صفحه تطبیق و تسویه حساب طرف حساب."""
        self.ensure_one()
        if not self.payer:
            raise UserError(_("طرف حساب مشخص نشده است."))
        return {
            'name': _('تطبیق و اقلام باز طرف حساب'),
            'type': 'ir.actions.act_window',
            'res_model': 'account.move.line',
            'view_mode': 'list,form',
            'domain': [
                ('partner_id', '=', self.payer.id),
                ('company_id', '=', self.company_id.id),
                ('parent_state', '=', 'posted'),
                ('account_id.reconcile', '=', True),
            ],
            'context': {
                'search_default_unreconciled': 1,
                'default_partner_id': self.payer.id,
            }
        }


class IrAttachment(models.Model):
    _inherit = "ir.attachment"

    cheque_id = fields.Many2one('cheque.manage', string='چک مربوطه', ondelete='cascade', index=True)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('cheque_id') and not vals.get('res_model'):
                vals['res_model'] = 'cheque.manage'
                vals['res_id'] = vals['cheque_id']
        return super().create(vals_list)

    def write(self, vals):
        if vals.get('cheque_id') and not vals.get('res_model'):
            vals = dict(vals, res_model='cheque.manage', res_id=vals['cheque_id'])
        return super().write(vals)


class AccountMoveLine(models.Model):
    _inherit = "account.move.line"

    cheque_id = fields.Many2one('cheque.manage', string='چک مربوطه', ondelete='set null', index=True)
