# استودیو جنبشی ریاضی · Voxel

یک بازی هنری تعاملی: هزاران مکعب ریز که سطح‌های ریاضی، فرکتال‌ها و مرجان می‌سازند، با لمس پراکنده می‌شوند و دقیق سر جایشان برمی‌گردند. یک فایل HTML، WebGL2 خام، بدون build.

## بازی
- نگه داشتن: جمع شدن انرژی؛ رها کردن: انفجار
- کشیدن: رد و گرداب · دو انگشت: چرخاندن و زوم
- `☰`: ۴۵ شکل در چهار گروه (فرکتال‌ها، احجام، سطوح، منحنی‌ها) و ابرشکل تصادفی، شمارنده‌ی کشف، ارسال تصویر، ضبط کلیپ، استودیو

## نصب روی گوشی
بعد از انتشار روی یک نشانی HTTPS:
- **آیفون:** در Safari باز کنید ← Share ← Add to Home Screen
- **اندروید:** در Chrome باز کنید ← منو ← Install app / Add to Home screen

## اجرای محلی
```
python3 -m http.server 8000
```

## انتشار با GitHub Pages
Settings ← Pages ← Deploy from a branch ← `main` / root

## آزمون
```
python3 tests/check.py index.html         # شبیه‌سازی (Node)
python3 tests/check_shapes.py index.html  # فرکتال‌ها (Node)
python3 tests/browser.py                  # نمای موبایل (Playwright)
```

## پوشه‌ها
- `index.html` بازی
- `coral-studio.html` استودیوی فرکتال و مرجان (Raymarching و Path Tracing؛ روی گوشی سنگین است)
- `skill/` اسکیل `math-studio-motion-lab` (مبنای آن `index.html` همین ریپو است)

## وضعیت
در Chromium با ابعاد گوشی و رندر نرم‌افزاری آزموده شده. روی آیفون و اندروید واقعی هنوز سنجیده نشده.
