> سند تاریخی: مرزهای `PRODUCT_BOUNDARIES.md` (چهار محصول مستقل) بر آن مقدم است.

# معماری هدف Voxel Studio

## تعریف و فلسفه
> **جایگزین‌شده (DEC-010، 2026-12-14):** مرز محصول‌ها در `PRODUCT_BOUNDARIES.md` است؛ «جهان واحد» دیگر هدف نیست.

Voxel Studio یک Generative Interactive Art Universe است: جهان واحدی برای کشف، دست‌کاری، ترکیب و ثبت فرم‌های دیجیتال؛ جایی که ریاضیات، هندسه، ماده، نور، حرکت و تخیل به هم متصل‌اند.

اجزای ساده از طریق رابطه و تعامل، ساختارهای پیچیده می‌سازند. فرم می‌تواند فروبپاشد، تغییر کند و بازسازی شود؛ زیبایی در سازمان‌یافتگی جمعی مکعب‌هاست.

## سه سطح محصول
- Universe: اکتشاف و کشف جهان‌ها.
- Studio: خلق، ترکیب و دست‌کاری آثار.
- Engine: هندسه، شبیه‌سازی، رندر و پلتفرم.

## لایه‌های معماری هدف
1. Experience: discovery، exploration، story، compose و capture.
2. Creative Systems: form، matter، motion، light، sound و camera.
3. Voxel Core: مختصات، شناسه‌ها، seed، state و قرارداد داده.
4. Rendering: WebGL2 فعلی، shaderها، instancing و post-processing.
5. Platform: مرورگر، ورودی، storage، export و performance.

## ماژول‌های محصول
VS-CORE (داده و هویت)، VS-FORM (هندسه مولد)، VS-MAT (متریال)، VS-LIGHT (نور)، VS-MOTION (حرکت)، VS-LIFE (رشد زیستی)، VS-DREAM (روایت)، VS-SOUND (صدا)، VS-WORLD (اکتشاف)، VS-COMPOSE (ترکیب)، VS-CAPTURE (خروجی)، VS-QUALITY (سنجش).

## مدل اثر
اثر در آینده باید به سند داده‌ای بازسازی‌پذیر تبدیل شود: schema version، شناسه، seed، هندسه، متریال، نور، حرکت، دوربین، صدا و نسخه موتور. ساختار دقیق فقط پس از ممیزی داده واقعی وارد کد شود.

## واقعیت فعلی
مخزن یک اپ اصلی HTML با WebGL2 خام دارد؛ simulation و shapes در scriptهای مستقل‌اند. Coral Studio و Dance صفحات جداگانه‌اند. آزمون‌های Node و Playwright وجود دارند. این‌ها خط مبنا هستند، نه مجوز مهاجرت خودکار.

## راهبرد
ابتدا مرزبندی منطقی و قرارداد داده را مستند کن؛ سپس قابلیت‌ها را در معماری موجود آزمایش کن. استخراج ماژول‌های واقعی، انتقال به WebGPU/Three.js یا افزودن build system فقط با RFC، بنچمارک و تأیید مالک مجاز است.
