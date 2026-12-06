# تقویم فارسی + Google Tasks

این شاخه یک نسخهٔ جداگانه از تقویم فارسی می‌سازد که وظایف Google Tasks را کنار رویدادهای تقویم نمایش می‌دهد.

## قابلیت‌ها
- دریافت عنوان و تاریخ سررسید وظایف از Google Tasks
- نمایش وظایف انجام‌شده و انجام‌نشده با علامت و ظاهر متفاوت
- دریافت فقط‌خواندنی با مجوز `tasks.readonly`؛ برنامه هیچ درخواست ویرایش، حذف یا تکمیل وظیفه ارسال نمی‌کند
- نمایش وظایف تاریخ‌دار در روز مربوطه؛ وظایف بدون سررسید در تقویم روزانه قرار نمی‌گیرند
- شناسهٔ برنامه از نسخهٔ رسمی جداست تا نصب هم‌زمان ممکن باشد

## ساخت نسخهٔ آزمایشی
در بخش **Actions** اجرای گردش‌کار **Build Persian Calendar + Google Tasks APK**، تست‌های واحد و ساخت APK را انجام می‌دهد. خروجی در بخش **Artifacts** همان اجرا با نام `PersianCalendarTasks-debug` قرار می‌گیرد.

**وضعیت ساخت در ۶ دسامبر ۲۰۲۶: موفق.** تست‌های واحد و ساخت APK در GitHub Actions با موفقیت انجام شده‌اند. خروجی اجرا: [دریافت Artifact](https://github.com/hamidsol-app/PersianCalendar-GoogleTasks2/actions/runs/47647043434).\n\nAPK فعلی از نوع debug است و برای آزمایش نصب می‌شود؛ هنوز نسخهٔ release با کلید امضای پایدار ساخته نشده است. شناسهٔ بسته در فایل APK تأییدشده `com.byagowi.persiancalendar.tasks.debug` است. اثرانگشت SHA-1 گواهی همین APK برابر `96F10EF1261E021FA2EA7B730A63B45887EB38FD` است. این گواهی debug موقتی است و در ساخت‌های بعدی ممکن است تغییر کند؛ بنابراین برای انتشار عمومی یا به‌روزرسانی پایدار استفاده نشود.

## اتصال حساب Google
برای استفاده از Google Tasks باید Google Tasks API در یک پروژهٔ Google Cloud فعال و مجوز OAuth برای برنامهٔ Android ثبت شود. شناسهٔ بسته و SHA-1 باید متعلق به همان APK امضاشده باشند. SHA-1 نسخهٔ debug را می‌توان از گواهی داخل APK با ابزار `apksigner` استخراج کرد. برای نسخهٔ release باید از یک کلید امضای ثابت استفاده شود و اطلاعات آن فقط در GitHub Actions Secrets نگهداری شود؛ کلید خصوصی نباید در مخزن قرار گیرد.

## مبنای سورس
گردش‌کار، سورس رسمی تقویم فارسی را روی commit ثابت `b3de85061230f3c3000c09954973c079bfee7690` دریافت می‌کند و سپس Patch این شاخه را اعمال می‌کند. این کار سازگاری Patch را از تغییرات ناخواسته در آخرین نسخهٔ سورس مستقل می‌کند.

ساخت موفق، به‌تنهایی جای آزمایش نصب و اتصال واقعی حساب Google روی گوشی را نمی‌گیرد.


## فعال‌سازی اتصال Google Tasks برای APK آزمایشی

این کار باید در حساب Google Cloud مالک برنامه انجام شود؛ دسترسی GitHub به‌تنهایی مجوز ورود به حساب Google Cloud را نمی‌دهد.

1. در [Google Cloud Console](https://console.cloud.google.com/) یک پروژه بسازید یا پروژهٔ موجود را انتخاب کنید.
2. از [صفحهٔ Google Tasks API](https://console.cloud.google.com/apis/library/tasks.googleapis.com) گزینهٔ **Enable** را بزنید.
3. در [Google Auth Platform – Branding](https://console.cloud.google.com/auth/branding) نام برنامه را **Persian Calendar Tasks** بگذارید و ایمیل پشتیبانی و ایمیل تماس را ثبت کنید.
4. در بخش **Audience** برای آزمایش شخصی، نوع **External** را انتخاب کنید و حساب Google خودتان را در **Test users** اضافه کنید. اگر حساب Workspace سازمانی با نوع Internal دارید، می‌توانید Internal را انتخاب کنید.
5. در [Google Auth Platform – Clients](https://console.cloud.google.com/auth/clients) یک OAuth client با نوع **Android** بسازید و این دو مقدار را دقیقاً وارد کنید:
   - Package name: com.byagowi.persiancalendar.tasks.debug
   - SHA-1: 96:F1:0E:F1:26:1E:02:1F:A2:EA:7B:73:0A:63:B4:58:87:EB:38:FD
6. در بخش **Data Access**، در صورت نیاز scope زیر را اضافه کنید: https://www.googleapis.com/auth/tasks.readonly

پس از فعال‌سازی، APK را روی گوشی نصب کنید، برنامه را باز کنید و «اتصال Google Tasks» را بزنید. اگر پیام «Google Tasks API فعال نیست» دریافت شد، پروژهٔ انتخاب‌شده یا فعال‌سازی API را دوباره بررسی کنید.

**مهم:** این SHA-1 متعلق به APK آزمایشی همین اجرای CI است. چون هر اجرای CI از یک کلید Debug موقت استفاده می‌کند، APKهای Debug بعدی ممکن است SHA-1 دیگری داشته باشند. برای به‌روزرسانی پایدار باید یک کلید Release ثابت و امن تنظیم و APK جدید با همان کلید ساخته شود. رمز حساب Google، فایل کلید خصوصی یا کدهای پشتیبان را در GitHub یا این گفتگو ارسال نکنید.
