"""Builds the Pick with Ira SEO static website + blog + affiliate hub into site/public/.

Run:  python site/build_site.py
"""
import html
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
CONTENT = ROOT / "content"
PUBLIC = ROOT / "public"


def load(name):
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


def esc(s):
    return html.escape(str(s), quote=True)


def write_page(rel, body):
    out = PUBLIC / rel
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(body, encoding="utf-8")


CSS = """
:root{--bg:#faf8f5;--card:#ffffff;--ink:#18181b;--muted:#52525b;--line:#e7e5e4;--brand:#c2410c;--brand-soft:#ffedd5;--teal:#0f766e;--teal-soft:#ccfbf1}
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,-apple-system,'Segoe UI',Roboto,'Nirmala UI',sans-serif;background:var(--bg);color:var(--ink);line-height:1.7}
a{color:var(--brand);text-decoration:none}
a:hover{text-decoration:underline}
.wrap{max-width:980px;margin:0 auto;padding:0 20px}
header{background:#fff;border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.nav{display:flex;justify-content:space-between;align-items:center;padding:14px 0;gap:16px;flex-wrap:wrap}
.logo{display:flex;align-items:center;gap:10px;color:var(--ink);font-weight:800;font-size:19px}
.logo img{width:38px;height:38px;border-radius:50%;object-fit:cover;border:2px solid var(--brand)}
.nav-links{display:flex;gap:18px;font-size:14px;font-weight:600;flex-wrap:wrap}
.nav-links a{color:var(--muted)}
.nav-links a:hover{color:var(--brand)}
.hero{padding:42px 0 28px;display:grid;grid-template-columns:1.35fr 0.65fr;gap:28px;align-items:center}
@media(max-width:740px){.hero{grid-template-columns:1fr;text-align:center}}
.badge{display:inline-block;background:var(--brand-soft);color:var(--brand);font-size:12px;font-weight:800;padding:4px 11px;border-radius:99px;margin-bottom:12px}
.hero h1{font-size:36px;line-height:1.18;letter-spacing:-0.8px;margin-bottom:12px}
@media(max-width:740px){.hero h1{font-size:28px}}
.hero p{color:var(--muted);font-size:16px;margin-bottom:18px}
.hero-photo{text-align:center}
.hero-photo img{width:210px;height:210px;border-radius:26px;object-fit:cover;box-shadow:0 16px 38px rgba(0,0,0,.12);border:4px solid #fff}
.hero-photo .cap{font-size:12px;color:var(--muted);margin-top:8px}
.cta-row{display:flex;gap:10px;flex-wrap:wrap}
@media(max-width:740px){.cta-row{justify-content:center}}
.btn{display:inline-block;padding:10px 16px;border-radius:10px;font-weight:700;font-size:14px;border:1px solid var(--line);background:#fff;color:var(--ink)}
.btn.primary{background:var(--brand);border-color:var(--brand);color:#fff}
.btn.teal{background:var(--teal);border-color:var(--teal);color:#fff}
.btn:hover{text-decoration:none;opacity:.92}
.section-head{display:flex;justify-content:space-between;align-items:baseline;margin:26px 0 14px;gap:12px;flex-wrap:wrap}
.section-head h2{font-size:23px;letter-spacing:-.4px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(280px,1fr));gap:18px}
.card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:20px;display:flex;flex-direction:column;justify-content:space-between;transition:transform .15s,box-shadow .15s}
.card:hover{transform:translateY(-2px);box-shadow:0 10px 24px rgba(0,0,0,.05)}
.meta{display:flex;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--muted);margin-bottom:8px}
.pill{background:#f4f4f5;padding:2px 8px;border-radius:6px;font-weight:700;color:#3f3f46}
.pill.series{background:var(--teal-soft);color:var(--teal)}
.card h3{font-size:18px;line-height:1.35;margin-bottom:8px}
.card h3 a{color:var(--ink)}
.card p{font-size:14px;color:var(--muted);margin-bottom:14px}
.card-foot{display:flex;justify-content:space-between;align-items:center;font-size:13px;font-weight:700;padding-top:10px;border-top:1px solid var(--line)}
.trust-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px;margin:28px 0}
.trust-box{background:#fff;border:1px solid var(--line);border-radius:14px;padding:16px}
.trust-box h3{font-size:15px;margin-bottom:4px}
.trust-box p{font-size:13px;color:var(--muted)}
article.post{background:#fff;border:1px solid var(--line);border-radius:20px;padding:30px;margin:26px 0}
@media(max-width:640px){article.post{padding:20px}}
.crumb{font-size:13px;color:var(--muted);margin-bottom:12px}
article.post h1{font-size:30px;line-height:1.25;margin-bottom:12px}
article.post h2{font-size:21px;margin:26px 0 10px}
.intro{font-size:17px;color:#27272a;margin:14px 0 20px}
table.cmp{width:100%;border-collapse:collapse;margin:14px 0;font-size:14px}
table.cmp th,table.cmp td{padding:11px 12px;border:1px solid var(--line);text-align:left;vertical-align:top}
table.cmp th{background:#f5f5f4}
td.bad{background:#fef2f2;color:#7f1d1d}
td.good{background:#f0fdfa;color:#115e59;font-weight:600}
ul.chk{padding-left:20px;margin:10px 0}
ul.chk li{margin:8px 0}
.verdict{background:var(--brand-soft);border-left:4px solid var(--brand);border-radius:12px;padding:16px 18px;margin:20px 0}
.verdict strong{display:block;color:var(--brand);margin-bottom:4px}
.stores{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:14px 0}
.store-card{border:1px solid var(--line);border-radius:12px;padding:14px;background:#fafaf9;display:flex;flex-direction:column;justify-content:space-between;gap:10px}
.store-name{font-size:12px;font-weight:800;text-transform:uppercase;color:var(--teal);letter-spacing:.4px}
.store-label{font-size:14px;font-weight:700;color:var(--ink)}
.faq{border-top:1px solid var(--line);padding:12px 0}
.faq h3{font-size:16px;margin-bottom:4px}
.faq p{font-size:14px;color:var(--muted)}
.note-box{background:#f4f4f5;border-radius:12px;padding:14px 16px;font-size:13px;color:var(--muted);margin-top:22px}
footer{border-top:1px solid var(--line);margin-top:40px;padding:26px 0 40px;font-size:13px;color:var(--muted)}
.foot-row{display:flex;justify-content:space-between;flex-wrap:wrap;gap:12px}
"""


