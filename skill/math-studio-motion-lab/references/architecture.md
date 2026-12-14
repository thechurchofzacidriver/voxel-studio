# ساختار نسخه‌ی ۷
- `MotionSim`: `create`, `step` (گام ۱/۶۰), `burst`, `reform`, `poke`, `morph`, `scatter`, `blast`.
- حالت‌ها: FORMED ← PRE ← EXPLODE ← DISPERSED ← REFORM ← FORMED.
- `MathShapes.make(kind,n)`: menger، sierpinski، bulb، coral (space colonization از Coral Studio)، lorenz. خروجی `home,t,voxel`؛ کش می‌شود.
- هندسه: `surface(f)` (نمونه‌برداری یکنواخت در مساحت)، `solid(verts)` (وجه‌ها خودکار، ۴۰٪ مکعب روی یال)، `tube`، `implicit` (TPMS)، `superN` (ابرشکل با seed). شکل تازه را به انتهای `SHAPES` بیفزای تا لینک‌های اشتراک نشکنند، و در `GROUPS` ثبتش کن.
- اندازه‌ی مکعب در خانه برای فرکتال‌ها از `geo.homeGrow` می‌آید و در پرواز بزرگ‌تر می‌شود.
- تعداد مکعب: ۳۱۳۶ (شش هسته به بالا) یا ۱۶۰۰؛ وضوح رندر با فریم‌ریت تطبیق می‌کند (`adapt`).
- اشتراک: `#s=<shape>&m=<mood>`، PNG و کلیپ ۸ ثانیه‌ای (`MediaRecorder`) با Web Share.
- PWA: `manifest.webmanifest`، `sw.js` (فایل‌های خود: اول شبکه). با هر انتشار بزرگ نام کش را عوض کن.

## کارهای باز
- سنجش روی آیفون و اندروید واقعی (WebKit آزموده نشده)
- حسگر کج‌کردن گوشی، «شکل امروز»، کشف‌ها
- فرکتال‌های Raymarch واقعی Coral Studio در حالت بازی (روی موبایل سنگین‌اند؛ اول اندازه بگیر)

## Story mode (v8)
- `<script id="story">`: pure. `Story.compose(scene,n,seed)` → exactly n cubes (position, colour, size, glow, tag, pivot, birth time). `BEATS` holds the Persian script: `w` = tap/hold/mash/watch, `t` = seconds before a watcher is carried on.
- Runtime (`TL`): own spring motion and camera, halo point pass, idle signals (max 3), endless seeded dreams, idle peek in free play (max 2 per session). The simulation and `home[]` are untouched.
- Keep it invitational: signals never guilt the player, and skip is always visible.
- Checks: `node scripts/check_story.js`; `scripts/story_flow.py` runs from the repo's `tests/` folder.

## وضعیت پس از جداسازی (2026-12-15)
- `index.html` بازی، `story.html` داستان (`<script id="story">`)، `dance.html` رقص، `studio.html` و `coral-studio.html` استودیو. یادداشت‌های بالا درباره‌ی idle peek و اشتراک runtime دیگر معتبر نیستند.
- بازی: پالت خودکار می‌چرخد، حال‌وهوا با هر پنج کشف عوض می‌شود؛ بسته‌ی مرحله می‌تواند `design.palette|mood|burst` را تعیین کند.
