# تحقیق
سؤال فنی مشخص بساز، دو عبارت متفاوت جست‌وجو کن و کد واقعی را بخوان، نه فقط README. مجوز نامشخص یعنی کدی کپی نشود. برای هر منبع ثبت کن: لینک، فایل‌های خوانده‌شده، مجوز، محدودیت، تصمیم (ADOPT/PROTOTYPE/INSPIRED/DEFER/REJECT). اگر صفحه‌ای باز نشد همین را بنویس.
تحقیق برای رفع باگ ساده لازم نیست.

## نامزدهای بررسی‌نشده (کد و مجوزشان دیده نشده)
- https://github.com/PSCactux/fluid-particles
- https://github.com/wonjyou/morphing-particle-swarm
- https://github.com/parag-labs/gpu-flock
- https://github.com/m2-md/webgl2-instanced-particles
- https://github.com/bkmashiro/creative-lab

## بررسی‌شده (۲۰۲۶-۱۲)
- PSCactux/fluid-particles (MIT) `src/sim/grid.ts`: counting-sort grid. REJECT: در Node فقط ۰ تا ۴٪ سریع‌تر؛ روی گوشی سنجیده نشده.
- parag-labs/gpu-flock (MIT) `DESIGN.md`: شبیه‌سازی WebGPU. DEFER تا اندازه‌گیری روی گوشی CPU را گلوگاه نشان دهد.
- wonjyou/morphing-particle-swarm (مجوز دیده نشد): فقط ایده‌ی تنوع شکل؛ کدی کپی نشد.
- gasingh/surfaceViz (بدون LICENSE): فقط فهرست سطوح؛ فرمول‌ها مستقل نوشته شدند.
