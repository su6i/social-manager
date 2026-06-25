<div align="center">

<img src="assets/project_logo_horizontal.jpg" width="560" alt="Social Manager">

**یک هسته، چند پلتفرم — موتوری ماژولار و افزونه‌محور برای دانلود از و انتشار در چند شبکهٔ اجتماعی.**

[English](README.md) · فارسی

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Typer](https://img.shields.io/badge/CLI-Typer-009688)
![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)
![Ruff](https://img.shields.io/badge/lint-ruff-261230?logo=ruff&logoColor=white)
![mypy](https://img.shields.io/badge/typed-mypy-2A6DB2)
![uv](https://img.shields.io/badge/deps-uv-DE5FE9)
![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)

</div>

---

## چرا این پروژه

بیشترِ اسکریپت‌های خودکارسازیِ شبکه‌های اجتماعی یک‌بارمصرف‌اند و سفت به API یک پلتفرمِ خاص چسبیده‌اند. **Social Manager** برعکس عمل می‌کند: یک پروتکلِ واحد به‌نامِ `PlatformConnector` قرارداد را تعریف می‌کند و **هر پلتفرم یک افزونهٔ مستقل** است. هسته — دانلود، فهرست‌سازی، انتشار — هرگز لازم نیست بداند با *کدام* شبکه کار می‌کند. افزودنِ پلتفرمِ جدید یعنی پیاده‌سازیِ یک پروتکل، نه دست‌زدن به هسته.

این پروژه طوری ساخته شده که **به‌اندازهٔ اجرا، خوانده هم شود**: کاملاً typed (`mypy`)، lint‌شده (`ruff`)، تست‌شده (`pytest`)، با وابستگی‌های بازتولیدپذیر (`uv`).

## چه چیزی را نشان می‌دهد

*نقشه‌ای سریع برای بازبینان — ایده‌های مهندسیِ پشتِ کد:*

- **معماریِ افزونه‌محورِ پروتکل‌گرا** — طراحیِ open/closed: توسعه بدونِ تغییرِ هسته.
- **I/O ناهم‌زمان (async)** — تلگرام (Telethon / MTProto) و Bale (Balethon).
- **یک هسته، سه پوسته** — همان منطق از طریقِ CLI (Typer)، REST API (FastAPI) و لایهٔ bot/webhook.
- **OAuth2 + REST API لینکدین** — انتشارِ برنامه‌نویسی‌شدهٔ کاروسلِ PDF، ویدئو و متن.
- **پایداری** — فهرستِ SQLite با حذفِ تکراری‌ها و جست‌وجو.
- **بهداشتِ اسرار** — هیچ اعتبارنامه یا دادهٔ شخصی در version control نیست.

## دمو

<!-- TODO: یک GIF از CLI در حالِ کار (نوارِ پیشرفتِ Rich) اضافه شود -->
> _اینجا یک GIF/اسکرین‌شات کوتاه از CLI بگذار (دانلود + نوارِ پیشرفتِ Rich). قانع‌کننده‌ترین عنصرِ یک README همین است._
>
> با [`asciinema`](https://asciinema.org/) یا [`vhs`](https://github.com/charmbracelet/vhs) ضبط کن، به GIF خروجی بگیر و در `assets/` بگذار.

## ویژگی‌ها

- **معماریِ افزونه‌ایِ ماژولار** — افزودنِ پلتفرم با پیاده‌سازیِ یک پروتکل.
- **دانلودِ محتوا** — رسانه (ویدئو، عکس، صوت، سند) از کانال‌ها.
- **انتشار در لینکدین** — کاروسلِ PDF، ویدئو یا متن از طریقِ REST API.
- **فهرستِ SQLite** — ثبتِ هر دانلود با حذفِ تکراری و جست‌وجو.
- **CLI** — فرمان‌های Typer با نوارِ پیشرفتِ Rich.
- **REST API** — سرورِ FastAPI، آمادهٔ یک Web UI و یکپارچه‌سازی‌های آینده.
- **امنیت در اولویت** — اسرار جدا در `.env`، هرگز commit نمی‌شوند.

## شروعِ سریع

```bash
# کلون و راه‌اندازی
git clone https://github.com/su6i/social-manager.git
cd social-manager
chmod +x install.sh && ./install.sh

# پیکربندیِ اعتبارنامه‌ها
cp .env.example .env          # سپس .env را با کلیدهای API خود ویرایش کن

# دانلود از یک کانالِ تلگرام
uv run python main.py download telegram --channel @channel_name

# دانلودِ یک پیامِ مشخص با لینکِ مستقیم
uv run python main.py download telegram --channel https://t.me/c/<chat_id>/<msg_id>

# وضعیت · پلتفرم‌ها · سرورِ API
uv run python main.py status
uv run python main.py platforms
uv run python main.py serve
```

### انتشار در لینکدین

```bash
uv run python main.py linkedin auth                                  # OAuth بارِ اول (مرورگر باز می‌شود)
uv run python main.py linkedin post --folder posts/01_IT_job_market --dry-run   # پیش‌نمایش
uv run python main.py linkedin post --folder posts/01_IT_job_market             # کاروسلِ PDF
uv run python main.py linkedin post --folder posts/01_IT_job_market --video /path/to/video.mp4
uv run python main.py linkedin post --folder posts/03_amir_apply                # فقط متن
```

هر پوشهٔ پست به یک فایلِ کپشن (`post.txt` / `post.linkedin.txt`) نیاز دارد و برای پستِ سندی به یک کاروسلِ PDF. توکنِ OAuth در `~/.social-manager/linkedin_token.json` ذخیره می‌شود.

### ساختِ فایل‌های پست (کاروسل + گایدهای سه‌زبانه)

PDFها **در این مخزن ساخته نمی‌شوند** — با ابزارِ بیرونیِ [`amir pdf`](https://github.com/su6i/amir-cli) از منابعِ Markdownِ پست ساخته می‌شوند. پوشهٔ پستِ سه‌زبانه شاملِ `guide.{fr,en,fa}.md` (منبعِ حقیقتِ تأییدشده) و `post.yml` (دادهٔ جلد + کاروسل) است؛ ابزار گایدها، `guide.trilingue.pdf`ِ ادغام‌شده، و `carrousel.linkedin.pdf` را می‌سازد:

```bash
amir pdf linkedin-post posts/04_sejour_master_france                 # همه چیز
amir pdf linkedin-post posts/04_sejour_master_france guide fa        # فقط گایدِ فارسی
amir pdf linkedin-post posts/04_sejour_master_france carousel        # فقط کاروسل
```

فقط PDFهای commit‌شده در لینکدین منتشر می‌شوند؛ منابعِ `.md` به‌عنوانِ منبعِ حقیقت track می‌مانند.

## معماری

```
یک هسته، چند پوسته

┌─────────────────────────────────┐
│    Core (مستقل از پلتفرم)        │
│  downloader / catalog / schemas │
└───────────────┬─────────────────┘
                │
    ┌───────────┼───────────┐
    │           │           │
┌───▼───┐  ┌───▼───┐  ┌───▼───┐
│  CLI  │  │  API  │  │  Bot  │
│ Typer │  │FastAPI│  │Webhook│
└───────┘  └───────┘  └───────┘
```

هر پلتفرم در `src/services/<platform>/connector.py` قرار دارد و پروتکلِ مشترکِ `PlatformConnector` را از هسته پیاده‌سازی می‌کند.

## پلتفرم‌ها و نقشهٔ راه

| پلتفرم    | وضعیت        | کتابخانه                    |
|-----------|--------------|-----------------------------|
| Telegram  | ✅ فعال      | Telethon (MTProto)          |
| Bale      | ✅ فعال      | Balethon (Bot API)          |
| LinkedIn  | ✅ فعال      | requests (REST API v202604) |
| YouTube   | 🔜 نقشهٔ راه | yt-dlp                      |
| Instagram | 🔜 نقشهٔ راه | —                           |
| Rubika    | 🔜 نقشهٔ راه | —                           |

## پیکربندی

- **غیرحساس** — `config.yaml` (مسیرهای ذخیره‌سازی، هم‌زمانی، لاگ).
- **اسرار** — `.env` (کلیدهای API، توکن‌ها — هرگز commit نمی‌شوند).

## توسعه

```bash
uv sync                       # نصبِ وابستگی‌های توسعه
uv run ruff check --fix .     # lint
uv run pytest tests/ -v       # تست
uv run mypy src/              # بررسیِ نوع
```

## مجوز

تحتِ **مجوزِ MIT** منتشر شده — رک. [`LICENSE`](LICENSE).
*(اگر ترجیح می‌دهی proprietary بماند، این بخش را با «source-available برای مطالعه؛ بدونِ مجوزِ استفادهٔ مجدد» جایگزین کن. ولی برای یک پروژهٔ نمونه‌کار، مجوزِ باز دعوت‌کننده‌تر است.)*

## نویسنده

**Amir Shirali Pour** ([Su6iant](https://amirshirali.com)) — پروژه‌های بیشتر و راه‌های تماس در [پروفایلِ گیت‌هابم](https://github.com/su6i).
