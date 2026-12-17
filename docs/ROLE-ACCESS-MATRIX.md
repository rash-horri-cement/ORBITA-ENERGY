# ORBITA ENERGY — نقش‌ها و تخصیص دسترسی

**وضعیت:** طراحی اجرایی اولیه؛ تخصیص واقعی کاربران باید با تأیید مالک سامانه و امنیت اطلاعات انجام شود.

## ماتریس مجوزها

| نقش | مجوزها |
|---|---|
| holding_admin | همه حوزه‌های فقط‌خواندنی در دامنه هلدینگ |
| company_manager | همه حوزه‌های فقط‌خواندنی در شرکت تخصیص‌یافته |
| operations | تولید، کیفیت، انرژی، هشدارها، تجهیزات |
| maintenance | تجهیزات، دستورکار تعمیرات، هشدارها |
| commerce | محموله‌ها، KPIهای تجاری، ساختار سازمان |
| people_analyst | آمار تجمیعی نیروی انسانی |
| auditor | ساختار سازمان، KPIها، هشدارها |

## قواعد دامنه
- تخصیص با `company_id` و `site_id` در `user_role_scopes` ثبت می‌شود.
- هر دو مقدار NULL فقط برای دسترسی سراسری هلدینگ مجاز است و باید تأیید مکتوب داشته باشد.
- `company_id` بدون `site_id` یعنی دامنه کل شرکت.
- هر دو مقدار برای تخصیص سایت مشخص استفاده می‌شوند.
- نسخه فعلی API فقط تخصیص کل شرکت/هلدینگ را فعال کرده است. دسترسی site-only تا زمان اعمال فیلتر سایت روی تمام endpointها عمداً رد می‌شود.
- مجوز توکن OIDC و مجوز ثبت‌شده در دیتابیس هر دو لازم‌اند؛ هیچ‌کدام به‌تنهایی کافی نیستند.
- کاربران غیرفعال یا فاقد تخصیص مجوز، دسترسی نمی‌گیرند.

## گردش کار تخصیص کاربر
1. از ارائه‌دهنده OIDC مقدار دقیق `iss` و `sub` را از توکن معتبر و مورد تأیید دریافت کنید.
2. کاربر را در `app_users` با همان issuer و subject ثبت کنید.
3. نقش از جدول `roles` انتخاب شود؛ نقش جدید را بدون بازبینی ماتریس مجوز ایجاد نکنید.
4. شناسه شرکت/سایت را از ساختار تأییدشده سازمان بردارید.
5. تخصیص را در `user_role_scopes` ثبت کنید.
6. مجوزهای لازم در توکن OIDC را برای همان کاربر فعال کنید.
7. با حساب همان کاربر، دسترسی مجاز و غیرمجاز را آزمایش کنید و نتیجه را ثبت کنید.

## الگوی SQL برای DBA
این نمونه عمداً از placeholder استفاده می‌کند و نباید بدون جایگزینی مقادیر تأییدشده اجرا شود:

```sql
BEGIN;

INSERT INTO app_users(identity_provider, subject_id, display_name, is_active)
VALUES ('https://OIDC-ISSUER/', 'OIDC-SUBJECT', 'User display name', TRUE)
ON CONFLICT(identity_provider, subject_id)
DO UPDATE SET display_name = EXCLUDED.display_name, is_active = TRUE;

INSERT INTO user_role_scopes(user_id, role_id, company_id, site_id)
SELECT u.id, r.id, 'COMPANY-UUID'::uuid, NULL
FROM app_users u
JOIN roles r ON r.role_code = 'company_manager'
WHERE u.identity_provider = 'https://OIDC-ISSUER/'
  AND u.subject_id = 'OIDC-SUBJECT'
ON CONFLICT DO NOTHING;

COMMIT;
```

برای تخصیص سایت، `site_id` و `company_id` هر دو باید شناسه معتبر و متعلق به یکدیگر باشند. برای نقش `holding_admin` هر دو ستون دامنه فقط در صورت تأیید رسمی NULL می‌مانند.

## کنترل‌های لازم
- بازبینی دوره‌ای تخصیص‌ها و حذف دسترسی افراد جداشده.
- عدم استفاده از حساب مشترک.
- عدم درج توکن، رمز یا اطلاعات شخصی در مخزن.
- ثبت رخدادهای اعطا/لغو دسترسی در فرآیند مدیریت تغییر.
- آزمون منفی: کاربر شرکت A نباید داده شرکت B را دریافت کند.
