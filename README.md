# ORBITA ENERGY
**Enterprise Intelligence & Industrial Monitoring Platform**

پلتفرم یکپارچه هوشمندی مدیریتی و پایش صنعتی برای هلدینگ انرژی سپهر.

## نسخه نمایشی
- رابط فارسی و راست‌چین، واکنش‌گرا برای دسکتاپ و موبایل
- داشبورد مرکزی هلدینگ و صفحات تخصصی تولید، پروژه، بازرگانی و صادرات (محموله‌ها و اسناد)، سرمایه انسانی و خدمات مشترک، مدیریت دارایی و تعمیرات، انرژی و بهره‌وری
- پنل پایش فرایندی پتروشیمی سبلان با زنجیره تولید متانول، وضعیت تجهیزات، کیفیت و رویدادهای شیفت
- مراکز تخصصی قابلیت اطمینان و نگهداری تجهیزات، مدیریت انرژی و یوتیلیتی، آب و محیط‌زیست و انرژی و کربن
- داشبوردهای مدیریتی و تخصصی برای ریسک، بحران، زنجیره تأمین، قراردادها، لجستیک، کیفیت، PMO و حاکمیت
- تم صنعتی تیره با آبی شب `#06172B` و زرد کهربایی `#E8B63E`؛ طراحی واکنش‌گرا برای نمایشگرهای بزرگ و موبایل
- داشبورد پروژه‌ها با مقایسه پیشرفت واقعی و برنامه، ریسک‌ها و نقاط عطف
- مرکز هشدارهای قابل جست‌وجو و فیلتر، چاپ گزارش و خروجی CSV
- صفحه معماری داده و بانک اطلاعاتی مرکزی شامل لایه‌های یکپارچه‌سازی، کاتالوگ KPI، کنترل کیفیت داده و اصول امنیت OT/IT
- سند تفصیلی معماری پیشنهادی: [docs/DATA-ARCHITECTURE.md](docs/DATA-ARCHITECTURE.md)
- مدل گردش‌کار هشدارها، مسئولیت اقدام و تشدید پیگیری: [docs/ALERT-RESPONSE-MODEL.md](docs/ALERT-RESPONSE-MODEL.md)
- مهاجرت افزودن چرخه عمر هشدارها: [database/migrations/003_alert_lifecycle.sql](database/migrations/003_alert_lifecycle.sql)
- استاندارد کنترل کیفیت داده، قرنطینه رکوردهای نامعتبر و آزمون‌های پذیرش ورود داده: [docs/DATA-QUALITY-CONTROLS.md](docs/DATA-QUALITY-CONTROLS.md)
- کاتالوگ شاخص‌ها، قرارداد داده و حاکمیت KPI: [docs/KPI-DATA-GOVERNANCE.md](docs/KPI-DATA-GOVERNANCE.md)
- مدل برنامه‌ریزی نگهداری پیشگیرانه و وضعیت سررسید PM: [docs/MAINTENANCE-PLANNING.md](docs/MAINTENANCE-PLANNING.md)
- مهاجرت ثبت برنامه‌های PM: [database/migrations/005_maintenance_plans.sql](database/migrations/005_maintenance_plans.sql)
- مدل FMEA دارایی‌ها، امتیازدهی S/O/D و پیگیری اقدامات اصلاحی: [مستند مدل](docs/ASSET-RELIABILITY-MODEL.md) و [مهاجرت ۰۰۶](database/migrations/006_asset_fmea.sql).
- تحلیل مقایسه‌ای خرابی‌ها، توقفات و شاخص غربالگری دارایی‌ها در [مدل قابلیت اطمینان](docs/ASSET-RELIABILITY-MODEL.md).
- مدل قابلیت اطمینان دارایی، تاریخچه خرابی، توقفات و تعاریف MTBF/MTTR: [docs/ASSET-RELIABILITY-MODEL.md](docs/ASSET-RELIABILITY-MODEL.md)
- مهاجرت تاریخچه خرابی دارایی‌ها: [database/migrations/004_asset_reliability.sql](database/migrations/004_asset_reliability.sql)
- مدل اولیه پایگاه داده PostgreSQL: [database/schema.sql](database/schema.sql)
- قرارداد API فقط‌خواندنی: [docs/API-CONTRACT.md](docs/API-CONTRACT.md)
- ماتریس نقش‌ها و روش تخصیص دسترسی: [docs/ROLE-ACCESS-MATRIX.md](docs/ROLE-ACCESS-MATRIX.md)
- مهاجرت افزودن RBAC به پایگاه‌های موجود: [database/migrations/002_rbac.sql](database/migrations/002_rbac.sql)
- مشخصات استاندارد OpenAPI 3.1: [api/openapi.yaml](api/openapi.yaml)
- طراحی ثبت رویدادهای امنیتی و ممیزی: [docs/AUDIT-LOG-DESIGN.md](docs/AUDIT-LOG-DESIGN.md)
- راهنمای کنترل‌شده آماده‌سازی استقرار: [docs/PRODUCTION-RUNBOOK.md](docs/PRODUCTION-RUNBOOK.md)
- راهنمای بررسی نسخه نمایشی: [docs/DEMO-USER-GUIDE.md](docs/DEMO-USER-GUIDE.md)
- چک‌لیست پذیرش نسخه نمایشی و تفکیک موارد قابل انجام از وابستگی‌های سازمانی: [docs/FINAL-ACCEPTANCE.md](docs/FINAL-ACCEPTANCE.md)
- آزمون خودکار ساختار صفحه، یکتایی شناسه‌ها، منوها و نحو JavaScript: [scripts/validate_static.py](scripts/validate_static.py)
- چک‌لیست آمادگی استقرار و موانع بهره‌برداری: [docs/DEPLOYMENT-READINESS.md](docs/DEPLOYMENT-READINESS.md)
- اسکلت اولیه Backend مبتنی بر FastAPI، احراز هویت OIDC/JWT و Docker Compose: [backend/README.md](backend/README.md)
- تمام ارقام، نمودارها و هشدارهای فعلی **شبیه‌سازی‌شده** هستند و داده واقعی هیچ شرکت یا کارخانه‌ای را نمایش نمی‌دهند.
- این نسخه به هیچ PLC، DCS، SCADA، ERP یا سامانه عملیاتی متصل نیست.

