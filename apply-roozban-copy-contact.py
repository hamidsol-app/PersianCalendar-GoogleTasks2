from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")

fa = root / "shared/src/androidMain/res/values-fa/strings.xml"
source = fa.read_text(encoding="utf-8")
summary = """با فعال‌کردن این گزینه، رویدادهای تقویم شخصیِ موجود در تقویم دستگاه در روزهای مربوط نمایش داده می‌شوند. اگر رویدادها دیده نمی‌شوند، در تنظیمات Google Calendar گزینهٔ «Share Google Calendar data with other apps» را نیز فعال کنید.

این برنامه رویدادهای شخصی را در فضای داخلی خود ذخیره نمی‌کند و امکان ویرایش یا حذف رویدادهای موجود را از داخل برنامه ارائه نمی‌دهد. برای افزودن رویداد، به برنامهٔ تقویم دستگاه هدایت می‌شوید تا رویداد در همان تقویم ثبت شود.

بنابراین محل ذخیره‌سازی و همگام‌سازی رویدادها، برنامه و حساب تقویمی است که در دستگاه استفاده می‌کنید؛ نه برنامهٔ تقویم فارسی. برای مشاهدهٔ رویدادها در دستگاهی دیگر، باید همان حساب تقویم روی دستگاه دوم نیز اضافه شده باشد و همگام‌سازی آن فعال باشد. در صورت تعویض دستگاه، صرفاً نصب این برنامه برای بازیابی رویدادها کافی نیست. لطفاً از حساب و محل ذخیره‌سازی رویدادهای خود اطمینان حاصل کنید."""
pattern = r'(<string\s+name="show_device_calendar_events_summary">).*?(</string>)'
updated, count = re.subn(pattern, lambda m: m.group(1) + summary + m.group(2), source, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not locate show_device_calendar_events_summary resource")
fa.write_text(updated, encoding="utf-8")

utils = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/about/Utils.kt"
source = utils.read_text(encoding="utf-8")
old = 'val email = "persian-calendar-admin@googlegroups.com"'
if source.count(old) != 1:
    raise SystemExit("Upstream maintainer email changed; refusing to overwrite it")
# Keep the upstream developers' original support address intact. Roozban's
# separate support address is added by apply-roozban-branding.py.
print("Updated the personal-calendar explanation; preserved upstream maintainer email.")
