# -*- coding: utf-8 -*-
# Part of odoolearn_ai_integration.
# Developed by Sina Mohammadi (https://odoolearn.ir)
import datetime
import logging
import pytz

try:
    import jdatetime
except ImportError:
    jdatetime = None

from odoo import api, fields, models
from .ai_agent import JALALI_MONTH_NAMES, JALALI_MONTH_NUMS

_logger = logging.getLogger(__name__)


class AITool(models.AbstractModel):
    """Extends ai.tool to add Persian deterministic Sales Analytics."""

    _inherit = 'ai.tool'

    @api.model
    def _ai_tool_get_sales_analytics(
        self,
        jalali_month=None,
        jalali_year=None,
        start_date=None,
        end_date=None,
        group_by_product=True,
        limit_products=25,
    ):
        """Calculates exact deterministic sales aggregates and product breakdown
        for a given Jalali or Gregorian period directly in PostgreSQL without LLM hallucinations.
        """
        if 'sale.order' not in self.env:
            return {"error": "ماژول فروش (sale.order) در دیتابیس فعال نیست."}

        today_dt = datetime.date.today()
        today_j = jdatetime.date.fromgregorian(date=today_dt) if jdatetime else None
        target_year = jalali_year or (today_j.year if today_j else 1405)

        # Resolve month number if provided
        month_num = None
        period_title = "بازه سفارشی"
        if jalali_month:
            if isinstance(jalali_month, str):
                cleaned = jalali_month.strip()
                if cleaned.isdigit():
                    month_num = int(cleaned)
                else:
                    month_num = JALALI_MONTH_NUMS.get(cleaned)
            elif isinstance(jalali_month, int):
                month_num = jalali_month

        tehran_tz = pytz.timezone('Asia/Tehran')

        # 1. Determine UTC start and end datetimes
        start_dt_utc = None
        end_dt_utc = None
        start_g = None
        end_g = None
        start_j_str = None
        end_j_str = None

        if month_num and jdatetime and 1 <= month_num <= 12:
            days = 31 if month_num <= 6 else (30 if month_num <= 11 else (30 if jdatetime.date(target_year, 1, 1).isleap() else 29))
            start_j = jdatetime.date(target_year, month_num, 1)
            end_j = jdatetime.date(target_year, month_num, days)
            start_g = start_j.togregorian()
            end_g = end_j.togregorian()
            start_j_str = str(start_j)
            end_j_str = str(end_j)

            month_name_fa = JALALI_MONTH_NAMES.get(month_num, f"ماه {month_num}")
            period_title = f"{month_name_fa} ماه {target_year}"

            start_tehran = tehran_tz.localize(datetime.datetime(start_g.year, start_g.month, start_g.day, 0, 0, 0))
            end_tehran = tehran_tz.localize(datetime.datetime(end_g.year, end_g.month, end_g.day, 23, 59, 59, 999999))
            start_dt_utc = start_tehran.astimezone(pytz.UTC).replace(tzinfo=None)
            end_dt_utc = end_tehran.astimezone(pytz.UTC).replace(tzinfo=None)

        elif start_date and end_date:
            def _parse_input_date(d_str, is_end):
                d_str = str(d_str).strip().replace('/', '-')
                parts = d_str.split('-')
                if len(parts) == 3:
                    y, m, d = int(parts[0]), int(parts[1]), int(parts[2])
                    if y < 1700 and jdatetime:
                        g = jdatetime.date(y, m, d).togregorian()
                    else:
                        g = datetime.date(y, m, d)
                    if is_end:
                        dt = tehran_tz.localize(datetime.datetime(g.year, g.month, g.day, 23, 59, 59, 999999))
                    else:
                        dt = tehran_tz.localize(datetime.datetime(g.year, g.month, g.day, 0, 0, 0))
                    return g, dt.astimezone(pytz.UTC).replace(tzinfo=None)
                return None, None

            start_g, start_dt_utc = _parse_input_date(start_date, False)
            end_g, end_dt_utc = _parse_input_date(end_date, True)
            start_j_str = str(jdatetime.date.fromgregorian(date=start_g)) if (start_g and jdatetime) else str(start_g)
            end_j_str = str(jdatetime.date.fromgregorian(date=end_g)) if (end_g and jdatetime) else str(end_g)
            period_title = f"از {start_j_str} تا {end_j_str}"
        else:
            # Default to current Jalali month
            if jdatetime and today_j:
                cur_m = today_j.month
                cur_y = today_j.year
                days = 31 if cur_m <= 6 else (30 if cur_m <= 11 else (30 if jdatetime.date(cur_y, 1, 1).isleap() else 29))
                start_j = jdatetime.date(cur_y, cur_m, 1)
                end_j = jdatetime.date(cur_y, cur_m, days)
                start_g = start_j.togregorian()
                end_g = end_j.togregorian()
                start_j_str = str(start_j)
                end_j_str = str(end_j)
                month_name_fa = JALALI_MONTH_NAMES.get(cur_m, "")
                period_title = f"{month_name_fa} ماه {cur_y} (ماه جاری)"

                start_tehran = tehran_tz.localize(datetime.datetime(start_g.year, start_g.month, start_g.day, 0, 0, 0))
                end_tehran = tehran_tz.localize(datetime.datetime(end_g.year, end_g.month, end_g.day, 23, 59, 59, 999999))
                start_dt_utc = start_tehran.astimezone(pytz.UTC).replace(tzinfo=None)
                end_dt_utc = end_tehran.astimezone(pytz.UTC).replace(tzinfo=None)

        if not start_dt_utc or not end_dt_utc:
            return {"error": "بازه زمانی مشخص‌شده نامعتبر است."}

        company_id = self.env.company.id if self.env.company else None

        # 2. Total Orders Statistics (using fast ORM _read_group)
        order_domain = [
            ('state', 'in', ['sale', 'done']),
            ('date_order', '>=', start_dt_utc),
            ('date_order', '<=', end_dt_utc),
        ]
        if company_id:
            order_domain.append(('company_id', '=', company_id))

        order_stats = self.env['sale.order']._read_group(
            domain=order_domain,
            groupby=[],
            aggregates=['__count', 'amount_untaxed:sum', 'amount_tax:sum', 'amount_total:sum']
        )

        orders_count = 0
        total_untaxed = 0.0
        total_tax = 0.0
        total_amount = 0.0

        if order_stats and len(order_stats) > 0:
            stat = order_stats[0]
            orders_count = stat[0] or 0
            total_untaxed = round(stat[1] or 0.0, 2)
            total_tax = round(stat[2] or 0.0, 2)
            total_amount = round(stat[3] or 0.0, 2)

        # 3. Product Breakdown
        top_products = []
        if group_by_product and 'sale.order.line' in self.env:
            line_domain = [
                ('order_id.state', 'in', ['sale', 'done']),
                ('order_id.date_order', '>=', start_dt_utc),
                ('order_id.date_order', '<=', end_dt_utc),
            ]
            if company_id:
                line_domain.append(('order_id.company_id', '=', company_id))

            product_groups = self.env['sale.order.line']._read_group(
                domain=line_domain,
                groupby=['product_id'],
                aggregates=['product_uom_qty:sum', 'price_subtotal:sum', 'price_total:sum'],
                order='price_subtotal:sum desc',
                limit=limit_products or 25
            )

            for p_group in product_groups:
                prod_rec = p_group[0]
                p_qty = round(p_group[1] or 0.0, 2)
                p_subtotal = round(p_group[2] or 0.0, 2)
                p_total = round(p_group[3] or 0.0, 2)

                prod_name = prod_rec.display_name if prod_rec else "سایر خدمات"
                top_products.append({
                    "product_id": prod_rec.id if prod_rec else False,
                    "product_name": prod_name,
                    "quantity": p_qty,
                    "subtotal_untaxed": p_subtotal,
                    "subtotal_untaxed_formatted": f"{p_subtotal:,.0f}",
                    "total_with_tax": p_total,
                    "total_with_tax_formatted": f"{p_total:,.0f}",
                })

        # 4. Customer Credit Notes / Returns (مرجوعی‌ها)
        returns_count = 0
        returns_amount = 0.0
        if 'account.move' in self.env:
            refund_domain = [
                ('move_type', '=', 'out_refund'),
                ('state', '=', 'posted'),
                ('invoice_date', '>=', start_g),
                ('invoice_date', '<=', end_g),
            ]
            if company_id:
                refund_domain.append(('company_id', '=', company_id))

            refund_stats = self.env['account.move']._read_group(
                domain=refund_domain,
                groupby=[],
                aggregates=['__count', 'amount_total:sum']
            )
            if refund_stats and len(refund_stats) > 0:
                r_stat = refund_stats[0]
                returns_count = r_stat[0] or 0
                returns_amount = round(r_stat[1] or 0.0, 2)

        net_sales = round(total_amount - returns_amount, 2)
        currency_name = self.env.company.currency_id.name or 'IRR'

        return {
            "success": True,
            "period": period_title,
            "jalali_range": f"{start_j_str} تا {end_j_str}",
            "gregorian_range": f"{start_g} to {end_g}",
            "currency": currency_name,
            "orders_count": orders_count,
            "total_sales_untaxed": total_untaxed,
            "total_sales_untaxed_formatted": f"{total_untaxed:,.0f} {currency_name}",
            "total_tax": total_tax,
            "total_tax_formatted": f"{total_tax:,.0f} {currency_name}",
            "total_sales": total_amount,
            "total_sales_formatted": f"{total_amount:,.0f} {currency_name}",
            "returns_count": returns_count,
            "returns_amount": returns_amount,
            "returns_amount_formatted": f"{returns_amount:,.0f} {currency_name}",
            "net_sales": net_sales,
            "net_sales_formatted": f"{net_sales:,.0f} {currency_name}",
            "products_count_reported": len(top_products),
            "products": top_products,
        }
