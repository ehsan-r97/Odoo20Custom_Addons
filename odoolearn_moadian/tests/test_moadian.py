# -*- coding: utf-8 -*-
# Part of OdooLearn. See LICENSE file for full copyright and licensing details.
# Author: OdooLearn.ir | سینا محمدی (https://odoolearn.ir)

import datetime

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase, tagged

from ..models import moadian_crypto


@tagged('post_install', '-at_install')
class TestOdoolearnMoadian(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.company.write({
            'moadian_enabled': True,
            'moadian_environment': 'mock',
            'moadian_fiscal_id': 'A12B34',
            'moadian_economic_code': '14001234567',
            'moadian_national_id': '14001234567',
            'moadian_branch_code': '0000',
            'moadian_serial_sequence': 1,
        })
        cls.company.action_moadian_generate_test_keys()

        cls.partner_b2b = cls.env['res.partner'].create({
            'name': 'شرکت نمونه خریدار',
            'is_company': True,
            'moadian_person_type': '2',
            'moadian_national_id': '10101234567',
            'moadian_economic_code': '10101234567',
            'moadian_postal_code': '1234567890',
        })
        cls.partner_b2c = cls.env['res.partner'].create({
            'name': 'مشتری مصرف‌کننده نهایی',
            'is_company': False,
            'moadian_person_type': '1',
        })
        cls.product_valid = cls.env['product.product'].create({
            'name': 'نرم‌افزار حسابداری سازمانی',
            'list_price': 10000000.0,
            'moadian_sstid': '2720000000001',
            'moadian_mu': '164',
        })
        cls.product_no_sstid = cls.env['product.product'].create({
            'name': 'محصول بدون شناسه',
            'list_price': 500000.0,
        })
        cls.vat_tax = cls.env['account.tax'].create({
            'name': 'مالیات ارزش افزوده ۱۰٪ تست مودیان',
            'amount_type': 'percent',
            'amount': 10.0,
            'type_tax_use': 'sale',
            'company_id': cls.company.id,
        })

    def _create_posted_invoice(self, partner, product, inty='1', qty=2.0, price=5000000.0):
        move = self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': partner.id,
            'invoice_date': datetime.date(2026, 11, 25),
            'moadian_inty': inty,
            'moadian_inp': '1',
            'moadian_ins': '1',
            'moadian_setm': '1',
            'invoice_line_ids': [(0, 0, {
                'product_id': product.id,
                'name': product.name,
                'quantity': qty,
                'price_unit': price,
                'tax_ids': [(6, 0, [self.vat_tax.id])],
            })],
        })
        move.action_post()
        return move

    def test_01_verhoeff_and_taxid_generation(self):
        """Test 22-char Moadian Tax ID generation and Verhoeff check digit validation."""
        taxid = moadian_crypto.generate_tax_id('A12B34', datetime.date(2026, 11, 25), 1)
        self.assertEqual(len(taxid), 22)
        self.assertTrue(taxid.startswith('A12B34'))
        self.assertTrue(moadian_crypto.validate_tax_id(taxid))
        # Tampering check digit or character should fail validation
        bad_digit = '0' if taxid[-1] != '0' else '1'
        self.assertFalse(moadian_crypto.validate_tax_id(taxid[:-1] + bad_digit))

    def test_02_jws_and_jwe_cryptography(self):
        """Test RS256 JWS signing and RSA-OAEP-256 + A256GCM JWE encryption."""
        priv_pem, cert_pem, pub_pem = moadian_crypto.generate_test_rsa_keypair('UnitTest')
        jws = moadian_crypto.sign_jws({'nonce': 'abc', 'clientId': 'A12B34'}, priv_pem, cert_pem)
        self.assertEqual(len(jws.split('.')), 3)

        jwe = moadian_crypto.encrypt_jwe(jws, pub_pem)
        self.assertEqual(len(jwe.split('.')), 5)

    def test_03_invoice_send_inquiry_cancel_lifecycle(self):
        """Test full Moadian invoice lifecycle: send -> inquiry -> cancel."""
        inv = self._create_posted_invoice(self.partner_b2b, self.product_valid, inty='1')
        inv.action_moadian_send()

        self.assertEqual(inv.moadian_status, 'sent')
        self.assertTrue(moadian_crypto.validate_tax_id(inv.moadian_taxid))
        self.assertTrue(inv.moadian_reference_number)
        self.assertEqual(len(inv.moadian_log_ids), 1)

        # Verify JSON payload structure
        payload = inv._moadian_build_payload()
        self.assertEqual(payload['header']['tprdis'], 10000000)
        self.assertEqual(payload['header']['tvam'], 1000000)
        self.assertEqual(payload['header']['tbill'], 11000000)
        self.assertEqual(payload['body'][0]['sstid'], '2720000000001')

        # Inquiry
        inv.action_moadian_inquiry()
        self.assertEqual(inv.moadian_status, 'success')
        self.assertEqual(len(inv.moadian_log_ids), 2)

        # Cancel
        orig_taxid = inv.moadian_taxid
        inv.action_moadian_cancel()
        self.assertEqual(inv.moadian_status, 'cancelled')
        self.assertEqual(inv.moadian_ins, '3')
        self.assertEqual(inv.moadian_irtaxid, orig_taxid)
        self.assertNotEqual(inv.moadian_taxid, orig_taxid)

    def test_04_validation_guards_and_b2c(self):
        """Test pre-send validations and Type 2 (B2C) without buyer national ID."""
        # Missing SSTID should fail
        inv_bad = self._create_posted_invoice(self.partner_b2b, self.product_no_sstid, inty='1')
        with self.assertRaises(UserError):
            inv_bad.action_moadian_send()

        # Type 1 without buyer national ID should fail
        inv_no_buyer_id = self._create_posted_invoice(self.partner_b2c, self.product_valid, inty='1')
        with self.assertRaises(UserError):
            inv_no_buyer_id.action_moadian_send()

        # Type 2 (B2C) without buyer national ID should succeed
        inv_b2c = self._create_posted_invoice(self.partner_b2c, self.product_valid, inty='2')
        inv_b2c.action_moadian_send()
        self.assertEqual(inv_b2c.moadian_status, 'sent')

    def test_05_batch_wizard(self):
        """Test batch send & inquiry wizard."""
        inv1 = self._create_posted_invoice(self.partner_b2b, self.product_valid, inty='1')
        inv2 = self._create_posted_invoice(self.partner_b2c, self.product_valid, inty='2')
        wiz = self.env['moadian.batch.wizard'].with_context(active_ids=[inv1.id, inv2.id]).create({
            'operation': 'send',
        })
        self.assertEqual(wiz.move_count, 2)
        wiz.action_execute()
        self.assertEqual(inv1.moadian_status, 'sent')
        self.assertEqual(inv2.moadian_status, 'sent')

        wiz_inq = self.env['moadian.batch.wizard'].with_context(active_ids=[inv1.id, inv2.id]).create({
            'operation': 'inquiry',
        })
        wiz_inq.action_execute()
        self.assertEqual(inv1.moadian_status, 'success')
        self.assertEqual(inv2.moadian_status, 'success')