def shell(site, title, description, canonical, content_html, ld_json=None, active=""):
    ld_tags = ""
    if ld_json:
        for block in (ld_json if isinstance(ld_json, list) else [ld_json]):
            ld_tags += f'<script type="application/ld+json">{json.dumps(block, ensure_ascii=False)}</script>\n'
    return f"""<!doctype html>
<html lang="hi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(site['name'])}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(site['base_url'])}/assets/ira.png">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
{ld_tags}</head>
<body>
<header>
  <div class="wrap nav">
    <a class="logo" href="/">
      <img src="/assets/ira.png" alt="Ira — Pick with Ira">
      <span>{esc(site['name'])}</span>
    </a>
    <nav class="nav-links">
      <a href="/" {"style='color:var(--brand)'" if active=='home' else ''}>Guides & Blogs</a>
      <a href="/about/" {"style='color:var(--brand)'" if active=='about' else ''}>About Ira</a>
      <a href="/disclosure/" {"style='color:var(--brand)'" if active=='disclosure' else ''}>AI & Affiliate Policy</a>
      <a href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube</a>
      <a href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram</a>
    </nav>
  </div>
</header>
<main class="wrap">
{content_html}
</main>
<footer>
  <div class="wrap foot-row">
    <div><strong>{esc(site['name'])}</strong> ({esc(site['handle'])}) · {esc(site['niche'])}</div>
    <div><a href="/about/">About</a> · <a href="/disclosure/">Disclosure</a> · <a href="/privacy/">Privacy</a> · <a href="/sitemap.xml">Sitemap</a></div>
  </div>
  <div class="wrap" style="margin-top:10px">{esc(site['disclosure'])}</div>
</footer>
</body>
</html>"""


