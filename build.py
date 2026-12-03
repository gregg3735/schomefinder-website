#!/usr/bin/env python3
"""Builds the multi-page Gregg Johnson Real Estate site.

Inputs (same folder as this script, or repo root):
  template.html  - the design source (styles, header, home page sections, footer)
  data.json      - areas and buyer/seller Q&A
  posts.json     - blog posts
Output: flat .html pages + sitemap.xml + robots.txt written next to the inputs
(or into --out). Cloudflare Pages serves /lake-murray from lake-murray.html.
"""
import html, json, os, re, sys, datetime, urllib.parse

SITE = "https://schomefinder.com"
NAME = "Gregg Johnson Real Estate"
PHONE = "(803) 730-6633"
CBH = "https://www.coldwellbankerhomes.com/sc/"

here = os.path.dirname(os.path.abspath(__file__))
out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else here
os.makedirs(out, exist_ok=True)
src = open(os.path.join(here, "template.html"), encoding="utf-8").read()
data = json.load(open(os.path.join(here, "data.json"), encoding="utf-8"))
posts = json.load(open(os.path.join(here, "posts.json"), encoding="utf-8"))
posts.sort(key=lambda p: p["date"], reverse=True)
AREAS, FAQ = data["AREAS"], data["FAQ"]
e = lambda t: html.escape(str(t), quote=True)

def between(a, b, s=src, inclusive=False):
    i = s.index(a); j = s.index(b, i) + len(b)
    return s[i:j] if inclusive else s[i + len(a):j - len(b)]

CSS = between("<style>", "</style>") + """
.callbar{display:none}
@media(max-width:760px){.callbar{display:grid;grid-template-columns:repeat(3,1fr);position:fixed;left:0;right:0;bottom:0;z-index:40;background:var(--navy);border-top:2px solid var(--gold);padding-bottom:env(safe-area-inset-bottom)}.callbar a{color:#fff;text-decoration:none;text-align:center;padding:13px 4px;font:600 15px Jost,sans-serif}.callbar a+a{border-left:1px solid rgba(255,255,255,.18)}body{padding-bottom:52px}}

.menu-btn{display:none;min-height:44px;padding:0 14px;border:1px solid var(--line);background:var(--bg);color:inherit;font:500 15px Jost,sans-serif;border-radius:2px;cursor:pointer}
@media(max-width:760px){.menu-btn{display:inline-flex;align-items:center}.nav .btn{display:none}.nav.open .links{display:flex;flex-direction:column;gap:0;width:100%;order:3;border-top:1px solid var(--line);padding-top:6px}.nav.open .links>a,.nav.open .dd-btn{padding:12px 0}.nav.open .dd{display:block}.nav.open .dd-menu{display:block;position:static;box-shadow:none;border:0;padding:0 0 6px 12px;min-width:0}.nav.open .dd-menu a{padding:8px 0}}
"""
HEADER = between("<header>", "</header>", inclusive=True)
HEADER = HEADER.replace('href="#top"', 'href="/"')
HEADER = re.sub(r'href="#(listings|areas|valuation|faq|about|contact)"', r'href="/#\1"', HEADER)
HEADER = HEADER.replace('href="#blog"', 'href="/blog"')
dd = "".join(f'<a role="menuitem" href="/{a["id"]}">{e(a["n"])}</a>' for a in AREAS) + '<a role="menuitem" class="all" href="/#areas">All areas</a>'
HEADER = HEADER.replace('<div class="dd-menu" id="ddmenu" role="menu"></div>', f'<div class="dd-menu" id="ddmenu" role="menu">{dd}</div>')
HEADER = HEADER.replace('<a class="btn" href="/#contact">Contact Gregg</a>', '<a class="btn" href="/#contact">Contact Gregg</a><button class="menu-btn" id="menuBtn" aria-expanded="false" aria-controls="navLinks">☰ Menu</button>')
HEADER = HEADER.replace('<div class="links">', '<div class="links" id="navLinks">')
FOOTER = between('<footer class="band">', "</footer>", inclusive=True).replace('<span id="yr"></span>', str(datetime.date.today().year))

