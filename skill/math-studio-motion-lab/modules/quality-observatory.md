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
