# Changelog

All notable changes to the `odoolearn_iran_accounting_setup` module will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [20.0.1.0.0] - 2026-10-19

### Upgraded & Modernized for Odoo 20
- Ported and optimized the architecture for **Odoo 20** (Community & Enterprise) and Python 3.12+.
- Full branding and file naming customization for **[OdooLearn.ir](https://odoolearn.ir)**.
- Renamed all technical files with `odoolearn_` prefix and models to `odoolearn.iran.accounting.*` with seamless backwards compatibility aliases.

### Bug Fixes & Architectural Enhancements
- **Tax Repartition Lines Account Assignment (Fixed)**:
  - Corrected tax repartition line generation so that created VAT taxes link to 211101 (Sales VAT Payable) and 111417 (Purchase VAT Input Credit) instead of leaving account_id empty.
- **Zero-Rate & Exempt Tax Collision (Fixed)**:
  - Fixed deduplication bug where 0% exempt tax caused 0% export zero-rate tax to be skipped.
  - Provided dedicated tax groups for VAT (`tax_group_vat_ir`), Exempt (`tax_group_exempt_ir`), and Export (`tax_group_export_ir`).
- **Fiscal Positions Automated Tax Mappings (Fixed)**:
  - Added actual `account.fiscal.position.tax` rules to fiscal positions, mapping standard 10% VAT to 0% exempt / 0% export taxes.
- **Currency Decimal Places Compute Safeguard (Fixed)**:
  - Replaced manual direct write to `decimal_places` with `rounding = 1.0`, eliminating compute field conflict.
- **Dashboard Act Window Form Initialization (Fixed)**:
  - Implemented server action `action_open_company_dashboard` ensuring that opening the dashboard retrieves or creates the company singleton record cleanly without empty form / blank screen errors.
  - Made `dashboard_html` widget readonly to prevent accidental in-place WYSIWYG tampering.
- **Multi-Company Record Rules (Fixed)**:
  - Added `ir.rule` multi-company domain filters for `odoolearn.iran.accounting.log` and `odoolearn.iran.accounting.dashboard`.
- **Existing Product Categories Configuration (Enhanced)**:
  - In addition to `ir.default`, the engine now iterates through existing product categories to link default income and expense accounts.
- **Wizard Options Propagation (Enhanced)**:
  - Wizard inputs `code_digits` and `inventory_valuation_mode` are now properly passed to the configuration engine.
- **Odoo 20 Non-Trade Accounts Flag (Added)**:
  - Set `non_trade = True` on accounts 111204, 111411, 211002, 211004 for native Odoo 20 balance sheet reporting.