SHARED_JS = """
{const m=document.getElementById("menuBtn"),n=document.querySelector(".nav");if(m)m.addEventListener("click",()=>{const o=n.classList.toggle("open");m.setAttribute("aria-expanded",o)});
const d=document.querySelector(".dd-btn");if(d)d.addEventListener("click",ev=>{if(matchMedia("(hover: none)").matches&&!n.classList.contains("open")){const p=d.parentElement;if(!p.classList.contains("open")){ev.preventDefault();p.classList.add("open")}}});}
"""

def page(path, title, desc, body, image="/header.jpg", script="", ld=None):
    url = SITE + ("/" if path == "" else "/" + path)
    ldj = f'<script type="application/ld+json">{json.dumps(ld)}</script>' if ld else ""
    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{NAME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}{image}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/headshot.jpg">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bodoni+Moda:opsz,wght@6..96,500;6..96,600&family=Jost:wght@400;500;600&display=swap" rel="stylesheet">
<style>{CSS}</style>
{ldj}
</head>
<body>
{HEADER}
{body}
{FOOTER}
<nav class="callbar" aria-label="Contact Gregg"><a href="tel:+18037306633">Call</a><a href="sms:+18037306633">Text</a><a href="mailto:gregg.johnson@cbrealty.com">Email</a></nav>
<script>{SHARED_JS}{script}</script>
</body>
</html>
"""
    fn = "index.html" if path == "" else path + ".html"
    open(os.path.join(out, fn), "w", encoding="utf-8").write(doc)
    return url

def fmt(d):
    y, m, dd = map(int, d.split("-"))
    return datetime.date(y, m, dd).strftime("%B %-d, %Y")

def pcard(p):
    return f'<a class="pcard" href="/blog-{e(p["slug"])}"><small>{e(p.get("tag","Tips"))} · {fmt(p["date"])}</small><b>{e(p["title"])}</b><span>{e(p["summary"])}</span></a>'

urls = []

# ---------- home ----------
home = between('<main id="top">', "</main>", inclusive=True)
cards = "".join(
    f'<a class="acard" href="/{a["id"]}"><img src="/area-{a["id"]}.jpg" alt="{e(a["ph"][3])}" loading="lazy"><span class="acard-b"><b>{e(a["n"])}</b><span>{e(a["d"])}</span><small>{e(a["s"])}</small><em>Explore {e(a["n"])} →</em></span></a>'
    for a in AREAS)
home = home.replace('<div class="agrid" id="agrid"></div>', f'<div class="agrid" id="agrid">{cards}</div>')
teaser = "".join(pcard(p) for p in posts[:3]) or '<p class="lede">New posts are on the way.</p>'
home = re.sub(r'<div class="pgrid" id="pteaser">.*?</div>', f'<div class="pgrid" id="pteaser">{teaser}</div>', home, flags=re.S)
home = home.replace('href="#blog"', 'href="/blog"').replace('href="#top"', 'href="/"')
opts = "".join(f'<option value="{a["u"]}">{e(a["n"])}</option>' for a in AREAS) + '<option value="columbia" selected>All of Columbia</option>'
home = home.replace('<select id="f-area"></select>', f'<select id="f-area">{opts}</select>')
def faqlist(g, hidden):
    items = "".join(f'<details{" open" if i == 0 else ""}><summary>{q}</summary><div><p>{a}</p></div></details>' for i, (q, a) in enumerate(FAQ[g]))
    return f'<div id="faq-{g}"{" hidden" if hidden else ""}>{items}</div>'
home = home.replace('<div id="flist"></div>', f'<div id="flist">{faqlist("buy", False)}{faqlist("sell", True)}</div>')
HOME_JS = """
const $=id=>document.getElementById(id);
const fa=$("f-area"),fl=$("f-link");const setLink=()=>{fl.href="%s"+fa.value+"/"};fa.addEventListener("change",setLink);setLink();
$("finder").addEventListener("submit",ev=>ev.preventDefault());
$("ftabs").addEventListener("click",ev=>{const b=ev.target.closest("button");if(!b)return;for(const t of ev.currentTarget.children)t.setAttribute("aria-pressed",t===b);$("faq-buy").hidden=b.dataset.g!=="buy";$("faq-sell").hidden=b.dataset.g!=="sell"});
const q=new URLSearchParams(location.search).get("ask");if(q){$("c-topic").value="Buying";$("c-msg").value="I'd like to learn more about homes in "+q.slice(0,60)+"."}
function wire(id,doneId,what){const f=$(id),d=$(doneId);f.addEventListener("submit",ev=>{ev.preventDefault();let ok=true;
for(const i of f.querySelectorAll("[required]")){const er=i.parentElement.querySelector(".err"),v=i.value.trim();let m="";if(!v)m="Please fill this in.";else if(i.type==="email"&&!/^\\S+@\\S+\\.\\S+$/.test(v))m="Please enter a valid email.";if(er)er.textContent=m;if(m&&ok){i.focus();ok=false}}
if(!ok)return;const n=f.querySelector("[autocomplete=name]").value.trim().split(" ")[0];
const lines=[...f.querySelectorAll("input,select,textarea")].filter(i=>i.value.trim()).map(i=>{const l=f.querySelector('label[for="'+i.id+'"]');return (l?l.textContent:i.id)+": "+i.value.trim()});
const subj=(what==="message"?"Website inquiry from ":"Home valuation request from ")+f.querySelector("[autocomplete=name]").value.trim();
location.href="mailto:gregg.johnson@cbrealty.com?subject="+encodeURIComponent(subj)+"&body="+encodeURIComponent(lines.join("\\n")+"\\n\\nSent from schomefinder.com");
d.textContent="Thank you, "+n+". Your email app should open with your "+what+" ready to send. If it doesn't, call or text Gregg at (803) 730-6633 or email gregg.johnson@cbrealty.com.";d.classList.add("on")})}
wire("valForm","valDone","valuation request");wire("cForm","cDone","message");
""" % CBH
agent_ld = {"@context": "https://schema.org", "@type": "RealEstateAgent", "name": NAME, "url": SITE + "/",
    "image": SITE + "/headshot.jpg", "logo": SITE + "/header.jpg", "telephone": "+1-803-730-6633", "email": "gregg.johnson@cbrealty.com",
    "address": {"@type": "PostalAddress", "streetAddress": "7464 Woodrow St", "addressLocality": "Irmo", "addressRegion": "SC", "postalCode": "29063", "addressCountry": "US"},
    "areaServed": [a["n"] + ", SC" for a in AREAS], "founder": {"@type": "Person", "name": "Gregg Johnson"},
    "description": "Gregg Johnson, REALTOR® with Coldwell Banker Realty, helps buyers and sellers across Columbia, Lexington, Irmo, Chapin and Lake Murray, SC."}
urls.append(page("", "Gregg Johnson Real Estate | Columbia, Lexington & Lake Murray Homes",
    "Gregg Johnson, REALTOR® with Coldwell Banker Realty, helps you buy and sell homes in Columbia, Lexington, Irmo, Chapin and on Lake Murray, SC. Call (803) 730-6633.",
    home, script=HOME_JS, ld=agent_ld))

# ---------- area pages ----------
for a in AREAS:
    others = "".join(f'<a href="/{x["id"]}">{e(x["n"])}</a>' for x in AREAS if x is not a)
    cc = "" if a["ph"][1] == "CC0" else ", cropped"
    body = f"""<main>