## مانیتورینگ کامل
صفحه مستقل مانیتورینگ دیواری، وضعیت شرکت‌ها، شماتیک فرایندی، تولید، انرژی، دارایی و هشدارهای نمونه را نمایش می‌دهد. تمام مقادیر نسخه فعلی شبیه‌سازی‌شده‌اند و ساعت نمایشگر تنها ساعت محلی مرورگر را نشان می‌دهد؛ اتصال زنده هنوز برقرار نیست.

## اجرا
فایل `index.html` را در مرورگر باز کنید. اجرای آزمون یکپارچگی رابط در محیط محلی نیازمند Python 3 و Node.js است: `python scripts/validate_static.py`. برای انتشار عمومی می‌توان GitHub Pages را از تنظیمات مخزن و شاخه `main` با مسیر `/ (root)` فعال کرد.

## اصول طراحی مرحله اتصال واقعی
- تفکیک شبکه‌های OT و IT و استفاده از ناحیه واسط امن (DMZ)
- دریافت داده صنعتی به‌صورت فقط‌خواندنی از درگاه کنترل‌شده
- عدم ارسال فرمان کنترلی به PLC/DCS از طریق این پلتفرم
- طراحی نقش‌محور، ثبت رویدادها، ممیزی دسترسی و مدیریت هشدارها
- تطبیق ساختار شرکت‌ها، مالکیت و KPIها با اسناد رسمی هلدینگ پیش از بهره‌برداری

## چارچوب‌های مرجع پیشنهادی
ISA-95، ISO 55000، ISO 50001 و ISO 14224؛ استفاده نهایی از هر چارچوب باید با دامنه و فرایندهای واقعی سازمان تطبیق داده شود.

---
ORBITA ENERGY · Demo build
