"""Builds the finalized Pick with Ira SEO static website + /picks/ Link-in-Bio hub + blog into site/public/.

Run:  python site/build_site.py
"""
import html
import json
import shutil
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
    """Generates favicons, OG social card (1200x630), and clean 1200x630 cover images for every post."""
    out_assets = PUBLIC / "assets"
    covers_dir = out_assets / "covers"
    out_assets.mkdir(parents=True, exist_ok=True)
    covers_dir.mkdir(parents=True, exist_ok=True)

    # 1. Copy Ira avatar + generate crisp favicons
    ira_src = None
    for cand in (PROJECT / "avatar" / "ira" / "profile.png", PROJECT / "avatar" / "ira" / "master.jpg"):
        if cand.exists():
            ira_src = cand
            break
    if ira_src:
        ira_im = Image.open(ira_src).convert("RGB")
        ira_im.save(out_assets / "ira.png", "PNG", optimize=True)
        for sz, fname in [(64, "favicon.png"), (180, "apple-touch-icon.png")]:
            sq = ImageOps.fit(ira_im, (sz, sz), Image.Resampling.LANCZOS).convert("RGBA")
            mask = Image.new("L", (sz, sz), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, sz, sz), fill=255)
            sq.putalpha(mask)
            sq.save(out_assets / fname, "PNG")
        ImageOps.fit(ira_im, (48, 48), Image.Resampling.LANCZOS).save(PUBLIC / "favicon.ico", format="ICO", sizes=[(48, 48), (32, 32), (16, 16)])

    # 2. Generate 1200x630 Home Open Graph Card
    og = Image.new("RGB", (1200, 630), (250, 248, 245))
    draw = ImageDraw.Draw(og)
    # Warm brand accent bar
    draw.rectangle([0, 0, 1200, 14], fill=(194, 65, 12))
    draw.rounded_rectangle([68, 72, 385, 122], radius=25, fill=(255, 237, 213))
    draw.text((92, 83), "UNDER Rs.999  |  REAL PICKS", font=load_font(20, True), fill=(194, 65, 12))
    draw.text((68, 150), "Pick with Ira", font=load_font(68, True), fill=(24, 24, 27))
    draw.text((68, 242), "Indian Home & Kitchen Buying Guides", font=load_font(34, True), fill=(15, 118, 110))
    draw.text((68, 305), "Amazon  ·  Flipkart  ·  Myntra  ·  Meesho Compare", font=load_font(25, False), fill=(82, 82, 91))
    draw.text((68, 355), "Seedhi sachai, bina bakwaas — har video ki poori guide.", font=load_font(24, False), fill=(82, 82, 91))
    draw.rounded_rectangle([68, 455, 420, 520], radius=16, fill=(194, 65, 12))
    draw.text((100, 472), "www.pickwithira.com", font=load_font(26, True), fill=(255, 255, 255))
    if ira_src:
        portrait = ImageOps.fit(Image.open(ira_src).convert("RGB"), (360, 360), Image.Resampling.LANCZOS)
        # Rounded mask
        pmask = Image.new("L", (360, 360), 0)
        ImageDraw.Draw(pmask).rounded_rectangle([0, 0, 360, 360], radius=44, fill=255)
        og.paste(portrait, (775, 130), pmask)
    og.save(out_assets / "og-home.png", "PNG", optimize=True)

    # 3. Generate clean 1200x630 editorial covers for all 7 blog posts from verified photos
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
            im = ImageEnhance.Color(im).enhance(1.08)
            # Subtle bottom gradient strip for crisp visual polish (no cluttered text)
            overlay = Image.new("RGBA", (1200, 630), (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay)
            for y in range(470, 630):
                alpha = int(165 * ((y - 470) / 160))
                od.line([(0, y), (1200, y)], fill=(18, 18, 20, alpha))
            # Subtle top-left series pill + price pill
            badge_text = f"{p['series'].upper()}  |  {p['price_range'].replace('₹', 'Rs.')}"
            f_badge = load_font(22, True)
            bb = od.textbbox((0, 0), badge_text, font=f_badge)
            bw, bh = bb[2] - bb[0] + 36, bb[3] - bb[1] + 20
            od.rounded_rectangle([32, 32, 32 + bw, 32 + bh], radius=99, fill=(15, 118, 110, 232))
            od.text((50 - bb[0], 42 - bb[1]), badge_text, font=f_badge, fill=(255, 255, 255, 255))
            # Subtle bottom-right brand watermark
            wm = "pickwithira.com"
            f_wm = load_font(22, False)
            wb = od.textbbox((0, 0), wm, font=f_wm)
            od.text((1200 - (wb[2] - wb[0]) - 36, 630 - (wb[3] - wb[1]) - 28), wm, font=f_wm, fill=(255, 255, 255, 225))
            final = Image.alpha_composite(im.convert("RGBA"), overlay).convert("RGB")
            dst = covers_dir / f"{p['slug']}.jpg"
            final.save(dst, "JPEG", quality=86, optimize=True)
            cover_map[p["slug"]] = f"/assets/covers/{p['slug']}.jpg"
    return cover_map


CSS = """
:root{--bg:#faf8f5;--card:#ffffff;--ink:#18181b;--muted:#52525b;--line:#e7e5e4;--brand:#c2410c;--brand-dark:#9a3412;--brand-soft:#ffedd5;--teal:#0f766e;--teal-soft:#ccfbf1;--green:#15803d;--green-soft:#dcfce7}
*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{font-family:'Plus Jakarta Sans',system-ui,-apple-system,'Segoe UI',Roboto,'Noto Sans Devanagari','Nirmala UI',sans-serif;background:var(--bg);color:var(--ink);line-height:1.72;-webkit-font-smoothing:antialiased}
a{color:var(--brand);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:1040px;margin:0 auto;padding:0 20px}
header{background:rgba(255,255,255,.94);backdrop-filter:blur(10px);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:30}
.nav{display:flex;justify-content:space-between;align-items:center;padding:13px 0;gap:14px;flex-wrap:wrap}
.logo{display:flex;align-items:center;gap:10px;color:var(--ink);font-weight:800;font-size:19px;letter-spacing:-.3px}
.logo:hover{text-decoration:none}
.logo img{width:40px;height:40px;border-radius:50%;object-fit:cover;border:2px solid var(--brand)}
.nav-links{display:flex;gap:16px;font-size:14px;font-weight:700;flex-wrap:wrap;align-items:center}
.nav-links a{color:var(--muted)}
.nav-links a:hover,.nav-links a.active{color:var(--brand);text-decoration:none}
.nav-cta{background:var(--brand);color:#fff !important;padding:7px 14px;border-radius:99px;font-size:13px}
.nav-cta:hover{background:var(--brand-dark)}
.hero{padding:44px 0 30px;display:grid;grid-template-columns:1.35fr 0.65fr;gap:30px;align-items:center}
@media(max-width:760px){.hero{grid-template-columns:1fr;text-align:center;padding:30px 0 20px}}
.badge{display:inline-block;background:var(--brand-soft);color:var(--brand);font-size:12px;font-weight:800;padding:5px 12px;border-radius:99px;margin-bottom:14px;letter-spacing:.2px}
.hero h1{font-size:38px;line-height:1.16;letter-spacing:-.9px;margin-bottom:14px}
@media(max-width:760px){.hero h1{font-size:28px}}
.hero p{color:var(--muted);font-size:16px;margin-bottom:20px}
.hero-photo{text-align:center}
.hero-photo img{width:225px;height:225px;border-radius:28px;object-fit:cover;box-shadow:0 18px 40px rgba(0,0,0,.13);border:4px solid #fff}
.hero-photo .cap{font-size:12px;color:var(--muted);margin-top:10px;font-weight:600}
.cta-row{display:flex;gap:10px;flex-wrap:wrap}
@media(max-width:760px){.cta-row{justify-content:center}}
.btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;padding:10px 17px;border-radius:11px;font-weight:700;font-size:14px;border:1px solid var(--line);background:#fff;color:var(--ink);cursor:pointer;transition:transform .12s,opacity .12s}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff}
.btn.teal{background:var(--teal);border-color:var(--teal);color:#fff}
.btn.wa{background:#16a34a;border-color:#16a34a;color:#fff}
.btn:hover{text-decoration:none;opacity:.92;transform:translateY(-1px)}
.filter-bar{background:#fff;border:1px solid var(--line);border-radius:16px;padding:14px;margin:20px 0 18px;display:flex;gap:12px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.search-in{flex:1;min-width:220px;padding:10px 14px;border:1px solid var(--line);border-radius:10px;font-size:14px;font-family:inherit;outline:none}
.search-in:focus{border-color:var(--brand)}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{padding:7px 13px;border-radius:99px;border:1px solid var(--line);background:#fafaf9;font-size:13px;font-weight:700;color:var(--muted);cursor:pointer}
.chip.on{background:var(--ink);border-color:var(--ink);color:#fff}
.section-head{display:flex;justify-content:space-between;align-items:baseline;margin:28px 0 14px;gap:12px;flex-wrap:wrap}
.section-head h2{font-size:24px;letter-spacing:-.4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:20px}
.card{background:var(--card);border:1px solid var(--line);border-radius:18px;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;transition:transform .16s,box-shadow .16s}
.card:hover{transform:translateY(-3px);box-shadow:0 14px 28px rgba(0,0,0,.06)}
.card-img{width:100%;height:145px;object-fit:cover;display:block;background:#f4f4f5}
.card-body{padding:15px 16px;display:flex;flex-direction:column;flex:1;justify-content:space-between}
.meta{display:flex;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--muted);margin-bottom:8px;align-items:center}
.pill{background:#f4f4f5;padding:3px 9px;border-radius:6px;font-weight:700;color:#3f3f46}
.pill.series{background:var(--teal-soft);color:var(--teal)}
.card h3{font-size:18px;line-height:1.35;margin-bottom:8px}
.card h3 a{color:var(--ink)}
.card p{font-size:14px;color:var(--muted);margin-bottom:14px}
.card-foot{display:flex;justify-content:space-between;align-items:center;font-size:13px;font-weight:700;padding-top:12px;border-top:1px solid var(--line)}
.trust-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:24px 0}
.trust-box{background:#fff;border:1px solid var(--line);border-radius:16px;padding:18px}
.trust-box h3{font-size:15px;margin-bottom:5px}
.trust-box p{font-size:13px;color:var(--muted)}
article.post{background:#fff;border:1px solid var(--line);border-radius:22px;padding:32px;margin:26px 0}
@media(max-width:640px){article.post{padding:18px;border-radius:16px}}
.crumb{font-size:13px;color:var(--muted);margin-bottom:12px}
.hero-banner{width:100%;max-height:360px;object-fit:cover;border-radius:16px;margin:14px 0 18px;display:block;border:1px solid var(--line)}
.jump-nav{display:flex;gap:8px;flex-wrap:wrap;margin:16px 0 20px;padding:12px;background:#fafaf9;border:1px solid var(--line);border-radius:12px;font-size:13px;font-weight:700}
.jump-nav a{color:var(--ink);background:#fff;border:1px solid var(--line);padding:5px 11px;border-radius:8px}
.jump-nav a:hover{border-color:var(--brand);color:var(--brand);text-decoration:none}
article.post h1{font-size:31px;line-height:1.24;margin-bottom:12px;letter-spacing:-.5px}
@media(max-width:640px){article.post h1{font-size:24px}}
article.post h2{font-size:22px;margin:28px 0 12px;letter-spacing:-.3px}
.intro{font-size:17px;color:#27272a;margin:14px 0 20px}
.tbl-wrap{overflow-x:auto;margin:14px 0;border-radius:12px;border:1px solid var(--line)}
table.cmp{width:100%;border-collapse:collapse;font-size:14px;min-width:520px}
table.cmp th,table.cmp td{padding:12px 13px;border-bottom:1px solid var(--line);border-right:1px solid var(--line);text-align:left;vertical-align:top}
table.cmp th{background:#f5f5f4;font-weight:800}
td.bad{background:#fef2f2;color:#7f1d1d}
td.good{background:#f0fdfa;color:#115e59;font-weight:600}
ul.chk{padding-left:20px;margin:10px 0}
ul.chk li{margin:9px 0}
.verdict{background:var(--brand-soft);border-left:5px solid var(--brand);border-radius:14px;padding:18px 20px;margin:22px 0}
.verdict strong{display:block;color:var(--brand);margin-bottom:4px;font-size:15px}
.stores{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:14px 0}
.store-card{border:1px solid var(--line);border-radius:14px;padding:16px;background:#fafaf9;display:flex;flex-direction:column;justify-content:space-between;gap:12px}
.store-name{font-size:12px;font-weight:800;text-transform:uppercase;color:var(--teal);letter-spacing:.4px}
.store-label{font-size:14px;font-weight:700;color:var(--ink)}
.share-row{display:flex;gap:10px;flex-wrap:wrap;margin:20px 0;padding-top:16px;border-top:1px solid var(--line)}
.faq{border-top:1px solid var(--line);padding:14px 0}
.faq h3{font-size:16px;margin-bottom:5px}
.faq p{font-size:14px;color:var(--muted)}
.note-box{background:#f4f4f5;border-radius:12px;padding:15px 17px;font-size:13px;color:var(--muted);margin-top:22px}
.pick-row{background:#fff;border:1px solid var(--line);border-radius:18px;padding:20px;margin:16px 0;display:grid;grid-template-columns:220px 1fr;gap:20px;align-items:center}
@media(max-width:720px){.pick-row{grid-template-columns:1fr}}
.pick-row img{width:100%;height:135px;object-fit:cover;border-radius:12px}
.sticky-cta{display:none}
@media(max-width:720px){.sticky-cta{display:flex;position:fixed;bottom:0;left:0;right:0;background:rgba(255,255,255,.97);border-top:1px solid var(--line);padding:10px 16px;z-index:40;justify-content:space-between;align-items:center;gap:10px;box-shadow:0 -6px 20px rgba(0,0,0,.07)}body.has-sticky{padding-bottom:68px}}
footer{border-top:1px solid var(--line);margin-top:44px;padding:28px 0 44px;font-size:13px;color:var(--muted);background:#fff}
.foot-row{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}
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
<meta name="theme-color" content="#c2410c">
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
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+Devanagari:wght@600;700&family=Plus+Jakarta+Sans:wght@500;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style>
{ld_tags}</head>
<body class="{esc(body_class)}">
<header>
  <div class="wrap nav">
    <a class="logo" href="/">
      <img src="/assets/ira.png" alt="Ira — Pick with Ira" width="40" height="40">
      <span>{esc(site['name'])}</span>
    </a>
    <nav class="nav-links">
      <a href="/" class="{'active' if active=='home' else ''}">Guides</a>
      <a href="/picks/" class="{'active' if active=='picks' else ''}">Top ₹999 Picks</a>
      <a href="/about/" class="{'active' if active=='about' else ''}">About Ira</a>
      <a href="/disclosure/" class="{'active' if active=='disclosure' else ''}">Disclosure</a>
      <a class="nav-cta" href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube Shorts ↗</a>
    </nav>
  </div>
</header>
<main class="wrap">
{content_html}
</main>
{extra_foot}
<footer>
  <div class="wrap foot-row">
    <div><strong>{esc(site['name'])}</strong> ({esc(site['handle'])}) · {esc(site['niche'])}</div>
    <div>
      <a href="/picks/">Top Picks</a> ·
      <a href="/about/">About</a> ·
      <a href="/disclosure/">Disclosure</a> ·
      <a href="/privacy/">Privacy</a> ·
      <a href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram</a> ·
      <a href="/feed.xml">RSS</a> ·
      <a href="/sitemap.xml">Sitemap</a>
    </div>
  </div>
  <div class="wrap" style="margin-top:10px">{esc(site['disclosure'])}</div>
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

    # Home page with live search & series filter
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
        <div class="card" data-series="{esc(p['series'])}" data-search="{esc(search_blob)}">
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
              <span>{esc(p['category'])}</span>
              <a href="/blog/{esc(p['slug'])}/">Poori Guide Padhein →</a>
            </div>
          </div>
        </div>"""

    home_ld = [
        {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": site["name"],
            "url": site["base_url"],
            "description": site["tagline"],
            "sameAs": [site["youtube"], site["instagram"]],
        },
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": site["name"],
            "url": site["base_url"],
            "logo": f"{site['base_url']}/assets/ira.png",
            "sameAs": [site["youtube"], site["instagram"]],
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
    <section class="hero">
      <div>
        <span class="badge">Under ₹999 · Real Indian Home & Kitchen Picks</span>
        <h1>Kharidne Se Pehle Ruko — Sahi Kitchen & Home Pick Yahan Dekho.</h1>
        <p>{esc(site['tagline'])} Har video ki poori written guide, pros-cons aur multi-store price comparison (Amazon, Flipkart, Meesho) ek jagah.</p>
        <div class="cta-row">
          <a class="btn primary" href="/picks/">Top ₹999 Picks (Quick Links) →</a>
          <a class="btn" href="#guides">Saari Guides ({len(posts)})</a>
          <a class="btn" href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram Reels</a>
        </div>
      </div>
      <div class="hero-photo">
        <img src="/assets/ira.png" alt="Ira — Pick with Ira" width="225" height="225">
        <div class="cap">Ira ({esc(site['handle'])}) · Smart Kitchen &amp; Home Picks</div>
      </div>
    </section>

    <section class="trust-strip">
      <div class="trust-box">
        <h3>1. Sirf ₹999 Ke Neeche</h3>
        <p>Har guide roz ke Indian middle-class kitchen aur room ki asli zaroorat ke liye hai — mehenge gimmicks nahi.</p>
      </div>
      <div class="trust-box">
        <h3>2. Amazon · Flipkart · Myntra · Meesho</h3>
        <p>Sirf ek app se mat kharido — teeno stores ke options compare karke sasta aur durable item chuno.</p>
      </div>
      <div class="trust-box">
        <h3>3. 100% Honest Disclosure</h3>
        <p>Koi fake claim ya paid hype nahi — sirf practical material grade &amp; daily Indian kitchen usage facts.</p>
      </div>
    </section>

    <div class="section-head" id="guides">
      <h2>Latest Buying Guides & Comparisons</h2>
      <span style="font-size:13px;color:var(--muted)">Har Short/Reel ke saath connected written guide</span>
    </div>

    <div class="filter-bar">
      <input id="q" class="search-in" type="search" placeholder="Search karein: steel, sink, oil, masala, spatula, fridge..." aria-label="Search guides">
      <div class="chips">{chips_html}</div>
    </div>

    <section class="grid">{cards}</section>
    <p id="no-match" style="display:none;text-align:center;padding:30px;color:var(--muted)">Koi matching guide nahi mili — koi aur keyword try karein.</p>
    {filter_js}
    """
    write_page("index.html", shell(site, f"{site['name']} — Indian Home & Kitchen Picks Under ₹999",
                                   site["tagline"], f"{site['base_url']}/", home_html, home_ld, active="home"))

    # Dedicated /picks/ Hub Page (The ultimate Link-in-Bio page for YouTube & Instagram!)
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
            <h2 style="font-size:20px;margin:4px 0 8px"><a href="/blog/{esc(slug)}/" style="color:var(--ink)">{esc(p['title'])}</a></h2>
            <p style="font-size:14px;color:var(--muted);margin-bottom:14px"><strong>Ira ka Pick:</strong> {esc(p['verdict'])}</p>
            <div class="cta-row">
              {btns}
              <a class="btn" href="/blog/{esc(slug)}/">Full Guide →</a>
            </div>
          </div>
        </div>"""

    picks_html = f"""
    <section style="padding:32px 0 10px">
      <span class="badge">Link-in-Bio Quick Hub · Updated Weekly</span>
      <h1 style="font-size:32px;line-height:1.2;margin-bottom:10px">Ira ke Top ₹999 Home & Kitchen Picks</h1>
      <p style="color:var(--muted);max-width:720px">YouTube Shorts ya Instagram Reels mein jo product dekha, uske Amazon, Flipkart aur Meesho options seedhe yahan compare karein.</p>
    </section>
    {pick_rows}
    <div class="note-box"><strong>Affiliate Note:</strong> {esc(site['disclosure'])}</div>
    """
    write_page("picks/index.html", shell(site, f"Top ₹999 Sahi Picks | {site['name']}",
                                         "Pick with Ira ke sabhi video products ek jagah — Amazon, Flipkart aur Meesho price comparison under ₹999.",
                                         f"{site['base_url']}/picks/", picks_html, active="picks"))

    # Blog post pages
    sitemap_entries = [
        (f"{site['base_url']}/", today, "1.0"),
        (f"{site['base_url']}/picks/", today, "0.9"),
        (f"{site['base_url']}/about/", today, "0.6"),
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
            f"<div class='card'><a href='/blog/{esc(o['slug'])}/'><img class='card-img' src='{esc(cover_map.get(o['slug'], '/assets/og-home.png'))}' alt='{esc(o['title'])}' loading='lazy'></a>"
            f"<div class='card-body'><div><div class='meta'><span class='pill series'>{esc(o['series'])}</span>"
            f"<span class='pill'>{esc(o['price_range'])}</span></div>"
            f"<h3><a href='/blog/{esc(o['slug'])}/'>{esc(o['title'])}</a></h3></div>"
            f"<div class='card-foot'><span>{esc(o['category'])}</span><a href='/blog/{esc(o['slug'])}/'>Padhein →</a></div></div></div>"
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
                "author": {"@type": "Organization", "name": site["name"]},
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

        <div class="section-head"><h2>Aur Useful Kitchen Guides</h2></div>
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

    # About, Disclosure, Privacy, 404
    about_html = f"""
    <article class="post">
      <h1>About {esc(site['name'])}</h1>
      <p class="intro">Pick with Ira ek simple mission par chalta hai: Indian middle-class homes aur kitchens ke liye ₹999 ke neeche kaam ki cheezein dhundhna — aur saste dikhne wale kharab products se aapke paise bachana.</p>
      <h2>Ira Kaun Hai?</h2>
      <p>Ira aapki daily Indian home &amp; kitchen shopping guide hai — jo humare daily research aur material-comparison guides ko seedhi, aasan Hindi/Hinglish mein short videos aur blogs ke roop mein aap tak pahunchati hai.</p>
      <h2>Hamare 3 Rules</h2>
      <ul class="chk">
        <li>Koi fake "maine 5 saal use kiya" claim nahi — hum material grade, design flaws aur common user complaints ke basis par guide banate hain.</li>
        <li>Sirf ek store se nahi bandhte — Amazon, Flipkart, Myntra aur Meesho jahan behtar deal mile wahan compare karein.</li>
        <li>Har guide aur page par clear affiliate disclosure rakhte hain.</li>
      </ul>
      <h2>Koi Product Review Karwana Hai?</h2>
      <p>Kisi bhi ₹999 ke neeche wale home ya kitchen item ka honest comparison chahiye to hamare <a href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube @pickwithira</a> ya <a href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram @pickwithira</a> par comment karein — sabse zyada requested items par hum agla video aur guide banate hain.</p>
    </article>"""
    write_page("about/index.html", shell(site, f"About | {site['name']}", "Pick with Ira ke baare mein aur hamare honest review rules.", f"{site['base_url']}/about/", about_html, active="about"))

    disc_html = f"""
    <article class="post">
      <h1>Affiliate &amp; Editorial Disclosure</h1>
      <p class="intro">{esc(site['disclosure'])}</p>
      <h2>1. Honest Review Standard</h2>
      <p>Pick with Ira par hum sirf unhi home aur kitchen products ko recommend karte hain jinka material grade, durability aur daily Indian household use clear ho — har guide mein pros ke saath kamiyaan (cons) bhi saaf batayi jaati hain.</p>
      <h2>2. Affiliate Links Policy</h2>
      <p>Hamari guides mein Amazon, Flipkart, Meesho aur doosre stores ke links affiliate links ho sakte hain. Agar aap un links se kharidari karte hain to aapke liye price bilkul same rehti hai, aur humein ek chhota referral commission mil sakta hai jo is free content ko chalane mein madad karta hai.</p>
      <h2>3. Editorial Independence</h2>
      <p>Kisi bhi brand se paise lekar galat product ko "best" nahi kaha jata. Agar koi paid sponsorship hogi to video aur blog dono par saaf likha jayega.</p>
    </article>"""
    write_page("disclosure/index.html", shell(site, f"Affiliate Disclosure | {site['name']}", "Pick with Ira ki transparent affiliate aur review policy.", f"{site['base_url']}/disclosure/", disc_html, active="disclosure"))

    priv_html = f"""
    <article class="post">
      <h1>Privacy Policy</h1>
      <p class="intro">Pick with Ira aapka koi personal data, phone number ya password collect nahi karta.</p>
      <p>Yeh ek static informational website hai. Jab aap kisi external shopping store (Amazon, Flipkart, Meesho) ke link par click karte hain, to us store ki apni privacy aur cookie policy laagu hoti hai.</p>
    </article>"""
    write_page("privacy/index.html", shell(site, f"Privacy Policy | {site['name']}", "Pick with Ira privacy policy.", f"{site['base_url']}/privacy/", priv_html))

    write_page("404.html", shell(site, f"Page Not Found | {site['name']}", "Page nahi mila.", f"{site['base_url']}/404.html",
                                 "<article class='post'><h1>Ye page nahi mila</h1><p class='intro'><a href='/'>Home page</a> ya <a href='/picks/'>Top ₹999 Picks</a> par wapas jayein.</p></article>"))

    # PWA manifest, RSS feed, llms.txt, robots.txt, sitemap.xml
    manifest = {
        "name": site["name"],
        "short_name": "PickWithIra",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#faf8f5",
        "theme_color": "#c2410c",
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
    llms += f"- Niche: {site['niche']}\n- Top Picks Hub: {site['base_url']}/picks/\n- YouTube: {site['youtube']}\n- Instagram: {site['instagram']}\n\n## Buying Guides\n"
    for p in posts:
        llms += f"- [{p['title']}]({site['base_url']}/blog/{p['slug']}/): {p['summary']} ({p['price_range']})\n"
    write_page("llms.txt", llms)

    write_page("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site['base_url']}/sitemap.xml\n")
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u, lm, pr in sitemap_entries:
        sm += f"  <url><loc>{esc(u)}</loc><lastmod>{lm}</lastmod><priority>{pr}</priority></url>\n"
    sm += "</urlset>\n"
    write_page("sitemap.xml", sm)
    print(f"FINAL SITE BUILT: {PUBLIC} ({len(posts)} blogs + /picks/ + covers + OG + RSS + llms.txt, {len(sitemap_entries)} sitemap URLs)")


if __name__ == "__main__":
    build()