<div class="abanner"><img src="/area-{a['id']}.jpg" alt="{e(a['ph'][3])}"><div class="abanner-t"><a href="/#areas" class="back">← All areas</a><h1>{e(a['n'])}, SC homes and real estate</h1><p>{e(a['d'])}</p></div></div>
<p class="credit">Photo: {e(a['ph'][3])}, by {e(a['ph'][0])}, <a href="{e(a['ph'][2])}" target="_blank" rel="noopener">{e(a['ph'][1])}</a>{cc}</p>
<section class="band"><div class="wrap apage">
<div><span class="rule"></span><h2>Living in {e(a['n'])}</h2>{''.join(f'<p>{e(t)}</p>' for t in a['p'])}
<h3 style="margin:28px 0 12px">What people love</h3><ul class="hl">{''.join(f'<li>{e(t)}</li>' for t in a['h'])}</ul></div>
<aside class="facts-box"><h3>Quick facts</h3><dl><dt>County</dt><dd>{e(a['c'])}</dd><dt>Public schools</dt><dd>{e(a['s'])}</dd><dt>Getting around</dt><dd>{e(a['r'])}</dd></dl>
<a class="btn" href="{CBH}{a['u']}/" target="_blank" rel="noopener" style="width:100%">Homes for sale in {e(a['n'])}</a>
<a class="btn ghost" href="/?ask={urllib.parse.quote(a['n'])}#contact" style="width:100%;margin-top:10px">Ask Gregg about {e(a['n'])}</a>
<p class="note">School assignments depend on the exact address. Always confirm with the district.</p></aside>
</div></section>
<section class="band faq"><div class="wrap"><h3>Explore other areas</h3><div class="others">{others}</div></div></section>
</main>"""
    ld = {"@context": "https://schema.org", "@type": "WebPage", "name": f"{a['n']}, SC homes and real estate", "about": {"@type": "Place", "name": a["n"] + ", South Carolina"}, "provider": {"@type": "RealEstateAgent", "name": NAME, "telephone": "+1-803-730-6633", "url": SITE + "/"}}
    urls.append(page(a["id"], f"{a['n']}, SC Homes for Sale & Neighborhood Guide | Gregg Johnson",
        f"Thinking of buying or selling in {a['n']}, SC? Local guide to schools, things to love and live homes for sale, from REALTOR® Gregg Johnson. Call {PHONE}.",
        body, image=f"/area-{a['id']}.jpg", ld=ld))

# ---------- blog ----------
grid = "".join(pcard(p) for p in posts) or '<p class="lede">New posts are on the way.</p>'
urls.append(page("blog", "Real Estate Tips & Market Insights | Gregg Johnson Real Estate Blog",
    "Weekly tips on buying, selling and living in Columbia, Lexington, Irmo, Chapin and Lake Murray, SC from REALTOR® Gregg Johnson.",
    f'<main><section class="band"><div class="wrap"><a href="/" class="back" style="color:inherit">← Home</a><span class="rule" style="margin-top:12px"></span><h1>Real estate tips and trends</h1><p class="lede">A new post every week on buying, selling and living in Columbia, Lexington and around Lake Murray.</p><div class="pgrid" style="margin-top:30px">{grid}</div></div></section></main>'))
for p in posts:
    parts = []
    for x in p["body"]:
        if isinstance(x, str): parts.append(f"<p>{e(x)}</p>")
        elif "h" in x: parts.append(f"<h2>{e(x['h'])}</h2>")
        elif "ul" in x: parts.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in x["ul"]) + "</ul>")
    src_html = ""
    if p.get("sources"):
        src_html = '<div class="src"><b>Sources</b><br>' + "<br>".join(f'<a href="{e(s["u"])}" target="_blank" rel="noopener">{e(s["t"])}</a>' for s in p["sources"]) + "</div>"
    more = "".join(pcard(x) for x in [y for y in posts if y is not p][:3])
    body = f"""<main><section class="band"><article class="post"><a href="/blog" class="back" style="color:inherit">← All posts</a><h1>{e(p['title'])}</h1><div class="meta">{e(p.get('tag','Tips'))} · {fmt(p['date'])} · By Gregg Johnson</div>{''.join(parts)}{src_html}
