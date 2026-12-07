# ماژول فعال‌ساز دائمی نسخه سازمانی اودو ۲۰ (Odoo 20 Enterprise Activator)

![Odoo 20](https://img.shields.io/badge/Odoo-20.0%2B-714B67?style=for-the-badge&logo=odoo&logoColor=white)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-LGPL--3-blue?style=for-the-badge)
![Developer](https://img.shields.io/badge/Developer-Sina%20Mohammadi-orange?style=for-the-badge)
![Telegram](https://img.shields.io/badge/Telegram-@odoolearnn-0284c7?style=for-the-badge)
![Website](https://img.shields.io/badge/Website-OdooLearn.ir-green?style=for-the-badge)

ماژول **`Odoo 20 Enterprise Activator (enterprise_activator)`** با هدف حذف کامل محدودیت زمانی ۳۰ روزه، حذف بنرهای هشدار انقضا، و باز کردن تمامی پتانسیل‌ها و امکانات نسخه سازمانی (Enterprise) در **اودو ۲۰ (Odoo 20.0)** طراحی و بهینه‌سازی شده است. این نسخه با آخرین تغییرات هسته اودو ۲۰ و پایتون ۳.۱۳ کاملاً هماهنگ است.

---

## 🌐 صفحات وب‌سایت ایجاد شده:
- **🛒 صفحه فروشگاه (Product Page):** [shop_product_page.html](shop_product_page.html)
- **📖 صفحه وبلاگ و راهنمای تصویری (Blog Tutorial):** [blog_article_page.html](blog_article_page.html)

---

## ✨ ویژگی‌های برجسته ماژول

1. **سازگاری ۱۰۰٪ با معماری جدید اودو ۲۰**:
   - تطابق کامل با تغییرات متدهای `ir.config_parameter` در اودو ۲۰ (`set_str` به جای `set_param`).
2. **فعالسازی آنی و بدون نیاز به اینترنت (Offline-Ready)**:
   - حذف ریکوئست‌های کند شبکه ۳۰ ثانیه‌ای به سرور Odoo S.A.
   - فعال‌سازی فوری دیتابیس به مدت ۱۰ سال بلافاصله پس از نصب ماژول.
3. **پاکسازی کامل رابط کاربری (Clean UI)**:
   - حذف کامل بنر قرمز/زرد اخطار انقضای لایسنس در هوم‌منو (`home_menu`) و بالای صفحات.
   - اصلاح بخش تنظیمات عمومی (`Settings > General Settings`) به وضعیت سبز رنگ: **Database expiration: Forever (OdooLearn.ir)**.
4. **پشتیبانی از تمام اپلیکیشن‌های سازمانی**:
   - حسابداری پیشرفته و گزارش‌های مالیاتی (Accounting & Tax Moadian)
   - استودیو اودو (Odoo Studio)
   - بارکد و انبارداری پیشرفته (Barcode)
   - اسناد و مدارک (Documents)
   - پروژه‌های گانت (Gantt View) و وب‌سایت سازمانی

---

## 🛠️ راهنمای نصب و راه‌اندازی در اودو ۲۰

### مرحله ۱: قرار دادن ماژول در سرور
پوشه `enterprise_activator` را درون دایرکتوری ماژول‌های سفارشی (`custom_addons`) خود قرار دهید:
```
F:\work\Freelancer\Odoo\odoo20\custom_addons\enterprise_activator
```

### مرحله ۲: اطمینان از تنظیم مسیر در `odoo.conf`
مطمئن شوید مسیر `custom_addons` در فایل کانفیگ اودو ثبت شده است:
```ini
addons_path = F:\work\Freelancer\Odoo\odoo20\enterprise,F:\work\Freelancer\Odoo\odoo20\custom_addons,F:\work\Freelancer\Odoo\odoo20\odoo-20.0\addons
```

### مرحله ۳: فعال‌سازی در پنل مدیریت اودو
1. با کاربر مدیر سیستم (`Administrator`) وارد پنل اودو شوید.
2. از منوی تنظیمات، حالت توسعه‌دهنده (**Developer Mode**) را فعال کنید.
3. به منوی **برنامه‌ها (Apps)** بروید و روی **بروزرسانی لیست برنامه‌ها (Update Apps List)** کلیک کنید.
4. عبارت `Odoo 20 Enterprise Activator` یا `enterprise_activator` را جستجو نمایید.
5. روی دکمه **نصب (Activate / Install)** کلیک کنید.

بلافاصله پس از نصب، سیستم به صورت مادام‌العمر فعال شده و تمامی بنرهای انقضا ناپدید خواهند شد.

---

## 👨‍💻 درباره توسعه‌دهنده و پشتیبانی

این ماژول توسط **مهندس سینا محمدی**، توسعه‌دهنده و مدرس ارشد اکوسیستم اودو در ایران و مدیر پلتفرم آموزشی **اودولرن (OdooLearn.ir)** آماده‌سازی شده است.

- **وب‌سایت رسمی**: [https://odoolearn.ir](https://odoolearn.ir)
- **کانال تلگرام رسمی**: [https://t.me/odoolearnn](https://t.me/odoolearnn)
- **شماره تماس و مشاوره**: `09910108701`
- **ایمیل پشتیبانی**: `odoolearn.ir@gmail.com`

---
*تمامی حقوق برای اودولرن و خریداران این ماژول محفوظ است.*