def build():
    site = load("site.json")
    posts = load("posts.json")
    affiliates = load("affiliates.json")

    if PUBLIC.exists():
        shutil.rmtree(PUBLIC)
    (PUBLIC / "assets").mkdir(parents=True, exist_ok=True)

    # Copy Ira's approved v4 profile photo
    for candidate in (PROJECT / "avatar" / "ira" / "profile.png", PROJECT / "avatar" / "ira" / "master.jpg"):
        if candidate.exists():
            shutil.copy2(candidate, PUBLIC / "assets" / "ira.png")
            break

    # Home page
    cards = ""
    for p in posts:
        cards += f"""
        <div class="card">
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
        </div>"""

    home_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": site["name"],
        "url": site["base_url"],
        "description": site["tagline"],
        "sameAs": [site["youtube"], site["instagram"]],
    }
    home_html = f"""
    <section class="hero">
      <div>
        <span class="badge">Under ₹999 · Real Indian Home Picks</span>
        <h1>Kharidne Se Pehle Ruko — Sahi Kitchen & Home Pick Yahan Dekho.</h1>
        <p>{esc(site['tagline'])} Har video ki poori written guide, pros-cons aur multi-store price comparison (Amazon, Flipkart, Meesho) ek jagah.</p>
        <div class="cta-row">
          <a class="btn primary" href="#guides">Saari Guides Dekhein ({len(posts)})</a>
          <a class="btn" href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube Shorts</a>
          <a class="btn" href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram Reels</a>
        </div>
      </div>
      <div class="hero-photo">
        <img src="/assets/ira.png" alt="Ira Sharma — Pick with Ira AI Character">
        <div class="cap">Ira ({esc(site['handle'])}) · Transparent AI Curator</div>
      </div>
    </section>

    <section class="trust-strip">
      <div class="trust-box">
        <h3>1. Sirf ₹999 Ke Neeche</h3>
        <p>Har guide roz ke Indian middle-class kitchen aur room ki asli zaroorat ke liye hai — mehenge gimmicks nahi.</p>
      </div>
      <div class="trust-box">
        <h3>2. Multi-Store Compare</h3>
        <p>Sirf ek app nahi — Amazon, Flipkart aur Meesho teeno ke options compare karke sasta aur sahi item chunein.</p>
      </div>
      <div class="trust-box">
        <h3>3. 100% Honest Disclosure</h3>
        <p>Ira ek AI character hai. Koi fake personal claim ya 100% guarantee nahi — sirf practical material & usage facts.</p>
      </div>
    </section>

    <div class="section-head" id="guides">
      <h2>Latest Buying Guides & Comparisons</h2>
      <span style="font-size:13px;color:var(--muted)">Week 1 · 7 Shorts ke saath connected blogs</span>
    </div>
    <section class="grid">{cards}</section>
    """
    write_page("index.html", shell(site, f"{site['name']} — Indian Home & Kitchen Picks Under ₹999",
                                   site["tagline"], f"{site['base_url']}/", home_html, home_ld, active="home"))

    # Blog post pages
    urls = [f"{site['base_url']}/", f"{site['base_url']}/about/", f"{site['base_url']}/disclosure/", f"{site['base_url']}/privacy/"]
    for idx, p in enumerate(posts):
        slug = p["slug"]
        url = f"{site['base_url']}/blog/{slug}/"
        urls.append(url)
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
            f"<div class='card'><div><div class='meta'><span class='pill series'>{esc(o['series'])}</span>"
            f"<span class='pill'>{esc(o['price_range'])}</span></div>"
            f"<h3><a href='/blog/{esc(o['slug'])}/'>{esc(o['title'])}</a></h3></div>"
            f"<div class='card-foot'><span>{esc(o['category'])}</span><a href='/blog/{esc(o['slug'])}/'>Padhein →</a></div></div>"
            for o in others
        )

        ld_blocks = [
            {
                "@context": "https://schema.org",
                "@type": "Article",
                "headline": p["title"],
                "description": p["meta_description"],
                "datePublished": p["date"],
                "dateModified": p["date"],
                "author": {"@type": "Organization", "name": site["name"]},
                "publisher": {"@type": "Organization", "name": site["name"]},
                "mainEntityOfPage": url,
                "image": f"{site['base_url']}/assets/ira.png",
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
                    {"@type": "ListItem", "position": 2, "name": p["category"], "item": f"{site['base_url']}/#guides"},
                    {"@type": "ListItem", "position": 3, "name": p["title"], "item": url},
                ],
            },
        ]

        body = f"""
        <article class="post">
          <div class="crumb"><a href="/">Home</a> › {esc(p['category'])} › {esc(p['series'])}</div>
          <div class="meta">
            <span class="pill series">{esc(p['series'])}</span>
            <span class="pill">{esc(p['price_range'])}</span>
            <span>Published: {esc(p['date'])}</span>
            <span>{esc(p['read_min'])} min read</span>
          </div>
          <h1>{esc(p['title'])}</h1>
          <p class="intro">{esc(p['intro'])}</p>

          <h2>Ye Nahi vs Ye Lo — Seedha Comparison</h2>
          <table class="cmp">
            <tr><th>Point</th><th>Ye Mat Lo</th><th>Ye Sahi Pick Hai</th></tr>
            {rows}
          </table>

          <h2>Kharidne Se Pehle Ye 4 Cheezein Check Karein</h2>
          <ul class="chk">{chk}</ul>

          <div class="verdict">
            <strong>Ira ka Sahi Pick</strong>
            {esc(p['verdict'])}
          </div>

          <h2>Price Compare Karein (Amazon · Flipkart · Meesho)</h2>
          <div class="stores">{store_cards}</div>

          <h2>Aksar Poochhe Jaane Wale Sawaal (FAQ)</h2>
          {faqs_html}

          <div class="note-box">
            <strong>Transparency Note:</strong> {esc(site['disclosure'])} Short video dekhne ke liye
            <a href="{esc(site['youtube'])}" target="_blank" rel="noopener">YouTube @pickwithira</a> ya
            <a href="{esc(site['instagram'])}" target="_blank" rel="noopener">Instagram @pickwithira</a> par aayein.
          </div>
        </article>

        <div class="section-head"><h2>Aur Useful Guides</h2></div>
        <section class="grid">{rel_cards}</section>
        """
        write_page(f"blog/{slug}/index.html", shell(site, f"{p['title']} | {site['name']}", p["meta_description"], url, body, ld_blocks))

    # About, Disclosure, Privacy, 404
    about_html = f"""
    <article class="post">
      <h1>About {esc(site['name'])}</h1>
      <p class="intro">Pick with Ira ek simple mission par chalta hai: Indian middle-class homes aur kitchens ke liye ₹999 ke neeche kaam ki cheezein dhundhna — aur saste dikhne wale kharab products se aapke paise bachana.</p>
      <h2>Ira Kaun Hai?</h2>
      <p>Ira ek transparent <strong>AI character</strong> hai jo humare daily research aur material-comparison guides ko seedhi, aasan Hindi/Hinglish mein short videos aur blogs ke roop mein aap tak pahunchati hai.</p>
      <h2>Hamare 3 Rules</h2>
      <ul class="chk">
        <li>Koi fake "maine 5 saal use kiya" claim nahi — hum material grade, design flaws aur common user complaints ke basis par guide banate hain.</li>
        <li>Sirf ek store se nahi bandhte — Amazon, Flipkart aur Meesho jahan behtar deal mile wahan compare karein.</li>
        <li>Har video aur blog par clear AI aur affiliate disclosure rakhte hain.</li>
      </ul>
    </article>"""
    write_page("about/index.html", shell(site, f"About | {site['name']}", "Pick with Ira ke baare mein aur hamare honest review rules.", f"{site['base_url']}/about/", about_html, active="about"))

    disc_html = f"""
    <article class="post">
      <h1>AI & Affiliate Disclosure</h1>
      <p class="intro">{esc(site['disclosure'])}</p>
      <h2>1. AI Character Transparency</h2>
      <p>Pick with Ira par dikhne wala character "Ira" aur video visuals AI ki madad se banaye jaate hain. Hum har platform (YouTube, Instagram, Facebook aur is website) par iska clear label rakhte hain.</p>
      <h2>2. Affiliate Links Policy</h2>
      <p>Hamari guides mein Amazon, Flipkart, Meesho aur doosre stores ke links affiliate links ho sakte hain. Agar aap un links se kharidari karte hain to aapke liye price bilkul same rehti hai, aur humein ek chhota referral commission mil sakta hai jo is free content ko chalane mein madad karta hai.</p>
      <h2>3. Editorial Independence</h2>
      <p>Kisi bhi brand se paise lekar galat product ko "best" nahi kaha jata. Agar koi paid sponsorship hogi to video aur blog dono par saaf likha jayega.</p>
    </article>"""
    write_page("disclosure/index.html", shell(site, f"AI & Affiliate Disclosure | {site['name']}", "Pick with Ira ki transparent AI aur affiliate policy.", f"{site['base_url']}/disclosure/", disc_html, active="disclosure"))

    priv_html = f"""
    <article class="post">
      <h1>Privacy Policy</h1>
      <p class="intro">Pick with Ira aapka koi personal data, phone number ya password collect nahi karta.</p>
      <p>Yeh ek static informational website hai. Jab aap kisi external shopping store (Amazon, Flipkart, Meesho) ke link par click karte hain, to us store ki apni privacy aur cookie policy laagu hoti hai.</p>
    </article>"""
    write_page("privacy/index.html", shell(site, f"Privacy Policy | {site['name']}", "Pick with Ira privacy policy.", f"{site['base_url']}/privacy/", priv_html))

    write_page("404.html", shell(site, f"Page Not Found | {site['name']}", "Page nahi mila.", f"{site['base_url']}/404.html",
                                 "<article class='post'><h1>Ye page nahi mila</h1><p class='intro'><a href='/'>Home page par wapas jayein</a> aur saari kitchen guides dekhein.</p></article>"))

    # robots.txt + sitemap.xml
    write_page("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {site['base_url']}/sitemap.xml\n")
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in urls:
        sm += f"  <url><loc>{esc(u)}</loc></url>\n"
    sm += "</urlset>\n"
    write_page("sitemap.xml", sm)
    print(f"SITE BUILT: {PUBLIC} ({len(posts)} blogs, {len(urls)} sitemap URLs)")


if __name__ == "__main__":
    build()
