# M05 — Quality Observatory

## مأموریت
تبدیل کیفیت به شواهد قابل تکرار، نه قضاوت مبهم.

## دروازه‌های آزمون
1. Syntax و اجرای پایه.
2. هندسه: تعداد، finite، محدوده و deterministic.
3. شبیه‌سازی: home immutability و reconstruction.
4. Story/Dance در صورت تأثیر تغییر.
5. مرورگر: console، WebGL errors و layout.
6. موبایل: viewport، safe-area، لمس و reduced-motion.
7. عملکرد: frame time، حافظه و پایداری.
8. Visual regression با تنظیمات ثابت.

## وضعیت
PASSED / FAILED / NOT TESTED / BLOCKED. وضعیت نامعلوم هرگز PASSED نیست.

## بنچمارک
commit، دستگاه، سیستم‌عامل، مرورگر، viewport، DPR، renderer، seed، شکل، تعداد ذرات، پروفایل، warm-up، تعداد تکرار و median/p95 ثبت شوند.

Software GL برای smoke test مفید است، اما نماینده GPU واقعی یا عملکرد گوشی نیست. Playwright جای مشاهده انسانی کیفیت هنری را نمی‌گیرد.

## گزارش بصری خودکار
پس از ثبت شش صحنه، `tests/visual_report.py` یک گزارش HTML در `artifacts/visual/index.html` می‌سازد. گزارش:
- وجود و سلامت اولیه‌ی شش PNG را بررسی می‌کند.
- ابعاد واقعی PNG را با viewport ثبت‌شده در manifest تطبیق می‌دهد.
- SHA-256، حجم فایل و فراداده‌ی هر صحنه را ثبت می‌کند.
- در صورت صحنه‌ی تکراری/مفقود، تصویر نامعتبر، خطای مرورگر یا عدم تطابق ابعاد، CI را متوقف می‌کند.

این گزارش ابزار ممیزی و مرور انسانی است؛ به‌تنهایی نمره‌ی زیبایی تولید نمی‌کند و screenshot diff داور هنری نیست.

## مقایسه‌ی بصری A/B
`tests/visual_ab.py` دو capture را فقط در صورت تطابق renderer، صحنه، viewport، DPR، شکل و وضعیت شبیه‌سازی مقایسه می‌کند. شش تصویر باید موجود، معتبر و هم‌اندازه با viewport ثبت‌شده در manifest باشند؛ manifest ناقص، خطای مرورگر یا ناسازگاری داده‌ها مقایسه را متوقف می‌کند.

نمونه‌ی اجرا:
```bash
python tests/visual_ab.py --before artifacts/before --after artifacts/after --out artifacts/visual-ab
```

گزارش شامل تصویر کنارهمی، اختلاف خام تقویت‌شده، میانگین اختلاف مطلق RGB و نسبت پیکسل‌های تغییرکرده بالاتر از آستانه است (پیش‌فرض ۸ از ۲۵۵). این معیارها فقط محل و اندازه‌ی تغییر را نشان می‌دهند؛ بهبود هنری را امتیازدهی نمی‌کنند. مرور انسانی هر شش صحنه الزامی است. آزمون مصنوعی `tests/visual_ab_selftest.py` مسیر موفق و ردشدن تصویر ناسازگار با viewport را کنترل می‌کند.
