"""Builds the finalized Pick with Ira editorial creator portfolio, SEO blog & /picks/ Link-in-Bio hub into site/public/.

Run:  python site/build_site.py
"""
import html
import json
import shutil
import sys
import urllib.parse
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
CONTENT = ROOT / "content"
PUBLIC = ROOT / "public"
ASSETS_SRC = PROJECT / "assets"


def load(name):
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def write_page(rel, body):
    out = PUBLIC / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")


def load_font(size, bold=True):
    for p in (
        ASSETS_SRC / "fonts" / ("Poppins-ExtraBold.ttf" if bold else "Poppins-SemiBold.ttf"),
        ASSETS_SRC / "fonts" / "Poppins-Bold.ttf",
        Path("C:/Windows/Fonts/segoeuib.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
    ):
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def build_brand_images(site, posts):
    """Generates favicons, OG social card (1200x630), optimized lifestyle portraits, and clean 1200x630 post covers."""
    out_assets = PUBLIC / "assets"
    covers_dir = out_assets / "covers"
    ira_dir = out_assets / "ira"
    out_assets.mkdir(parents=True, exist_ok=True)
    covers_dir.mkdir(parents=True, exist_ok=True)
    ira_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy Ira primary portrait + generate crisp favicons
    ira_src = None
    for cand in (PROJECT / "avatar" / "ira" / "profile.png", PROJECT / "avatar" / "ira" / "master.jpg"):
        if cand.exists():
            ira_src = cand
            break
    if ira_src:
        ira_im = Image.open(ira_src).convert("RGB")
        # Crisp web-optimized main portrait
        ira_web = ira_im.copy()
        ira_web.thumbnail((960, 960), Image.Resampling.LANCZOS)
        ira_web.save(out_assets / "ira.png", "PNG", optimize=True)
        for sz, fname in [(64, "favicon.png"), (180, "apple-touch-icon.png")]:
            sq = ImageOps.fit(ira_im, (sz, sz), Image.Resampling.LANCZOS).convert("RGBA")
            mask = Image.new("L", (sz, sz), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, sz, sz), fill=255)
            sq.putalpha(mask)
            sq.save(out_assets / fname, "PNG")
        ImageOps.fit(ira_im, (48, 48), Image.Resampling.LANCZOS).save(
            PUBLIC / "favicon.ico", format="ICO", sizes=[(48, 48), (32, 32), (16, 16)]
        )

    # 2. Copy & optimize all Ira lifestyle lookbook photos for fast 4G loading
    life_src = ASSETS_SRC / "lifestyle"
    if life_src.exists():
        for jpg in sorted(life_src.glob("*.jpg")):
            im = Image.open(jpg).convert("RGB")
            im.thumbnail((960, 1200), Image.Resampling.LANCZOS)
            im.save(ira_dir / jpg.name, "JPEG", quality=88, optimize=True, progressive=True)

    # 3. Copy pre-rendered editorial OG Home card if available, otherwise synthesize clean fallback
    brand_og = ASSETS_SRC / "brand" / "og-home.png"
    if brand_og.exists():
        shutil.copy2(brand_og, out_assets / "og-home.png")
    else:
        og = Image.new("RGB", (1200, 630), (250, 247, 242))
        draw = ImageDraw.Draw(og)
        draw.rectangle([0, 0, 1200, 14], fill=(185, 67, 24))
        draw.text((68, 150), "Pick with Ira", font=load_font(68, True), fill=(24, 20, 17))
        draw.text((68, 242), "Indian Home & Kitchen Buying Guides", font=load_font(34, True), fill=(17, 94, 89))
        og.save(out_assets / "og-home.png", "PNG", optimize=True)

    # 4. Generate clean 1200x630 editorial covers for all blog posts
    fallback_bg = ASSETS_SRC / "images" / "bg-clean-counter.jpg"
    cover_map = {}
    for p in posts:
        short_id = p.get("short_id", "")
        src = ASSETS_SRC / "images" / f"{short_id}.jpg"
        if not src.exists():
            src = fallback_bg
        if src and src.exists():
            im = ImageOps.fit(Image.open(src).convert("RGB"), (1200, 630), Image.Resampling.LANCZOS)
            im = ImageEnhance.Contrast(im).enhance(1.06)
            im = ImageEnhance.Color(im).enhance(1.07)
            overlay = Image.new("RGBA", (1200, 630), (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay)
            for y in range(470, 630):
                alpha = int(155 * ((y - 470) / 160))
                od.line([(0, y), (1200, y)], fill=(20, 16, 13, alpha))
            badge_text = f"{p['series'].upper()}  |  {p['price_range'].replace('₹', 'Rs.')}"
            f_badge = load_font(22, True)
            bb = od.textbbox((0, 0), badge_text, font=f_badge)
            bw, bh = bb[2] - bb[0] + 36, bb[3] - bb[1] + 20
            od.rounded_rectangle([32, 32, 32 + bw, 32 + bh], radius=99, fill=(17, 94, 89, 232))
            od.text((50 - bb[0], 42 - bb[1]), badge_text, font=f_badge, fill=(255, 255, 255, 255))
            wm = "pickwithira.com"
            f_wm = load_font(22, False)
            wb = od.textbbox((0, 0), wm, font=f_wm)
            od.text((1200 - (wb[2] - wb[0]) - 36, 578), wm, font=f_wm, fill=(255, 255, 255, 225))
            out = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
            dst = covers_dir / f"{p['slug']}.jpg"
            out.save(dst, "JPEG", quality=88, optimize=True, progressive=True)
            cover_map[p["slug"]] = f"/assets/covers/{p['slug']}.jpg"
    return cover_map


CSS = """
:root{
  --bg:#faf7f2;
  --paper:#ffffff;
  --sand:#f2ebe0;
  --ink:#181411;
  --ink-soft:#3d352f;
  --muted:#6b6058;
  --line:rgba(24,20,17,.10);
  --line-strong:rgba(24,20,17,.18);
  --brand:#b94318;
  --brand-dark:#923210;
  --brand-soft:#fce9de;
  --teal:#115e59;
  --teal-soft:#dff4f1;
  --gold:#b45309;
  --serif:'Playfair Display',Georgia,'Times New Roman',serif;
  --sans:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI','Noto Sans Devanagari',sans-serif;
  --radius:22px;
  --shadow-sm:0 4px 18px rgba(24,20,17,.04);
  --shadow-md:0 18px 46px rgba(24,20,17,.08);
  --shadow-lg:0 28px 70px rgba(24,20,17,.14);
}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{
  font-family:var(--sans);
  background:var(--bg);
  color:var(--ink);
  line-height:1.72;
  -webkit-font-smoothing:antialiased;
  text-rendering:optimizeLegibility;
}
img{max-width:100%;display:block}
a{color:var(--brand);text-decoration:none;transition:color .18s ease}
a:hover{color:var(--brand-dark)}
.wrap{max-width:1160px;margin:0 auto;padding:0 24px}
@media(max-width:640px){.wrap{padding:0 16px}}

/* ===== HEADER ===== */
header{
  background:rgba(250,247,242,.86);
  backdrop-filter:blur(16px);
  -webkit-backdrop-filter:blur(16px);
  border-bottom:1px solid var(--line);
  position:sticky;top:0;z-index:40;
}
.nav{display:flex;justify-content:space-between;align-items:center;padding-top:15px;padding-bottom:15px;gap:16px;flex-wrap:wrap}
.logo{display:flex;align-items:center;gap:12px;color:var(--ink)}
.logo:hover{color:var(--ink)}
.logo img{width:42px;height:42px;border-radius:50%;object-fit:cover;border:2px solid var(--brand);box-shadow:0 4px 12px rgba(185,67,24,.2)}
.logo-text{display:flex;flex-direction:column;line-height:1.08}
.logo-name{font-family:var(--serif);font-size:21px;font-weight:700;letter-spacing:-.3px}
.logo-sub{font-size:11px;font-weight:600;color:var(--muted);letter-spacing:.6px;text-transform:uppercase}
.nav-links{display:flex;gap:22px;font-size:14px;font-weight:600;flex-wrap:wrap;align-items:center}
.nav-links a{color:var(--ink-soft);position:relative;padding:4px 0}
.nav-links a:hover,.nav-links a.active{color:var(--brand)}
.nav-links a.active::after{content:"";position:absolute;left:0;right:0;bottom:-2px;height:2px;background:var(--brand);border-radius:2px}
.nav-cta{
  background:var(--ink);color:#fff !important;padding:9px 18px !important;border-radius:999px;
  font-size:13px;font-weight:700;letter-spacing:.1px;box-shadow:0 6px 18px rgba(24,20,17,.16);
  transition:transform .18s ease,background .18s ease;
}
.nav-cta:hover{background:var(--brand);transform:translateY(-1px)}
.nav-cta::after{display:none !important}

/* ===== BUTTONS & EYEBROWS ===== */
.eyebrow{
  display:inline-flex;align-items:center;gap:8px;
  font-size:12px;font-weight:700;letter-spacing:1.4px;text-transform:uppercase;
  color:var(--brand);background:var(--brand-soft);padding:6px 14px;border-radius:999px;margin-bottom:18px;
}
.eyebrow.dark{background:rgba(255,255,255,.10);color:#fde68a}
.eyebrow.teal{background:var(--teal-soft);color:var(--teal)}
.btn{
  display:inline-flex;align-items:center;justify-content:center;gap:8px;
  padding:12px 22px;border-radius:999px;font-weight:700;font-size:14px;
  border:1px solid var(--line-strong);background:var(--paper);color:var(--ink);
  cursor:pointer;transition:all .2s cubic-bezier(.22,1,.36,1);white-space:nowrap;
}
.btn:hover{transform:translateY(-2px);box-shadow:0 10px 24px rgba(24,20,17,.08);color:var(--ink)}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff;box-shadow:0 10px 26px rgba(185,67,24,.28)}
.btn.primary:hover{background:var(--brand-dark);border-color:var(--brand-dark);color:#fff}
.btn.dark{background:var(--ink);border-color:var(--ink);color:#fff}
.btn.dark:hover{background:#2d2622;color:#fff}
.btn.teal{background:var(--teal);border-color:var(--teal);color:#fff}
.btn.teal:hover{background:#0d4c48;color:#fff}
.btn.wa{background:#15803d;border-color:#15803d;color:#fff}
.btn.ghost-light{background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.22);color:#fff}
.btn.ghost-light:hover{background:rgba(255,255,255,.16);color:#fff}
.cta-row{display:flex;gap:12px;flex-wrap:wrap;align-items:center}

/* ===== EDITORIAL HOME HERO ===== */
.hero-ed{
  padding:56px 0 64px;
  display:grid;
  grid-template-columns:1.12fr 0.88fr;
  gap:54px;
  align-items:center;
}
@media(max-width:900px){.hero-ed{grid-template-columns:1fr;gap:38px;padding:34px 0 42px}}
.hero-ed h1{
  font-family:var(--serif);
  font-size:54px;
  line-height:1.09;
  font-weight:700;
  letter-spacing:-1.1px;
  color:var(--ink);
  margin-bottom:20px;
}
.hero-ed h1 em{font-style:italic;color:var(--brand);font-weight:600}
@media(max-width:900px){.hero-ed h1{font-size:38px}}
@media(max-width:480px){.hero-ed h1{font-size:33px}}
.hero-lead{font-size:17px;color:var(--ink-soft);max-width:540px;margin-bottom:28px;line-height:1.76}
.hero-metrics{
  display:grid;grid-template-columns:repeat(3,1fr);gap:18px;
  margin-top:34px;padding-top:26px;border-top:1px solid var(--line);max-width:540px;
}
@media(max-width:520px){.hero-metrics{grid-template-columns:1fr 1fr;gap:14px}}
.metric-v{font-family:var(--serif);font-size:28px;font-weight:700;color:var(--ink);line-height:1.1}
.metric-l{font-size:12px;font-weight:600;color:var(--muted);margin-top:4px}

.hero-visual{position:relative;padding:12px 0 28px 28px}
@media(max-width:900px){.hero-visual{padding:0;max-width:460px;margin:0 auto}}
.hero-main-frame{
  position:relative;border-radius:180px 180px 28px 28px;overflow:hidden;
  border:6px solid #fff;box-shadow:var(--shadow-lg);aspect-ratio:4/5;background:var(--sand);
}
.hero-main-frame img{width:100%;height:100%;object-fit:cover;object-position:center top}
.hero-inset{
  position:absolute;left:-14px;bottom:8px;width:154px;border-radius:20px;overflow:hidden;
  border:5px solid #fff;box-shadow:var(--shadow-md);aspect-ratio:4/5;background:#fff;
  transition:transform .28s ease;
}
.hero-inset:hover{transform:translateY(-4px) rotate(-1deg)}
.hero-inset img{width:100%;height:100%;object-fit:cover}
@media(max-width:520px){.hero-inset{width:116px;left:-4px;bottom:-8px}}
.hero-float-pill{
  position:absolute;right:14px;bottom:4px;
  background:rgba(255,255,255,.96);backdrop-filter:blur(10px);
  border:1px solid var(--line);border-radius:16px;padding:11px 15px;
  box-shadow:var(--shadow-md);max-width:215px;
}
.hero-float-pill strong{display:block;font-size:13px;color:var(--ink)}
.hero-float-pill span{font-size:12px;color:var(--teal);font-weight:700}
@media(max-width:520px){.hero-float-pill{right:8px;bottom:-10px;top:auto;padding:9px 12px}}

/* ===== DARK EDITORIAL MISSION MANIFESTO ===== */
.mission-band{
  background:radial-gradient(circle at 85% 20%,#2d231c 0%,#181411 65%);
  color:#f5efe6;
  border-radius:30px;
  padding:56px 52px;
  margin:24px 0 64px;
  box-shadow:var(--shadow-lg);
  position:relative;overflow:hidden;
}
@media(max-width:760px){.mission-band{padding:34px 22px;border-radius:22px;margin:16px 0 44px}}
.mission-top{display:grid;grid-template-columns:1.15fr .85fr;gap:40px;align-items:end;margin-bottom:40px}
@media(max-width:860px){.mission-top{grid-template-columns:1fr;gap:20px}}
.mission-quote{
  font-family:var(--serif);
  font-size:34px;line-height:1.25;font-weight:600;letter-spacing:-.5px;color:#fff;
}
.mission-quote em{color:#f59e0b;font-style:italic}
@media(max-width:640px){.mission-quote{font-size:25px}}
.mission-copy{font-size:15px;color:#d6cdc3;line-height:1.78}
.mission-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
@media(max-width:820px){.mission-grid{grid-template-columns:1fr}}
.m-card{
  background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.10);
  border-radius:20px;padding:24px;transition:background .2s ease,transform .2s ease;
}
.m-card:hover{background:rgba(255,255,255,.08);transform:translateY(-2px)}
.m-num{font-family:var(--serif);font-size:24px;color:#f59e0b;font-weight:700;margin-bottom:8px}
.m-card h3{font-size:17px;color:#fff;margin-bottom:8px;font-weight:700}
.m-card p{font-size:14px;color:#c7bdb2;line-height:1.68}

/* ===== FEATURED SPOTLIGHT ("YE NAHI, YE LO") ===== */
.spotlight{
  background:var(--paper);border:1px solid var(--line);border-radius:28px;
  overflow:hidden;box-shadow:var(--shadow-md);
  display:grid;grid-template-columns:1.05fr .95fr;margin:0 0 64px;
}
@media(max-width:860px){.spotlight{grid-template-columns:1fr}}
.spot-media{position:relative;min-height:340px;background:#181411}
.spot-media img{width:100%;height:100%;object-fit:cover}
.spot-tag{
  position:absolute;left:22px;bottom:22px;background:rgba(24,20,17,.85);color:#fde68a;
  font-size:11px;font-weight:800;letter-spacing:1.2px;text-transform:uppercase;
  padding:7px 14px;border-radius:999px;backdrop-filter:blur(8px);
}
.spot-body{padding:42px 40px;display:flex;flex-direction:column;justify-content:center}
@media(max-width:640px){.spot-body{padding:26px 20px}}
.spot-body h2{font-family:var(--serif);font-size:32px;line-height:1.2;margin-bottom:14px;letter-spacing:-.4px}
.spot-body p{color:var(--muted);font-size:15px;margin-bottom:20px}
.spot-pair{display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-bottom:24px}
@media(max-width:520px){.spot-pair{grid-template-columns:1fr}}
.sp-box{padding:14px 16px;border-radius:14px;font-size:13px;line-height:1.55}
.sp-box.bad{background:#fef2f2;border:1px solid #fecaca;color:#7f1d1d}
.sp-box.good{background:#f0fdfa;border:1px solid #99f6e4;color:#115e59}
.sp-box strong{display:block;font-size:11px;letter-spacing:.9px;text-transform:uppercase;margin-bottom:4px}

/* ===== SECTION HEADERS & GUIDES ===== */
.sec-head{display:flex;justify-content:space-between;align-items:flex-end;gap:18px;flex-wrap:wrap;margin:10px 0 22px}
.sec-head h2{font-family:var(--serif);font-size:36px;line-height:1.15;letter-spacing:-.5px;color:var(--ink)}
@media(max-width:640px){.sec-head h2{font-size:28px}}
.sec-sub{font-size:14px;color:var(--muted);max-width:440px}

.filter-bar{
  background:var(--paper);border:1px solid var(--line);border-radius:18px;
  padding:14px 16px;margin:0 0 24px;display:flex;gap:12px;flex-wrap:wrap;
  align-items:center;justify-content:space-between;box-shadow:var(--shadow-sm);
}
.search-in{
  flex:1;min-width:230px;padding:11px 16px;border:1px solid var(--line-strong);
  border-radius:12px;font-size:14px;font-family:inherit;outline:none;background:var(--bg);
}
.search-in:focus{border-color:var(--brand);background:#fff}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{
  padding:8px 15px;border-radius:999px;border:1px solid var(--line);background:var(--bg);
  font-size:13px;font-weight:700;color:var(--ink-soft);cursor:pointer;transition:all .16s ease;
}
.chip:hover{border-color:var(--brand);color:var(--brand)}
.chip.on{background:var(--ink);border-color:var(--ink);color:#fff}

.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(320px,1fr));gap:24px}
.card{
  background:var(--paper);border:1px solid var(--line);border-radius:20px;overflow:hidden;
  display:flex;flex-direction:column;justify-content:space-between;
  box-shadow:var(--shadow-sm);transition:transform .22s cubic-bezier(.22,1,.36,1),box-shadow .22s ease;
}
.card:hover{transform:translateY(-5px);box-shadow:var(--shadow-md)}
.card-img{width:100%;height:175px;object-fit:cover;background:var(--sand)}
.card-body{padding:18px 20px 20px;display:flex;flex-direction:column;flex:1;justify-content:space-between}
.meta{display:flex;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--muted);margin-bottom:10px;align-items:center}
.pill{background:var(--sand);padding:4px 10px;border-radius:999px;font-weight:700;color:var(--ink-soft);font-size:11px}
.pill.series{background:var(--teal-soft);color:var(--teal)}
.card h3{font-family:var(--serif);font-size:21px;line-height:1.3;margin-bottom:8px;letter-spacing:-.2px}
.card h3 a{color:var(--ink)}
.card h3 a:hover{color:var(--brand)}
.card p{font-size:14px;color:var(--muted);margin-bottom:16px;line-height:1.65}
.card-foot{display:flex;justify-content:space-between;align-items:center;font-size:13px;font-weight:700;padding-top:14px;border-top:1px solid var(--line)}

/* ===== BEYOND REVIEWS LIFESTYLE STRIP (HOME) ===== */
.life-preview{margin:72px 0 64px}
.life-strip{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin-top:24px}
@media(max-width:900px){.life-strip{grid-template-columns:repeat(2,1fr)}}
@media(max-width:480px){.life-strip{grid-template-columns:1fr 1fr;gap:12px}}
.life-tile{
  position:relative;border-radius:22px;overflow:hidden;aspect-ratio:4/5;
  box-shadow:var(--shadow-sm);background:var(--sand);display:block;
}
.life-tile:nth-child(even){margin-top:24px}
@media(max-width:900px){.life-tile:nth-child(even){margin-top:0}}
.life-tile img{width:100%;height:100%;object-fit:cover;transition:transform .5s cubic-bezier(.22,1,.36,1)}
.life-tile:hover img{transform:scale(1.05)}
.life-cap{
  position:absolute;inset:auto 0 0 0;padding:42px 16px 16px;
  background:linear-gradient(180deg,transparent 0%,rgba(24,20,17,.88) 100%);
  color:#fff;
}
.life-cap span{display:block;font-size:11px;letter-spacing:1.1px;text-transform:uppercase;color:#fde68a;font-weight:700;margin-bottom:2px}
.life-cap strong{font-size:14px;font-weight:700;line-height:1.3}

/* ===== COMMUNITY REQUEST BANNER ===== */
.req-box{
  background:linear-gradient(135deg,#fff7ed 0%,#f2ebe0 100%);
  border:1px solid var(--line);border-radius:28px;padding:44px 42px;
  display:flex;justify-content:space-between;align-items:center;gap:28px;flex-wrap:wrap;
  margin:40px 0 20px;
}
@media(max-width:640px){.req-box{padding:28px 20px}}
.req-box h2{font-family:var(--serif);font-size:30px;line-height:1.2;margin-bottom:8px}
.req-box p{color:var(--ink-soft);max-width:560px;font-size:15px}

/* ===== ABOUT IRA EDITORIAL STORY & LOOKBOOK ===== */
.about-hero{
  padding:48px 0 56px;
  display:grid;grid-template-columns:.92fr 1.08fr;gap:56px;align-items:center;
}
@media(max-width:900px){.about-hero{grid-template-columns:1fr;gap:32px;padding:28px 0 36px}}
.about-portrait{
  position:relative;border-radius:28px;overflow:hidden;border:6px solid #fff;
  box-shadow:var(--shadow-lg);aspect-ratio:4/5;background:var(--sand);
}
.about-portrait img{width:100%;height:100%;object-fit:cover}
.about-badge{
  position:absolute;left:18px;bottom:18px;background:rgba(24,20,17,.84);color:#fff;
  backdrop-filter:blur(10px);padding:10px 16px;border-radius:14px;font-size:13px;font-weight:600;
}
.about-letter h1{
  font-family:var(--serif);font-size:50px;line-height:1.08;letter-spacing:-1px;margin-bottom:20px;
}
.about-letter h1 em{color:var(--brand);font-style:italic}
@media(max-width:640px){.about-letter h1{font-size:36px}}
.about-letter p{font-size:16px;color:var(--ink-soft);margin-bottom:16px;line-height:1.82}
.sig{
  font-family:var(--serif);font-style:italic;font-size:28px;color:var(--brand);
  margin-top:18px;display:block;
}

.values-grid{display:grid;grid-template-columns:repeat(2,1fr);gap:20px;margin:28px 0 64px}
@media(max-width:720px){.values-grid{grid-template-columns:1fr}}
.val-card{
  background:var(--paper);border:1px solid var(--line);border-radius:22px;padding:28px;
  box-shadow:var(--shadow-sm);
}
.val-tag{font-size:12px;font-weight:800;letter-spacing:1.2px;text-transform:uppercase;color:var(--teal);margin-bottom:8px}
.val-card h3{font-family:var(--serif);font-size:23px;margin-bottom:10px;line-height:1.25}
.val-card p{font-size:14.5px;color:var(--muted);line-height:1.72}

/* Lookbook Masonry Grid */
.lookbook{
  display:grid;grid-template-columns:repeat(3,1fr);gap:22px;margin:26px 0 64px;
}
@media(max-width:900px){.lookbook{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.lookbook{grid-template-columns:1fr}}
.lb-item{
  background:var(--paper);border:1px solid var(--line);border-radius:22px;overflow:hidden;
  box-shadow:var(--shadow-sm);cursor:pointer;
  transition:transform .24s cubic-bezier(.22,1,.36,1),box-shadow .24s ease;
}
.lb-item:hover{transform:translateY(-6px);box-shadow:var(--shadow-md)}
.lb-img-wrap{position:relative;aspect-ratio:4/5;overflow:hidden;background:var(--sand)}
.lb-img-wrap img{width:100%;height:100%;object-fit:cover;transition:transform .5s ease}
.lb-item:hover .lb-img-wrap img{transform:scale(1.04)}
.lb-mood{
  position:absolute;bottom:14px;left:14px;background:rgba(24,20,17,.86);color:#fff;
  font-size:11px;font-weight:800;letter-spacing:.9px;text-transform:uppercase;
  padding:6px 12px;border-radius:999px;backdrop-filter:blur(6px);
}
.lb-body{padding:18px 20px}
.lb-body h3{font-family:var(--serif);font-size:20px;margin-bottom:6px;line-height:1.25}
.lb-body p{font-size:13.5px;color:var(--muted);line-height:1.6}

/* Editorial Lightbox */
.lightbox{
  position:fixed;inset:0;background:rgba(20,16,13,.90);backdrop-filter:blur(10px);
  display:none;align-items:center;justify-content:center;z-index:100;padding:24px;
}
.lightbox.open{display:flex}
.lightbox-card{
  max-width:540px;width:100%;background:#1f1a17;border-radius:24px;overflow:hidden;
  border:1px solid rgba(255,255,255,.14);box-shadow:0 32px 80px rgba(0,0,0,.6);position:relative;
}
.lightbox-card img{width:100%;max-height:72vh;object-fit:cover}
.lightbox-cap{padding:18px 22px;color:#f5efe6}
.lightbox-cap strong{display:block;font-family:var(--serif);font-size:22px;margin-bottom:4px}
.lightbox-cap span{font-size:14px;color:#c7bdb2}
.lb-close{
  position:absolute;top:14px;right:14px;width:40px;height:40px;border-radius:50%;
  border:none;background:rgba(24,20,17,.8);color:#fff;font-size:22px;cursor:pointer;
}

/* Process Timeline on About */
.steps{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin:24px 0 60px}
@media(max-width:900px){.steps{grid-template-columns:repeat(2,1fr)}}
@media(max-width:520px){.steps{grid-template-columns:1fr}}
.step{background:var(--paper);border:1px solid var(--line);border-radius:20px;padding:22px}
.step-n{
  width:38px;height:38px;border-radius:12px;background:var(--brand-soft);color:var(--brand);
  font-weight:800;font-size:15px;display:flex;align-items:center;justify-content:center;margin-bottom:14px;
}
.step h3{font-size:16px;margin-bottom:6px}
.step p{font-size:13.5px;color:var(--muted);line-height:1.6}

/* ===== BLOG ARTICLES & /PICKS/ HUB ===== */
article.post{
  background:var(--paper);border:1px solid var(--line);border-radius:24px;
  padding:40px;margin:28px 0;box-shadow:var(--shadow-sm);
}
@media(max-width:640px){article.post{padding:20px;border-radius:18px}}
.crumb{font-size:13px;color:var(--muted);margin-bottom:12px}
.hero-banner{width:100%;max-height:380px;object-fit:cover;border-radius:18px;margin:16px 0 22px;border:1px solid var(--line)}
.jump-nav{
  display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 22px;padding:12px 14px;
  background:var(--bg);border:1px solid var(--line);border-radius:14px;font-size:13px;font-weight:700;align-items:center;
}
.jump-nav a{color:var(--ink);background:#fff;border:1px solid var(--line);padding:6px 12px;border-radius:999px}
.jump-nav a:hover{border-color:var(--brand);color:var(--brand)}
article.post h1{font-family:var(--serif);font-size:36px;line-height:1.18;margin-bottom:14px;letter-spacing:-.5px}
@media(max-width:640px){article.post h1{font-size:26px}}
article.post h2{font-family:var(--serif);font-size:25px;margin:32px 0 12px;letter-spacing:-.2px}
.intro{font-size:17px;color:var(--ink-soft);margin:14px 0 22px;line-height:1.78}
.tbl-wrap{overflow-x:auto;margin:14px 0;border-radius:14px;border:1px solid var(--line)}
table.cmp{width:100%;border-collapse:collapse;font-size:14px;min-width:520px}
table.cmp th,table.cmp td{padding:13px 15px;border-bottom:1px solid var(--line);border-right:1px solid var(--line);text-align:left;vertical-align:top}
table.cmp th{background:var(--sand);font-weight:800}
td.bad{background:#fef2f2;color:#7f1d1d}
td.good{background:#f0fdfa;color:#115e59;font-weight:600}
ul.chk{padding-left:20px;margin:10px 0}
ul.chk li{margin:10px 0;color:var(--ink-soft)}
.verdict{background:var(--brand-soft);border-left:5px solid var(--brand);border-radius:16px;padding:20px 22px;margin:24px 0}
.verdict strong{display:block;color:var(--brand);margin-bottom:5px;font-size:15px}
.stores{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:16px 0}
.store-card{border:1px solid var(--line);border-radius:16px;padding:18px;background:var(--bg);display:flex;flex-direction:column;justify-content:space-between;gap:14px}
.store-name{font-size:11px;font-weight:800;text-transform:uppercase;color:var(--teal);letter-spacing:.7px}
.store-label{font-size:14px;font-weight:700;color:var(--ink)}
.share-row{display:flex;gap:10px;flex-wrap:wrap;margin:22px 0;padding-top:18px;border-top:1px solid var(--line)}
.faq{border-top:1px solid var(--line);padding:16px 0}
.faq h3{font-size:16px;margin-bottom:6px}
.faq p{font-size:14px;color:var(--muted)}
.note-box{background:var(--sand);border-radius:14px;padding:16px 18px;font-size:13px;color:var(--muted);margin-top:24px}

.pick-row{
  background:var(--paper);border:1px solid var(--line);border-radius:22px;padding:22px;margin:18px 0;
  display:grid;grid-template-columns:240px 1fr;gap:24px;align-items:center;box-shadow:var(--shadow-sm);
}
@media(max-width:720px){.pick-row{grid-template-columns:1fr}}
.pick-row img{width:100%;height:150px;object-fit:cover;border-radius:14px}

.sticky-cta{display:none}
@media(max-width:720px){
  .sticky-cta{
    display:flex;position:fixed;bottom:0;left:0;right:0;
    background:rgba(255,255,255,.97);border-top:1px solid var(--line);
    padding:10px 16px;z-index:45;justify-content:space-between;align-items:center;gap:10px;
    box-shadow:0 -8px 24px rgba(24,20,17,.08);
  }
  body.has-sticky{padding-bottom:70px}
}

/* ===== FOOTER ===== */
footer{border-top:1px solid var(--line);margin-top:64px;padding:38px 0 48px;font-size:13px;color:var(--muted);background:var(--paper)}
.foot-row{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px}
.foot-brand{font-family:var(--serif);font-size:18px;color:var(--ink);font-weight:700}
.foot-links{display:flex;gap:16px;flex-wrap:wrap;font-weight:600}
.foot-links a{color:var(--ink-soft)}
.foot-links a:hover{color:var(--brand)}
.foot-disc{margin-top:16px;padding-top:16px;border-top:1px solid var(--line);font-size:12.5px;line-height:1.65;color:var(--muted)}
"""


def shell(site, title, description, canonical, content_html, ld_json=None, active="", og_image=None, og_type="website", body_class="", extra_foot=""):
    ld_tags = ""
    if ld_json:
        for block in (ld_json if isinstance(ld_json, list) else [ld_json]):
            ld_tags += f'<script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>\n'
    og_img = og_image or f"{site['base_url']}/assets/og-home.png"
    p_verify = f'<meta name="p:domain_verify" content="{esc(site["pinterest_verify"])}">\n' if site.get("pinterest_verify") else ""
    cuelinks_tag = ""
    if site.get("cuelinks_pub_id"):
        pid = esc(site["cuelinks_pub_id"])
        cuelinks_tag = (
            f"<script type=\"text/javascript\">var cId='{pid}';"
            "(function(d,t){var s=document.createElement('script');s.type='text/javascript';s.async=true;"
            "s.src=(document.location.protocol=='https:'?'https://cdn0.cuelinks.com/js/':'http://cdn0.cuelinks.com/js/')+'cuelinksv2.js';"
            "document.getElementsByTagName('body')[0].appendChild(s);})();</script>"
        )
    return f"""<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
{p_verify}<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<link rel="icon" type="image/png" href="/assets/favicon.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="manifest" href="/manifest.json">
<link rel="alternate" type="application/rss+xml" title="{esc(site['name'])} RSS" href="/feed.xml">
<meta name="theme-color" content="#b94318">
<meta property="og:type" content="{esc(og_type)}">
<meta property="og:site_name" content="{esc(site['name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_img)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{esc(og_img)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@600;700&family=Playfair+Display:ital,wght@0,600;0,700;1,600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style>
{ld_tags}</head>
<body class="{esc(body_class)}">
<header>
  <div class="wrap nav">
    <a class="logo" href="/">
      <img src="/assets/ira.png" alt="Ira — Pick with Ira" width="42" height="42">
      <span class="logo-text">
        <span class="logo-name">{esc(site['name'])}</span>
        <span class="logo-sub">Honest Indian Home Picks</span>
      </span>
    </a>
    <nav class="nav-links">
      <a href="/" class="{'active' if active=='home' else ''}">Home</a>
      <a href="/picks/" class="{'active' if active=='picks' else ''}">Top ₹999 Picks</a>
      <a href="/#guides">Guides</a>
      <a href="/about/" class="{'active' if active=='about' else ''}">About Ira</a>
      <a class="nav-cta" href="{esc(site['youtube'])}" target="_blank" rel="noopener">Watch Shorts ↗</a>
    </nav>
  </div>
</header>
<main class="wrap">
{content_html}
</main>
{extra_foot}
<footer>
  <div class="wrap">
    <div class="foot-row">
      <div>
        <div class="foot-brand">{esc(site['name'])}</div>
        <div style="margin-top:3px">{esc(site['handle'])} · {esc(site['niche'])}</div>
      </div>
      <div class="foot-links">
        <a href="/picks/">Top Picks</a>
        <a href="/about/">About Ira</a>
        <a href="/disclosure/">Disclosure</a>
        <a href="/privacy/">Privacy</a>
        <a href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube</a>
        <a href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram</a>
        <a href="https://www.pinterest.com/pickwithira/" target="_blank" rel="noopener">Pinterest</a>
      </div>
    </div>
    <div class="foot-disc">{esc(site['disclosure'])}</div>
  </div>
</footer>
{cuelinks_tag}
</body>
</html>"""


def build():
    site = load("site.json")
    posts = load("posts.json")
    affiliates = load("affiliates.json")

    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    (PUBLIC / "assets").mkdir(parents=True, exist_ok=True)

    cover_map = build_brand_images(site, posts)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # Series filter chips + guide cards
    series_list = []
    for p in posts:
        if p["series"] not in series_list:
            series_list.append(p["series"])

    chips_html = '<button class="chip on" data-series="ALL">All Guides (' + str(len(posts)) + ')</button>'
    for s in series_list:
        chips_html += f'<button class="chip" data-series="{esc(s)}">{esc(s)}</button>'

    cards = ""
    for p in posts:
        cov = cover_map.get(p["slug"], "/assets/og-home.png")
        search_blob = f"{p['title']} {p['summary']} {p['category']} {p['series']} {p.get('keyword','')}".lower()
        cards += f"""
        <article class="card" data-series="{esc(p['series'])}" data-search="{esc(search_blob)}">
          <a href="/blog/{esc(p['slug'])}/">
            <img class="card-img" src="{esc(cov)}" alt="{esc(p['title'])}" width="1200" height="630" loading="lazy">
          </a>
          <div class="card-body">
            <div>
              <div class="meta">
                <span class="pill series">{esc(p['series'])}</span>
                <span class="pill">{esc(p['price_range'])}</span>
                <span>{esc(p['read_min'])} min read</span>
              </div>
              <h3><a href="/blog/{esc(p['slug'])}/">{esc(p['title'])}</a></h3>
              <p>{esc(p['summary'])}</p>
            </div>
            <div class="card-foot">
              <span style="color:var(--muted);font-weight:600">{esc(p['category'])}</span>
              <a href="/blog/{esc(p['slug'])}/">Read Honest Guide →</a>
            </div>
          </div>
        </article>"""

    feat = posts[0]
    feat_cov = cover_map.get(feat["slug"], "/assets/og-home.png")

    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": site["name"],
            "url": site["base_url"],
            "description": site["tagline"],
            "sameAs": [site["youtube"], site["instagram"], "https://www.pinterest.com/pickwithira/"],
        },
        {
            "@context": "https://schema.org",
            "@type": "Person",
            "name": "Ira Sharma",
            "alternateName": "Pick with Ira",
            "url": f"{site['base_url']}/about/",
            "image": f"{site['base_url']}/assets/ira.png",
            "sameAs": [site["youtube"], site["instagram"], "https://www.pinterest.com/pickwithira/"],
        },
    ]

    filter_js = """
<script>
(function(){
  const input = document.getElementById('q');
  const chips = document.querySelectorAll('.chip');
  const cards = document.querySelectorAll('.card[data-series]');
  const empty = document.getElementById('no-match');
  let active = 'ALL';
  function apply(){
    const term = (input.value || '').trim().toLowerCase();
    let shown = 0;
    cards.forEach(c => {
      const okS = active === 'ALL' || c.dataset.series === active;
      const okT = !term || c.dataset.search.includes(term);
      c.style.display = (okS && okT) ? '' : 'none';
      if (okS && okT) shown++;
    });
    empty.style.display = shown === 0 ? 'block' : 'none';
  }
  input.addEventListener('input', apply);
  chips.forEach(ch => ch.addEventListener('click', () => {
    chips.forEach(x => x.classList.remove('on'));
    ch.classList.add('on');
    active = ch.dataset.series;
    apply();
  }));
})();
</script>"""

    home_html = f"""
    <section class="hero-ed">
      <div>
        <span class="eyebrow">Independent Indian Home &amp; Kitchen Curator</span>
        <h1>Har ₹999 ki keemat hoti hai. Main sirf <em>Sahi Pick</em> batati hoon.</h1>
        <p class="hero-lead">Namaste, main Ira hoon. Glossy ads aur fake 5-star ratings ke shor se door, main Indian kitchens aur gharon ke liye roz kaam aane wali cheezein material grade, kamiyon aur real durability ke saath compare karti hoon — Amazon, Flipkart, Myntra aur Meesho ek saath.</p>
        <div class="cta-row">
          <a class="btn primary" href="/picks/">Explore Top ₹999 Picks →</a>
          <a class="btn" href="/about/">Meet Ira &amp; Her Mission</a>
        </div>
        <div class="hero-metrics">
          <div>
            <div class="metric-v">₹999</div>
            <div class="metric-l">Strict Practical Cap</div>
          </div>
          <div>
            <div class="metric-v">4 Apps</div>
            <div class="metric-l">Side-by-Side Compare</div>
          </div>
          <div>
            <div class="metric-v">Cons 1st</div>
            <div class="metric-l">Zero Paid Brand Hype</div>
          </div>
        </div>
      </div>

      <div class="hero-visual">
        <div class="hero-main-frame">
          <img src="/assets/ira.png" alt="Ira Sharma — Pick with Ira" width="960" height="960" loading="eager">
        </div>
        <a href="/about/" class="hero-inset" aria-label="Meet Ira at her creator desk">
          <img src="/assets/ira/ira-laptop-candid.jpg" alt="Ira researching product specs at her laptop" loading="eager">
        </a>
        <div class="hero-float-pill">
          <strong>Seedhi Sachai, Bina Bakwaas</strong>
          <span>✓ Verified Material Checks</span>
        </div>
      </div>
    </section>

    <section class="mission-band">
      <div class="mission-top">
        <div>
          <span class="eyebrow dark">Ira's Mission · Helping Indian Homes Buy Smarter</span>
          <div class="mission-quote">"Online har product 4.5 star dikhta hai — jab tak woh 2 mahine mein <em>jang pakad kar</em> ya <em>haldi se peela pad kar</em> kachre mein na chala jaye."</div>
        </div>
        <p class="mission-copy">Hum sabne kabhi na kabhi ₹199–₹499 ki sasti dikhne wali cheez mangwayi hai jo ek monsoon bhi nahi tikti. Pick with Ira ka mission simple hai: har Indian parivar ke saal ke ₹10,000+ galat purchases par barbad hone se bachana — seedhi, eemaandar buying guides ke saath.</p>
      </div>
      <div class="mission-grid">
        <div class="m-card">
          <div class="m-num">01</div>
          <h3>Material Sachai Pehle</h3>
          <p>Sirf photo nahi — 304 stainless steel vs painted iron, BPA-free #5 PP vs brittle plastic, aur borosilicate vs normal glass ka asli fark batati hoon.</p>
        </div>
        <div class="m-card">
          <div class="m-num">02</div>
          <h3>Kamiyaan Pehle, Taareef Baad Mein</h3>
          <p>Har guide mein sabse pehle likha hota hai ki kis product se door rehna hai aur kya galti log karte hain — taaki aapka paisa safe rahe.</p>
        </div>
        <div class="m-card">
          <div class="m-num">03</div>
          <h3>Ek App Par Mehenga Kyun?</h3>
          <p>Wahi steel dabba ya oil bottle ek app par ₹599 aur doosre par ₹349 mein milti hai. Har guide mein Amazon, Flipkart, Myntra &amp; Meesho ek saath milte hain.</p>
        </div>
      </div>
    </section>

    <section class="spotlight">
      <div class="spot-media">
        <img src="{esc(feat_cov)}" alt="{esc(feat['title'])}" loading="lazy">
        <span class="spot-tag">Featured Verdict · Most Read</span>
      </div>
      <div class="spot-body">
        <span class="eyebrow teal" style="margin-bottom:12px">{esc(feat['series'])} · {esc(feat['price_range'])}</span>
        <h2>{esc(feat['title'])}</h2>
        <p>{esc(feat['summary'])}</p>
        <div class="spot-pair">
          <div class="sp-box bad">
            <strong>✗ Ye Mat Lo</strong>
            {esc(feat['compare'][0]['bad'])}
          </div>
          <div class="sp-box good">
            <strong>✓ Ira Ka Sahi Pick</strong>
            {esc(feat['compare'][0]['good'])}
          </div>
        </div>
        <div class="cta-row">
          <a class="btn primary" href="/blog/{esc(feat['slug'])}/">Poora Comparison Padhein →</a>
          <a class="btn" href="/picks/">4 Stores Price Check</a>
        </div>
      </div>
    </section>

    <div class="sec-head" id="guides">
      <div>
        <span class="eyebrow" style="margin-bottom:10px">Research-Backed Guides</span>
        <h2>Latest Buying Guides &amp; Honest Checks</h2>
      </div>
      <p class="sec-sub">Har YouTube Short aur Instagram Reel ki poori written guide, 4-point checklist aur direct price links yahan hain.</p>
    </div>

    <div class="filter-bar">
      <input id="q" class="search-in" type="search" placeholder="Search karein: steel, sink, oil, masala, spatula, fridge..." aria-label="Search guides">
      <div class="chips">{chips_html}</div>
    </div>

    <section class="grid">{cards}</section>
    <p id="no-match" style="display:none;text-align:center;padding:36px;color:var(--muted)">Koi matching guide nahi mili — koi aur keyword try karein.</p>
    {filter_js}

    <section class="life-preview">
      <div class="sec-head">
        <div>
          <span class="eyebrow" style="margin-bottom:10px">Behind The Brand</span>
          <h2>Beyond the Reviews — Meet Ira</h2>
        </div>
        <a class="btn dark" href="/about/">Read Ira's Full Story &amp; Lookbook →</a>
      </div>
      <div class="life-strip">
        <a href="/about/#lookbook" class="life-tile">
          <img src="/assets/ira/ira-glam-pose.jpg" alt="Ira twilight terrace evening look" loading="lazy">
          <div class="life-cap"><span>Evening Unwind</span><strong>Beyond the Camera</strong></div>
        </a>
        <a href="/about/#lookbook" class="life-tile">
          <img src="/assets/ira/ira-laptop-candid.jpg" alt="Ira writing buying guides on laptop" loading="lazy">
          <div class="life-cap"><span>Desk Mode</span><strong>Research &amp; Scripts</strong></div>
        </a>
        <a href="/about/#lookbook" class="life-tile">
          <img src="/assets/ira/ira-hills.jpg" alt="Ira with chai in Himachal hills" loading="lazy">
          <div class="life-cap"><span>Hills &amp; Chai</span><strong>Weekend Reset</strong></div>
        </a>
        <a href="/about/#lookbook" class="life-tile">
          <img src="/assets/ira/ira-garden.jpg" alt="Ira in her sunlit morning terrace garden" loading="lazy">
          <div class="life-cap"><span>Morning Peace</span><strong>Terrace Garden</strong></div>
        </a>
      </div>
    </section>

    <section class="req-box">
      <div>
        <span class="eyebrow" style="margin-bottom:10px">Community Requests</span>
        <h2>Agla Honest Check Kis Product Ka Chahiye?</h2>
        <p>Koi bhi ₹999 ke andar ka kitchen ya room item kharidne se pehle confusion hai? YouTube ya Instagram par comment karo — sabse zyada poocha gaya item agle video &amp; guide mein cover hoga.</p>
      </div>
      <div class="cta-row">
        <a class="btn primary" href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube @pickwithira ↗</a>
        <a class="btn" href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram DM / Reels ↗</a>
      </div>
    </section>
    """
    write_page(
        "index.html",
        shell(site, f"{site['name']} — Honest Indian Home & Kitchen Picks Under ₹999",
              site["tagline"], f"{site['base_url']}/", home_html, home_ld, active="home"),
    )

    # Dedicated /picks/ Hub Page
    pick_rows = ""
    for p in posts:
        slug = p["slug"]
        cov = cover_map.get(slug, "/assets/og-home.png")
        btns = "".join(
            f"<a class='btn {'teal' if idx==0 else ''}' href='{esc(s['url'])}' target='_blank' rel='nofollow sponsored noopener'>{esc(s['store'])} ↗</a>"
            for idx, s in enumerate(affiliates.get(slug, []))
        )
        pick_rows += f"""
        <div class="pick-row">
          <a href="/blog/{esc(slug)}/"><img src="{esc(cov)}" alt="{esc(p['title'])}" loading="lazy"></a>
          <div>
            <div class="meta">
              <span class="pill series">{esc(p['series'])}</span>
              <span class="pill">{esc(p['price_range'])}</span>
              <span>{esc(p['category'])}</span>
            </div>
            <h2 style="font-family:var(--serif);font-size:23px;margin:4px 0 8px"><a href="/blog/{esc(slug)}/" style="color:var(--ink)">{esc(p['title'])}</a></h2>
            <p style="font-size:14.5px;color:var(--muted);margin-bottom:16px"><strong>Ira ka Pick:</strong> {esc(p['verdict'])}</p>
            <div class="cta-row">
              {btns}
              <a class="btn" href="/blog/{esc(slug)}/">Full Guide →</a>
            </div>
          </div>
        </div>"""

    picks_html = f"""
    <section style="padding:38px 0 12px">
      <span class="eyebrow">Link-in-Bio Quick Hub · Updated Weekly</span>
      <h1 style="font-family:var(--serif);font-size:40px;line-height:1.14;margin-bottom:12px">Ira ke Top ₹999 Home &amp; Kitchen Picks</h1>
      <p style="color:var(--muted);max-width:720px;font-size:16px">YouTube Shorts ya Instagram Reels mein jo product dekha, uske Amazon, Flipkart, Myntra aur Meesho options seedhe yahan compare karein.</p>
    </section>
    {pick_rows}
    <div class="note-box"><strong>Affiliate Note:</strong> {esc(site['disclosure'])}</div>
    """
    write_page(
        "picks/index.html",
        shell(site, f"Top ₹999 Sahi Picks | {site['name']}",
              "Pick with Ira ke sabhi video products ek jagah — Amazon, Flipkart, Myntra aur Meesho price comparison under ₹999.",
              f"{site['base_url']}/picks/", picks_html, active="picks"),
    )

    # Blog post pages
    sitemap_entries = [
        (f"{site['base_url']}/", today, "1.0"),
        (f"{site['base_url']}/picks/", today, "0.9"),
        (f"{site['base_url']}/about/", today, "0.8"),
        (f"{site['base_url']}/disclosure/", today, "0.5"),
        (f"{site['base_url']}/privacy/", today, "0.4"),
    ]
    rss_items = []

    for p in posts:
        slug = p["slug"]
        url = f"{site['base_url']}/blog/{slug}/"
        cov_rel = cover_map.get(slug, "/assets/og-home.png")
        cov_abs = f"{site['base_url']}{cov_rel}"
        sitemap_entries.append((url, p["date"], "0.8"))
        rss_items.append(
            f"  <item>\n"
            f"    <title>{esc(p['title'])}</title>\n"
            f"    <link>{esc(url)}</link>\n"
            f"    <guid>{esc(url)}</guid>\n"
            f"    <description>{esc(p['meta_description'])}</description>\n"
            f"  </item>"
        )

        rows = "".join(
            f"<tr><td><strong>{esc(c['aspect'])}</strong></td><td class='bad'>{esc(c['bad'])}</td><td class='good'>{esc(c['good'])}</td></tr>"
            for c in p["compare"]
        )
        chk = "".join(f"<li>{esc(x)}</li>" for x in p["checklist"])
        store_cards = "".join(
            f"<div class='store-card'><div><div class='store-name'>{esc(s['store'])}</div>"
            f"<div class='store-label'>{esc(s['label'])}</div></div>"
            f"<a class='btn teal' href='{esc(s['url'])}' target='_blank' rel='nofollow sponsored noopener'>Price Check Karein →</a></div>"
            for s in affiliates.get(slug, [])
        )
        faqs_html = "".join(f"<div class='faq'><h3>{esc(f['q'])}</h3><p>{esc(f['a'])}</p></div>" for f in p["faqs"])
        others = [o for o in posts if o["slug"] != slug][:3]
        rel_cards = "".join(
            f"<article class='card'><a href='/blog/{esc(o['slug'])}/'><img class='card-img' src='{esc(cover_map.get(o['slug'], '/assets/og-home.png'))}' alt='{esc(o['title'])}' loading='lazy'></a>"
            f"<div class='card-body'><div><div class='meta'><span class='pill series'>{esc(o['series'])}</span>"
            f"<span class='pill'>{esc(o['price_range'])}</span></div>"
            f"<h3><a href='/blog/{esc(o['slug'])}/'>{esc(o['title'])}</a></h3></div>"
            f"<div class='card-foot'><span>{esc(o['category'])}</span><a href='/blog/{esc(o['slug'])}/'>Padhein →</a></div></div></article>"
            for o in others
        )
        wa_text = urllib.parse.quote(f"{p['title']} — Poori guide dekhein: {url}")

        ld_blocks = [
            {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": p["title"],
                "description": p["meta_description"],
                "datePublished": p["date"],
                "dateModified": p["date"],
                "author": {"@type": "Person", "name": "Ira Sharma"},
                "publisher": {"@type": "Organization", "name": site["name"], "logo": {"@type": "ImageObject", "url": f"{site['base_url']}/assets/ira.png"}},
                "mainEntityOfPage": url,
                "image": cov_abs,
            },
            {
                "@context": "https://schema.org",
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                    for f in p["faqs"]
                ],
            },
            {
                "@context": "https://schema.org",
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{site['base_url']}/"},
                    {"@type": "ListItem", "position": 2, "name": "Top Picks", "item": f"{site['base_url']}/picks/"},
                    {"@type": "ListItem", "position": 3, "name": p["title"], "item": url},
                ],
            },
        ]

        body = f"""
        <article class="post">
          <div class="crumb"><a href="/">Home</a> › <a href="/picks/">{esc(p['category'])}</a> › {esc(p['series'])}</div>
          <div class="meta">
            <span class="pill series">{esc(p['series'])}</span>
            <span class="pill">{esc(p['price_range'])}</span>
            <span>Updated: {esc(p['date'])}</span>
            <span>{esc(p['read_min'])} min read</span>
          </div>
          <h1>{esc(p['title'])}</h1>
          <img class="hero-banner" src="{esc(cov_rel)}" alt="{esc(p['title'])}" width="1200" height="630" loading="eager">

          <div class="jump-nav">
            <span>Jump to:</span>
            <a href="#compare">Comparison</a>
            <a href="#checklist">4-Point Check</a>
            <a href="#verdict">Ira ka Pick</a>
            <a href="#compare-prices">Price Compare ↓</a>
            <a href="#faq">FAQ</a>
          </div>

          <p class="intro">{esc(p['intro'])}</p>

          <h2 id="compare">Ye Nahi vs Ye Lo — Seedha Comparison</h2>
          <div class="tbl-wrap">
            <table class="cmp">
              <tr><th>Point</th><th>Ye Mat Lo</th><th>Ye Sahi Pick Hai</th></tr>
              {rows}
            </table>
          </div>

          <h2 id="checklist">Kharidne Se Pehle Ye 4 Cheezein Check Karein</h2>
          <ul class="chk">{chk}</ul>

          <div class="verdict" id="verdict">
            <strong>Ira ka Sahi Pick</strong>
            {esc(p['verdict'])}
          </div>

          <h2 id="compare-prices">Price Compare Karein (Amazon · Flipkart · Myntra · Meesho)</h2>
          <div class="stores">{store_cards}</div>

          <h2 id="faq">Aksar Poochhe Jaane Wale Sawaal (FAQ)</h2>
          {faqs_html}

          <div class="share-row">
            <a class="btn wa" href="https://wa.me/?text={wa_text}" target="_blank" rel="noopener">WhatsApp par Share Karein</a>
            <button class="btn" onclick="navigator.clipboard&&navigator.clipboard.writeText(location.href);this.textContent='Link Copied!'">Link Copy Karein</button>
            <a class="btn" href="/picks/">Saare ₹999 Picks Dekhein →</a>
          </div>

          <div class="note-box">
            <strong>Transparency Note:</strong> {esc(site['disclosure'])} Short video dekhne ke liye
            <a href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube @pickwithira</a> ya
            <a href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram @pickwithira</a> par aayein.
          </div>
        </article>

        <div class="sec-head"><h2>Aur Useful Kitchen Guides</h2></div>
        <section class="grid">{rel_cards}</section>
        """

        sticky = f"""
        <div class="sticky-cta">
          <div style="font-size:13px;font-weight:700;line-height:1.25">{esc(p['price_range'])}<br><span style="font-weight:500;color:var(--muted)">4 Stores Compare</span></div>
          <a class="btn teal" href="#compare-prices">Price Check Karein ↓</a>
        </div>"""

        write_page(
            f"blog/{slug}/index.html",
            shell(site, f"{p['title']} | {site['name']}", p["meta_description"], url, body, ld_blocks,
                  og_image=cov_abs, og_type="article", body_class="has-sticky", extra_foot=sticky),
        )

    # ===== WORLD-CLASS ENGAGING ABOUT IRA PAGE =====
    lookbook_items = [
        (
            "/assets/ira/ira-glam-pose.jpg",
            "Evening Unwind",
            "Beyond the Camera & Checklists",
            "Kaam aur shoots ke baad thodi si shaam ki hawa, quiet golden twilight aur khud ke liye time — kyunki achha taste sirf kitchen tak seemit nahi hota.",
        ),
        (
            "/assets/ira/ira-laptop-candid.jpg",
            "Desk Mode",
            "Jahan Har Honest Guide Likhi Jaati Hai",
            "Subah ki coffee, khula hua laptop aur notebook — 1-star aur 3-star reviews padhkar asli flaws dhundhna mera sabse important daily kaam hai.",
        ),
        (
            "/assets/ira/ira-kitchen.jpg",
            "My Testing Corner",
            "Asli Indian Kitchen Reality Check",
            "Haldi ke daag, monsoon ki nami, gas ke paas garmi — har masala dabba, oil bottle aur steel container pehle Indian daily use ke hisaab se parakhti hoon.",
        ),
        (
            "/assets/ira/ira-hills.jpg",
            "Hills & Chai",
            "Himachal Sunset & Garam Chai",
            "Jab lagatar edits aur comparisons se dimaag thak jaye, pahadon ki thandi hawa aur ek garam ceramic cup chai sab reset kar deti hai.",
        ),
        (
            "/assets/ira/ira-garden.jpg",
            "Sunday Morning",
            "Terrace Garden, Tulsi & Bougainvillea",
            "Ghar sirf mehenge decor se sundar nahi banta — subah ki dhoop, mitti ke gamle aur clean organized corners usmein sukoon laate hain.",
        ),
        (
            "/assets/ira/ira-glam.jpg",
            "Slow Afternoons",
            "Quiet Café Window, Coffee & New Ideas",
            "Naye week ke topics, aap logon ke comments aur agla ₹999 ka kaunsa product sach mein worth-it hai — dhoop aur iced coffee ke saath yahin se best ideas aate hain.",
        ),
    ]

    lb_html = ""
    for src, mood, heading, desc in lookbook_items:
        lb_html += f"""
        <figure class="lb-item" data-src="{esc(src)}" data-title="{esc(heading)}" data-desc="{esc(desc)}">
          <div class="lb-img-wrap">
            <img src="{esc(src)}" alt="{esc(heading)} — Ira Sharma" loading="lazy">
            <span class="lb-mood">{esc(mood)}</span>
          </div>
          <figcaption class="lb-body">
            <h3>{esc(heading)}</h3>
            <p>{esc(desc)}</p>
          </figcaption>
        </figure>"""

    lightbox_js = """
    <div class="lightbox" id="lb" role="dialog" aria-modal="true" aria-label="Photo preview">
      <div class="lightbox-card">
        <button class="lb-close" id="lbClose" aria-label="Close">×</button>
        <img id="lbImg" src="" alt="">
        <div class="lightbox-cap">
          <strong id="lbTitle"></strong>
          <span id="lbDesc"></span>
        </div>
      </div>
    </div>
    <script>
    (function(){
      const lb = document.getElementById('lb');
      const img = document.getElementById('lbImg');
      const title = document.getElementById('lbTitle');
      const desc = document.getElementById('lbDesc');
      document.querySelectorAll('.lb-item').forEach(el => {
        el.addEventListener('click', () => {
          img.src = el.dataset.src; img.alt = el.dataset.title;
          title.textContent = el.dataset.title; desc.textContent = el.dataset.desc;
          lb.classList.add('open');
        });
      });
      function close(){ lb.classList.remove('open'); }
      document.getElementById('lbClose').addEventListener('click', close);
      lb.addEventListener('click', e => { if (e.target === lb) close(); });
      document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
    })();
    </script>"""

    about_html = f"""
    <section class="about-hero">
      <div class="about-portrait">
        <img src="/assets/ira/ira-glam-pose.jpg" alt="Ira Sharma — Founder of Pick with Ira" loading="eager">
        <div class="about-badge">Ira Sharma · Creator &amp; Home Curator</div>
      </div>
      <div class="about-letter">
        <span class="eyebrow">A Personal Note From Ira</span>
        <h1>Namaste, main <em>Ira</em> hoon — aur mujhe aapke paise bachana pasand hai.</h1>
        <p>Main bhi aapki tarah hi hoon — jab online kisi ₹299 ke sink stand ya ₹499 ke container set par 4.6 star rating dikhti thi, toh bina soche order kar deti thi. Aur do mahine baad? Ya toh steel mein jang lag jaata tha, ya plastic mein haldi ka peela daag aur oil ki chipchip reh jaati thi.</p>
        <p>Tab mujhe ek baat samajh aayi: Indian gharon ko aur zyada <em>"viral gadgets"</em> ki zaroorat nahi hai. Humein sirf ek eemaandar dost ki zaroorat hai jo kharidne se pehle saaf bol de — <strong>"Ruko, ye mat lo. Ismein ye kami hai. Iske badle ye lo."</strong></p>
        <p>Isi ek soch se <strong>Pick with Ira</strong> shuru hua. Mera mission simple hai: har roz ke Indian home aur kitchen ke liye sirf ₹999 ke andar aisi cheezein dhundhna jo sach mein saalon tak saath dein — bina kisi paid hype ya jhoote vaade ke.</p>
        <span class="sig">— Ira</span>
        <div class="cta-row" style="margin-top:26px">
          <a class="btn primary" href="/picks/">Explore My Top ₹999 Picks →</a>
          <a class="btn" href="#lookbook">See Lifestyle Lookbook ↓</a>
        </div>
      </div>
    </section>

    <section class="mission-band" style="margin-bottom:56px">
      <div class="mission-top" style="margin-bottom:28px">
        <div>
          <span class="eyebrow dark">The Mission Behind Every Video &amp; Guide</span>
          <div class="mission-quote">Har Indian ghar mein <em>smart, durable aur sundar</em> cheezein — woh bhi bina budget bigaade.</div>
        </div>
        <p class="mission-copy">Aap jab ₹500 ya ₹800 kharch karte hain, toh woh sirf ek online order nahi hota — aapki mehnat ki kamai hoti hai. Isliye har recommendation se pehle main wahi check karti hoon jo main apni family ke ghar ke liye karti.</p>
      </div>
      <div class="mission-grid">
        <div class="m-card">
          <div class="m-num">01</div>
          <h3>Zero Paid Hype</h3>
          <p>Kisi bhi brand ke kehne par kharab product ko "must buy" nahi bolti. Agar koi cheez sasti hai par 30 din mein toot jayegi, toh main seedha mana kar deti hoon.</p>
        </div>
        <div class="m-card">
          <div class="m-num">02</div>
          <h3>Built for Real Indian Homes</h3>
          <p>Western Pinterest kitchens nahi — hamare Indian granite slabs, hard water, monsoon ki moisture, tadke ka tel aur roz ki haldi-masale ke hisaab se har pick chunti hoon.</p>
        </div>
        <div class="m-card">
          <div class="m-num">03</div>
          <h3>Helping First, Always</h3>
          <p>Agar aapka purana dabba ya stand abhi theek chal raha hai, toh naya lene ki zaroorat nahi. Mera aim aapko zyada kharidwana nahi, sahi kharidwana hai.</p>
        </div>
      </div>
    </section>

    <section id="lookbook">
      <div class="sec-head">
        <div>
          <span class="eyebrow" style="margin-bottom:10px">Lifestyle Lookbook</span>
          <h2>Alag Moods, Alag Jagah — Wahi Ira</h2>
        </div>
        <p class="sec-sub">Kisi bhi photo par click karke poora frame aur story dekhein — desk research se lekar pahadon ki chai aur Sunday terrace garden tak.</p>
      </div>
      <div class="lookbook">{lb_html}</div>
    </section>

    <section>
      <div class="sec-head">
        <div>
          <span class="eyebrow teal" style="margin-bottom:10px">Behind The Scenes</span>
          <h2>Ek Guide Ke Peeche Ki 4-Step Mehnat</h2>
        </div>
      </div>
      <div class="steps">
        <div class="step">
          <div class="step-n">01</div>
          <h3>Deep Spec &amp; Review Dig</h3>
          <p>5-star ratings ko ignore karke sabse pehle 1-star aur 2-star verified buyer photos &amp; complaints padhti hoon.</p>
        </div>
        <div class="step">
          <div class="step-n">02</div>
          <h3>Material Grade Check</h3>
          <p>304 vs 202 steel, silicone gasket seal, #5 food-grade PP, rust resistance aur drainage design verify hota hai.</p>
        </div>
        <div class="step">
          <div class="step-n">03</div>
          <h3>4-Store Price Hunt</h3>
          <p>Amazon, Flipkart, Myntra aur Meesho par same category compare karke best value under ₹999 shortlist karti hoon.</p>
        </div>
        <div class="step">
          <div class="step-n">04</div>
          <h3>Simple Hinglish Guide</h3>
          <p>60 second ka crisp Short/Reel aur yahan poori checklist + FAQs taaki aap 2 minute mein sahi faisla le sakein.</p>
        </div>
      </div>
    </section>

    <section class="req-box">
      <div>
        <span class="eyebrow" style="margin-bottom:10px">Say Hi to Ira</span>
        <h2>Chalo Milkar Smart Shopping Karte Hain!</h2>
        <p>Daily 60-second kitchen checks, naye under-₹999 finds aur apne sawaal poochhne ke liye YouTube, Instagram aur Pinterest par judiye.</p>
      </div>
      <div class="cta-row">
        <a class="btn primary" href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube Shorts ↗</a>
        <a class="btn dark" href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram @pickwithira ↗</a>
        <a class="btn" href="https://www.pinterest.com/pickwithira/" target="_blank" rel="noopener">Pinterest ↗</a>
      </div>
    </section>
    {lightbox_js}
    """
    write_page(
        "about/index.html",
        shell(site, f"About Ira — Story, Mission & Lookbook | {site['name']}",
              "Meet Ira — the mission, story, lifestyle lookbook, and honest 4-step review method behind Pick with Ira.",
              f"{site['base_url']}/about/", about_html, active="about"),
    )

    disc_html = f"""
    <article class="post">
      <h1>Affiliate &amp; Editorial Disclosure</h1>
      <p class="intro">{esc(site['disclosure'])}</p>
      <h2>1. Honest Review Standard</h2>
      <p>Pick with Ira par hum sirf unhi home aur kitchen products ko recommend karte hain jinka material grade, durability aur daily Indian household use clear ho — har guide mein pros ke saath kamiyaan (cons) bhi saaf batayi jaati hain.</p>
      <h2>2. Affiliate Links Policy</h2>
      <p>Hamari guides mein Amazon, Flipkart, Myntra, Meesho aur doosre stores ke links affiliate links ho sakte hain. Agar aap un links se kharidari karte hain to aapke liye price bilkul same rehti hai, aur humein ek chhota referral commission mil sakta hai jo is free content ko chalane mein madad karta hai.</p>
      <h2>3. Editorial Independence</h2>
      <p>Kisi bhi brand se paise lekar galat product ko "best" nahi kaha jata. Agar koi paid sponsorship hogi to video aur blog dono par saaf likha jayega.</p>
    </article>"""
    write_page(
        "disclosure/index.html",
        shell(site, f"Affiliate Disclosure | {site['name']}",
              "Pick with Ira ki transparent affiliate aur editorial review policy.",
              f"{site['base_url']}/disclosure/", disc_html, active="disclosure"),
    )

    priv_html = """
    <article class="post">
      <h1>Privacy Policy</h1>
      <p class="intro">Pick with Ira aapka koi personal data, phone number ya password collect nahi karta.</p>
      <p>Yeh ek static informational website hai. Jab aap kisi external shopping store (Amazon, Flipkart, Myntra, Meesho) ke link par click karte hain, to us store ki apni privacy aur cookie policy laagu hoti hai.</p>
    </article>"""
    write_page(
        "privacy/index.html",
        shell(site, f"Privacy Policy | {site['name']}", "Pick with Ira privacy policy.",
              f"{site['base_url']}/privacy/", priv_html),
    )

    write_page(
        "404.html",
        shell(site, f"Page Not Found | {site['name']}", "Page nahi mila.", f"{site['base_url']}/404.html",
              "<article class='post'><h1>Ye page nahi mila</h1><p class='intro'><a href='/'>Home page</a> ya <a href='/picks/'>Top ₹999 Picks</a> par wapas jayein.</p></article>"),
    )

    # PWA manifest, RSS feed, llms.txt, robots.txt, sitemap.xml
    manifest = {
        "name": site["name"],
        "short_name": "PickWithIra",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#faf7f2",
        "theme_color": "#b94318",
        "icons": [{"src": "/assets/apple-touch-icon.png", "sizes": "180x180", "type": "image/png"}],
    }
    write_page("manifest.json", json.dumps(manifest, indent=2))

    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n<channel>\n'
        f'  <title>{esc(site["name"])}</title>\n'
        f'  <link>{esc(site["base_url"])}/</link>\n'
        f'  <description>{esc(site["tagline"])}</description>\n'
        '  <language>hi-in</language>\n'
        + "\n".join(rss_items) + "\n</channel>\n</rss>\n"
    )
    write_page("feed.xml", rss)

    llms = f"# {site['name']} ({site['handle']})\n\n> {site['tagline']}\n\n"
    llms += f"- Niche: {site['niche']}\n- Top Picks Hub: {site['base_url']}/picks/\n- About Ira: {site['base_url']}/about/\n- YouTube: {site['youtube']}\n- Instagram: {site['instagram']}\n\n## Buying Guides\n"
    for p in posts:
        llms += f"- [{p['title']}]({site['base_url']}/blog/{p['slug']}/): {p['summary']} ({p['price_range']})\n"
    write_page("llms.txt", llms)

    write_page("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site['base_url']}/sitemap.xml\n")
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u, lm, pr in sitemap_entries:
        sm += f"  <url><loc>{esc(u)}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>\n"
    sm += "</urlset>\n"
    write_page("sitemap.xml", sm)
    print(f"EDITORIAL PORTFOLIO SITE BUILT: {PUBLIC} ({len(posts)} blogs + /picks/ + /about/ lookbook + covers + OG + RSS, {len(sitemap_entries)} sitemap URLs)")


if __name__ == "__main__":
    build()
    if "--skip-gate" not in sys.argv:
        sys.path.insert(0, str(PROJECT))
        from quality_gate import assert_ready_for_publish
        assert_ready_for_publish("site")