<div class="cta"><b>Questions about buying or selling?</b><p style="margin:6px 0 12px">Call or text me at {PHONE}, or send a message.</p><a class="btn" href="/#contact">Contact Gregg</a></div></article></section>
{f'<section class="band faq"><div class="wrap"><h2 style="font-size:30px;margin-bottom:20px">More from the blog</h2><div class="pgrid">{more}</div></div></section>' if more else ''}</main>"""
    ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "datePublished": p["date"], "description": p["summary"],
          "author": {"@type": "Person", "name": "Gregg Johnson"}, "publisher": {"@type": "Organization", "name": NAME}, "mainEntityOfPage": f"{SITE}/blog-{p['slug']}"}
    urls.append(page("blog-" + p["slug"], f"{p['title']} | Gregg Johnson Real Estate", p["summary"], body, ld=ld))

# ---------- sitemap + robots + 404 ----------
today = datetime.date.today().isoformat()
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n"
open(os.path.join(out, "sitemap.xml"), "w").write(sm)
open(os.path.join(out, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /template\nDisallow: /404\n\nSitemap: {SITE}/sitemap.xml\n")
page("404", "Page not found | Gregg Johnson Real Estate", "That page isn't here.",
     '<main><section class="band"><div class="wrap"><h1>Sorry, that page isn\'t here.</h1><p class="lede">Try the <a href="/">home page</a>, your <a href="/#areas">area guides</a> or the <a href="/blog">blog</a>.</p></div></section></main>')
print(f"Built {len(urls)} pages into {out}")
