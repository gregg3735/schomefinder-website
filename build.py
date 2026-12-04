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
@media(max-width:760px){.callbar{display:grid;grid-template-columns:repeat(3,1fr);position:fixed;left:0;right:0;bottom:0;z-index:40;background:var(--navy);border-top:2px solid var(--gold);padding-bottom:env(safe-area-inset-bottom)}.callbar a{color:#fff;text-decoration:none;text-align:center;padding:13px 4px;font:600 15px Inter,sans-serif}.callbar a+a{border-left:1px solid rgba(255,255,255,.18)}body{padding-bottom:52px}}

.menu-btn{display:none;min-height:44px;padding:0 14px;border:1px solid var(--line);background:var(--bg);color:inherit;font:500 15px Inter,sans-serif;border-radius:2px;cursor:pointer}
@media(max-width:1180px){.menu-btn{display:inline-flex;align-items:center}.nav .btn{display:none}.nav.open .links{display:flex;flex-direction:column;gap:0;width:100%;order:3;border-top:1px solid var(--line);padding-top:6px}.nav.open .links>a,.nav.open .dd-btn{padding:12px 0}.nav.open .dd{display:block}.nav.open .dd-menu{display:block;position:static;box-shadow:none;border:0;padding:0 0 6px 12px;min-width:0}.nav.open .dd-menu a{padding:8px 0}}
"""
HEADER = between("<header>", "</header>", inclusive=True)
HEADER = HEADER.replace('href="#top"', 'href="/"')
HEADER = re.sub(r'href="#(listings|areas|valuation|faq|about|contact)"', r'href="/#\1"', HEADER).replace('href="/#about"', 'href="/gregg-johnson"')
HEADER = HEADER.replace('href="#blog"', 'href="/blog"')
HEADER = HEADER.replace('<a href="/blog">Blog</a>', '<a href="/things-to-do">Things to do</a><a href="/where-to-eat">Where to eat</a><a href="/blog">Blog</a>')
dd = "".join(f'<a role="menuitem" href="/{a["id"]}">{e(a["n"])}</a>' for a in AREAS) + '<a role="menuitem" class="all" href="/#areas">All areas</a>'
HEADER = HEADER.replace('<div class="dd-menu" id="ddmenu" role="menu"></div>', f'<div class="dd-menu" id="ddmenu" role="menu">{dd}</div>')
HEADER = HEADER.replace('<a class="btn" href="/#contact">Contact Gregg</a>', '<a class="btn" href="/#contact">Contact Gregg</a><button class="menu-btn" id="menuBtn" aria-expanded="false" aria-controls="navLinks">☰ Menu</button>')
HEADER = re.sub(r'(<a href="/#faq">)[^<]*(</a>)', r'\1Q&amp;A\2', HEADER, count=1)
HEADER = HEADER.replace('<div class="links">', '<div class="links" id="navLinks">')
FOOTER = between('<footer class="band">', "</footer>", inclusive=True).replace('<span id="yr"></span>', str(datetime.date.today().year))
FOOTER = FOOTER.replace('<p>Listing information is deemed reliable but not guaranteed.</p>', '<p><a href="/gregg-johnson" style="color:#fff">About Gregg Johnson</a> · <a href="/things-to-do" style="color:#fff">Things to do</a> · <a href="/where-to-eat" style="color:#fff">Where to eat</a> · <a href="/mortgage-calculator" style="color:#fff">Mortgage calculator</a> · <a href="/lender" style="color:#fff">Speak with a lender</a> · <a href="/weather" style="color:#fff">Weather &amp; lake level</a> · <a href="/blog" style="color:#fff">Blog</a></p><p>Listing information is deemed reliable but not guaranteed.</p>')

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
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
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
SAMEAS = ["https://www.coldwellbankerhomes.com/sc/irmo/agent/gregg-johnson/aid_156986/",
          "https://www.coldwellbanker.com/sc/irmo/agents/gregg-johnson/aid-P00200000FSjwW0qx1X6Nfbtf97W4edQpuIJNPlI"]
PERSON = {"@type": "Person", "@id": SITE + "/gregg-johnson#person", "name": "Gregg Johnson", "jobTitle": "REALTOR®",
          "image": SITE + "/headshot-pro.jpg", "url": SITE + "/gregg-johnson", "telephone": "+1-803-730-6633", "email": "gregg.johnson@cbrealty.com",
          "worksFor": {"@type": "RealEstateAgent", "name": "Coldwell Banker Realty, Irmo & Lake Murray office"},
          "homeLocation": {"@type": "Place", "name": "Irmo, South Carolina"}, "sameAs": SAMEAS}
agent_ld = {"@context": "https://schema.org", "@graph": [
    {"@type": "WebSite", "@id": SITE + "/#website", "url": SITE + "/", "name": "Gregg Johnson Real Estate", "alternateName": ["Gregg Johnson, REALTOR®", "SC Home Finder"]},
    dict({k: v for k, v in agent_ld.items() if k != "@context"}, **{"@id": SITE + "/#agent", "employee": {"@id": SITE + "/gregg-johnson#person"}, "sameAs": SAMEAS}),
    PERSON]}
urls.append(page("", "Gregg Johnson, REALTOR® | Irmo, Lake Murray & Columbia SC Real Estate",
    "Gregg Johnson, REALTOR® with Coldwell Banker Realty, helps you buy and sell homes in Columbia, Lexington, Irmo, Chapin and on Lake Murray, SC. Call (803) 730-6633.",
    home, script=HOME_JS, ld=agent_ld))

# ---------- area pages ----------
DMAP = {"lexington":"lexington","irmo":"irmo","chapin":"chapin","lake-murray":"irmo","west-columbia":"westcola","cayce":"westcola","downtown-columbia":"downtown","blythewood":"blythewood","northeast-columbia":"blythewood","elgin":"blythewood"}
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
<a class="btn ghost" href="/mortgage-calculator" style="width:100%;margin-top:10px">Mortgage calculator</a>
<a class="btn ghost" href="/where-to-eat#{DMAP.get(a['id'],'downtown')}" style="width:100%;margin-top:10px">Where to eat nearby</a>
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

# ---------- things to do ----------
EV = json.load(open(os.path.join(here, "events.json"), encoding="utf-8"))
today_s = datetime.date.today().isoformat()
evs = sorted([x for x in EV["events"] if x.get("end", x["start"]) >= today_s], key=lambda x: (x["start"] if x["start"] >= today_s else today_s, x["start"]))
def evcard(x):
    return f'<li class="ev" data-end="{e(x.get("end", x["start"]))}"><div class="ev-when">{e(x["when"])}</div><div><h3>{e(x["title"])}</h3><p class="ev-where">{e(x["where"])}</p><p>{e(x["desc"])}</p>{f"""<a href="{e(x["url"])}" target="_blank" rel="noopener">Details</a>""" if x.get("url") else ""}</div></li>'
fav = "".join(f'<div class="fav"><h3>{e(f["t"])}</h3><small>{e(f["a"])}</small><p>{e(f["d"])}</p>{f"""<a href="{e(f["u"])}" target="_blank" rel="noopener">Visit website</a>""" if f.get("u") else ""}</div>' for f in EV["favorites"])
upd = datetime.date.fromisoformat(EV["updated"]).strftime("%B %-d, %Y")
EXTRA_CSS = """<style>
.evlist{list-style:none;padding:0;margin:26px 0 0;border-top:1px solid var(--line)}
.ev{display:grid;grid-template-columns:minmax(0,190px) minmax(0,1fr);gap:22px;padding:20px 0;border-bottom:1px solid var(--line)}
.ev-when{font:500 18px/1.3 "Playfair Display",Georgia,serif;color:var(--goldInk)}
.ev h3{margin-bottom:4px}.ev p{margin:4px 0}.ev-where{color:var(--mute);font-size:15px}
.ev a{font-weight:500;font-size:15px}
.favs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,260px),1fr));gap:20px;margin-top:26px}
.fav{background:var(--bg);border:1px solid var(--line);border-top:3px solid var(--gold);padding:20px}
.fav small{color:var(--goldInk);font-weight:500}.fav p{margin:8px 0;font-size:15.5px}.fav a{font-size:15px;font-weight:500}
.wx-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:10px;margin-top:14px}
.wx-day{background:var(--panel);border:1px solid var(--line);padding:12px;text-align:center}
.wx-day b{display:block;font-size:14px}.wx-day span{display:block;font:500 22px "Playfair Display",Georgia,serif;margin:4px 0}.wx-day small{color:var(--mute);font-size:13px;line-height:1.3;display:block}
.wx-now{display:flex;gap:22px;align-items:baseline;flex-wrap:wrap}.wx-now .t{font:500 64px/1 "Playfair Display",Georgia,serif}
.wx-alert{background:light-dark(#fdecea,#3a1418);border-left:4px solid #b3261e;padding:14px 16px;margin:14px 0}
.lake{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(0,1fr);gap:clamp(24px,4vw,60px);align-items:start}
@media(max-width:700px){.ev{grid-template-columns:minmax(0,1fr);gap:4px}.lake{grid-template-columns:minmax(0,1fr)}}
</style>"""
WX_JS = r"""
async function nws(lat,lon,days){const p=await (await fetch("https://api.weather.gov/points/"+lat+","+lon,{headers:{Accept:"application/geo+json"}})).json();
const f=await (await fetch(p.properties.forecast)).json();return f.properties.periods.filter(x=>x.isDaytime).slice(0,days)}
function strip(el,ps){el.innerHTML=ps.map(x=>{const b=document.createElement("div");b.className="wx-day";const n=document.createElement("b");n.textContent=x.name;const t=document.createElement("span");t.textContent=x.temperature+"°";const s=document.createElement("small");s.textContent=x.shortForecast;b.append(n,t,s);return b.outerHTML}).join("")}
"""
TTD_JS = WX_JS + r"""
const td=new Date();const iso=td.getFullYear()+"-"+String(td.getMonth()+1).padStart(2,"0")+"-"+String(td.getDate()).padStart(2,"0");
document.querySelectorAll(".ev").forEach(li=>{if(li.dataset.end<iso)li.remove()});
nws(34.0007,-81.0348,5).then(ps=>strip(document.getElementById("wxStrip"),ps)).catch(()=>{document.getElementById("wxStrip").innerHTML='<p>See the forecast at <a href="https://forecast.weather.gov/MapClick.php?lat=34.0007&lon=-81.0348" target="_blank" rel="noopener">weather.gov</a>.</p>'});
"""
evhtml = "".join(evcard(x) for x in evs) or '<li class="ev"><div></div><div><p>New events are added every week. Check back soon.</p></div></li>'
body = f"""{EXTRA_CSS}<main>
<section class="band"><div class="wrap">
<span class="rule"></span><h1>Things to do in Columbia and the Midlands</h1>
<p class="lede">Upcoming events, local favorites and the weather, from someone who lives here. Updated every week. Last updated {upd}.</p>
<div class="wx-strip" id="wxStrip" aria-live="polite"><p class="note">Loading the Columbia forecast…</p></div>
<p class="note"><a href="/weather">Full forecast and Lake Murray water level →</a> · <a href="/where-to-eat">Where to eat and nightlife →</a></p>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap">
<h2>Upcoming events</h2>
<ul class="evlist">{evhtml}</ul>
<p class="note">Dates and times come from each organizer and can change. Please confirm with the event before you go.</p>
</div></section>
<section class="band faq"><div class="wrap">
<h2>Year-round local favorites</h2>
<p class="lede">The places I recommend to every family moving to the Midlands.</p>
<div class="favs">{fav}</div>
</div></section>
<section class="band contact"><div class="wrap"><h2>Thinking about moving to the Midlands?</h2><p class="lede">I'll help you find the neighborhood that fits the way you want to live.</p><div class="row" style="margin-top:18px"><a class="btn" href="/#areas" style="background:var(--gold);color:var(--navy);border-color:var(--gold)">Explore areas</a><a class="btn ghost" href="/#contact" style="color:#fff">Contact Gregg</a></div></div></section>
</main>"""
ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Upcoming events in Columbia, SC", "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {"@type": "Event", "name": x["title"], "startDate": x["start"], "endDate": x.get("end", x["start"]), "location": {"@type": "Place", "name": x["where"], "address": x["area"] + ", SC"}, "description": x["desc"]}} for i, x in enumerate(evs)]}
urls.append(page("things-to-do", "Things to Do in Columbia SC This Week | Events & Local Favorites",
    "Upcoming events and things to do in Columbia, Lexington, Irmo, Chapin and Lake Murray, SC, plus the local forecast. Updated weekly by REALTOR® Gregg Johnson.",
    body, script=TTD_JS, ld=ld))

# ---------- weather ----------
WXP_JS = WX_JS + r"""
async function now(lat,lon,id){try{const p=await (await fetch("https://api.weather.gov/points/"+lat+","+lon)).json();
const st=await (await fetch(p.properties.observationStations)).json();const o=await (await fetch(st.features[0].id+"/observations/latest")).json();
const c=o.properties.temperature.value;const el=document.getElementById(id);if(c==null)return;el.querySelector(".t").textContent=Math.round(c*9/5+32)+"°F";el.querySelector(".d").textContent=o.properties.textDescription||""}catch(e){}}
async function alerts(lat,lon){try{const a=await (await fetch("https://api.weather.gov/alerts/active?point="+lat+","+lon)).json();const box=document.getElementById("alerts");
a.features.slice(0,3).forEach(f=>{const d=document.createElement("div");d.className="wx-alert";const h=document.createElement("b");h.textContent=f.properties.event;const p=document.createElement("p");p.style.margin="4px 0 0";p.textContent=f.properties.headline||"";d.append(h,p);box.append(d)})}catch(e){}}
now(34.0007,-81.0348,"nowCola");alerts(34.0007,-81.0348);
nws(34.0007,-81.0348,7).then(ps=>strip(document.getElementById("wxCola"),ps)).catch(()=>{document.getElementById("wxCola").innerHTML='<p>Forecast unavailable right now. See <a href="https://forecast.weather.gov/MapClick.php?lat=34.0007&lon=-81.0348" target="_blank" rel="noopener">weather.gov</a>.</p>'});
nws(34.1013,-81.2665,7).then(ps=>strip(document.getElementById("wxLake"),ps)).catch(()=>{document.getElementById("wxLake").innerHTML='<p>Forecast unavailable right now. See <a href="https://forecast.weather.gov/MapClick.php?lat=34.1013&lon=-81.2665" target="_blank" rel="noopener">weather.gov</a>.</p>'});
"""
body = f"""{EXTRA_CSS}<main>
<section class="band"><div class="wrap">
<span class="rule"></span><h1>Columbia and Lake Murray weather</h1>
<p class="lede">Live forecasts from the National Weather Service, plus Lake Murray water level information for boaters and lake homeowners.</p>
<div id="alerts"></div>
<div class="wx-now" id="nowCola"><span class="t">–</span><span><b>Columbia right now</b><br><span class="d" style="color:var(--mute)">Loading current conditions…</span></span></div>
<h2 style="margin-top:34px">Columbia 7-day forecast</h2>
<div class="wx-strip" id="wxCola"><p class="note">Loading…</p></div>
<h2 style="margin-top:34px">Lake Murray 7-day forecast</h2>
<div class="wx-strip" id="wxLake"><p class="note">Loading…</p></div>
<p class="note">Forecast data: National Weather Service, Columbia office. <a href="https://www.weather.gov/cae/" target="_blank" rel="noopener">weather.gov/cae</a></p>
</div></section>
<section class="band faq"><div class="wrap lake">
<div><span class="rule"></span><h2>Lake Murray water level</h2>
<p>Dominion Energy manages Lake Murray and posts the current water level online. In summer the lake is usually kept near 358 feet.</p>
<p>This fall and winter, Dominion Energy is drawing the lake down to about 350 feet to control aquatic vegetation. The lake is expected to stay near that level through the end of January 2027, then refill to its normal summer level by late spring, depending on rainfall.</p>
<p>A drawdown is a good time for lake homeowners to inspect and repair docks, seawalls and shorelines. If you're shopping for a lake home, it's also a chance to see how a cove looks at low water.</p>
<a class="btn" href="https://dominionenergy.com/LakeMurray" target="_blank" rel="noopener">Check today's lake level</a></div>
<aside class="facts-box"><h3>Thinking about a lake home?</h3><p>Water depth, dock permits and shoreline rules matter as much as the view. I'll help you sort it all out.</p><a class="btn" href="/lake-murray" style="width:100%">Lake Murray guide</a><a class="btn ghost" href="/blog-buying-on-lake-murray" style="width:100%;margin-top:10px">7 questions to ask first</a></aside>
</div></section>
</main>"""
urls.append(page("weather", "Columbia SC & Lake Murray Weather Forecast and Lake Level | Gregg Johnson",
    "Live 7-day forecasts for Columbia and Lake Murray, SC from the National Weather Service, plus Lake Murray water level and drawdown information.",
    body, script=WXP_JS))


# ---------- mortgage calculator ----------
RATE, RATE_ASOF = 7.21, "November 25, 2026"
CALC_CSS = """<style>
.calc{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:clamp(24px,4vw,56px);align-items:start;margin-top:26px}
.calc label{display:block;font-weight:500;font-size:15px;margin:16px 0 6px}
.calc input,.calc select{width:100%;font:inherit;padding:11px 12px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
.calc .two{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.calc input[type=range]{padding:0;border:0;background:none;accent-color:var(--gold)}
.res{background:var(--navy);color:#fff;padding:clamp(22px,3vw,34px);position:sticky;top:96px}
.res .big{font:500 clamp(42px,6vw,60px)/1.05 "Playfair Display",Georgia,serif;margin:6px 0 2px;color:#fff}
.res table{width:100%;border-collapse:collapse;margin:18px 0}.res td{padding:9px 0;border-bottom:1px solid rgba(255,255,255,.18)}.res td:last-child{text-align:right;font-variant-numeric:tabular-nums}
.res .bar{display:flex;height:12px;margin-top:14px;overflow:hidden}.res .bar span{display:block}
.res small{color:rgba(255,255,255,.75);display:block;line-height:1.45}
@media(max-width:800px){.calc{grid-template-columns:minmax(0,1fr)}.res{position:static}}
</style>"""
CALC_JS = r"""
const $=id=>document.getElementById(id);const fm=n=>"$"+Math.round(n).toLocaleString("en-US");
let taxEdited=false,insEdited=false;
$("tax").addEventListener("input",()=>taxEdited=true);$("ins").addEventListener("input",()=>insEdited=true);
function calc(){const P=+$("price").value||0,dp=+$("down").value,r=(+$("rate").value||0)/1200,n=+$("term").value*12;
$("downOut").textContent=dp+"% · "+fm(P*dp/100);
if(!taxEdited)$("tax").value=Math.round(P*0.0055/10)*10;if(!insEdited)$("ins").value=Math.round((1200+P*0.0015)/10)*10;
const L=P*(1-dp/100),pi=r?L*r/(1-Math.pow(1+r,-n)):L/n,tx=(+$("tax").value||0)/12,ins=(+$("ins").value||0)/12,hoa=+$("hoa").value||0,pmi=dp<20?L*0.005/12:0;
const t=pi+tx+ins+hoa+pmi;$("total").textContent=fm(t)+"/mo";
const rows=[["Principal & interest",pi,"#c4a052"],["Property taxes",tx,"#8fa3c9"],["Homeowners insurance",ins,"#d9cdb4"],["HOA",hoa,"#5f7bb0"],["Mortgage insurance (est.)",pmi,"#e8a87c"]].filter(x=>x[1]>0);
$("rows").innerHTML=rows.map(x=>"<tr><td>"+x[0]+"</td><td>"+fm(x[1])+"</td></tr>").join("")+"<tr><td>Loan amount</td><td>"+fm(L)+"</td></tr><tr><td>Cash for down payment</td><td>"+fm(P-L)+"</td></tr>";
$("bar").innerHTML=rows.map(x=>'<span style="width:'+(x[1]/t*100)+'%;background:'+x[2]+'"></span>').join("");
$("pmiNote").style.display=dp<20?"block":"none";}
document.querySelectorAll(".calc input,.calc select").forEach(i=>i.addEventListener("input",calc));
const q=new URLSearchParams(location.search);if(q.get("price"))$("price").value=q.get("price");calc();
"""
body = f"""{CALC_CSS}<main>
<section class="band"><div class="wrap">
<span class="rule"></span><h1>Mortgage calculator</h1>
<p class="lede">See what a home would really cost each month, including South Carolina property taxes, insurance and HOA dues, not just the loan payment.</p>
<div class="calc">
<form onsubmit="return false" aria-label="Mortgage calculator">
<label for="price">Home price ($)</label><input id="price" type="number" inputmode="numeric" min="0" step="5000" value="400000">
<label for="down">Down payment: <span id="downOut"></span></label><input id="down" type="range" min="0" max="50" step="1" value="20">
<div class="two"><div><label for="rate">Interest rate (%)</label><input id="rate" type="number" inputmode="decimal" min="0" max="20" step="0.125" value="{RATE}"></div>
<div><label for="term">Loan term</label><select id="term"><option value="30">30 years</option><option value="15">15 years</option></select></div></div>
<div class="two"><div><label for="tax">Property taxes ($/year)</label><input id="tax" type="number" inputmode="numeric" min="0" step="50"></div>
<div><label for="ins">Insurance ($/year)</label><input id="ins" type="number" inputmode="numeric" min="0" step="50"></div></div>
<label for="hoa">HOA dues ($/month)</label><input id="hoa" type="number" inputmode="numeric" min="0" step="5" value="0">
<p class="note">The interest rate starts at the national 30-year average from Freddie Mac ({RATE}% as of {RATE_ASOF}). Your rate depends on your credit, loan type and lender.</p>
<p class="note">Taxes and insurance fill in with rough estimates for a primary home in the Midlands until you type your own. Taxes vary by county, school district and whether the home is your legal residence. Second homes and rentals pay much more. <a href="/blog-legal-residence-tax-break">Here's why.</a></p>
</form>
<div class="res" aria-live="polite"><small>Estimated monthly payment</small><div class="big" id="total">–</div>
<div class="bar" id="bar"></div><table><tbody id="rows"></tbody></table>
<small id="pmiNote">With less than 20% down, most conventional loans add mortgage insurance. It's estimated here at 0.5% of the loan per year.</small>
<small style="margin-top:10px">This is an estimate for planning only, not a loan offer. Talk with a lender for exact numbers.</small>
<a class="btn" href="/?ask=Mortgage%20and%20budget#contact" style="width:100%;margin-top:18px;background:var(--gold);color:var(--navy);border-color:var(--gold)">Talk with Gregg about your budget</a>
<a class="btn ghost" href="/lender" style="width:100%;margin-top:10px;color:#fff">Want to speak with a lender?</a></div>
</div></div></section>
</main>"""
urls.append(page("mortgage-calculator", "Mortgage Calculator with SC Taxes & Insurance | Gregg Johnson Real Estate",
    "Estimate your monthly payment on a Columbia, Lexington, Irmo, Chapin or Lake Murray home, including South Carolina property taxes, insurance, HOA and PMI.",
    body, script=CALC_JS))

# ---------- about Gregg ----------
abt = open(os.path.join(here, "old_about.html"), encoding="utf-8").read()
abt = abt.replace('id="about"', '').replace('<h2>About Gregg Johnson</h2>', '<h1>Gregg Johnson, REALTOR®</h1><p style="color:var(--goldInk);font-weight:500;margin-top:-6px">Coldwell Banker Realty · Irmo &amp; Lake Murray office · SC license #42199</p>')
abt = abt.replace('src="headshot.jpg"', 'src="/headshot.jpg"').replace('href="#contact"', 'href="/#contact"')
abt = re.sub(r'<div class="quote">.*?</div>', '', abt, flags=re.S).replace('<a class="btn ghost" href="/gregg-johnson">More about Gregg</a>', '')
body = f"""{EXTRA_CSS}<main>{abt}
<section class="band faq"><div class="wrap">
<h2>Work with Gregg</h2>
<div class="favs">
<div class="fav"><h3>Buying a home</h3><p>Local advice on neighborhoods, schools and value, from first showing to closing day.</p><a href="/#areas">Explore areas →</a></div>
<div class="fav"><h3>Selling a home</h3><p>Pricing, preparation and marketing that get your home seen and sold.</p><a href="/#valuation">What's my home worth? →</a></div>
<div class="fav"><h3>Lake Murray homes</h3><p>Docks, water depth and shoreline rules, from someone who boats here.</p><a href="/lake-murray">Lake Murray guide →</a></div>
<div class="fav"><h3>Contact Gregg</h3><p>Mobile <a href="tel:+18037306633">(803) 730-6633</a><br>Office <a href="tel:+18037322200">(803) 732-2200</a><br><a href="mailto:gregg.johnson@cbrealty.com">gregg.johnson@cbrealty.com</a><br>7464 Woodrow St, Irmo, SC 29063</p><a href="https://www.coldwellbankerhomes.com/sc/irmo/agent/gregg-johnson/aid_156986/" target="_blank" rel="noopener">My Coldwell Banker profile →</a></div>
</div></div></section>
</main>"""
urls.append(page("gregg-johnson", "About Gregg Johnson, REALTOR® in Irmo, SC | Coldwell Banker Realty",
    "Gregg Johnson is a REALTOR® with Coldwell Banker Realty in Irmo, SC: born and raised in Irmo, 23+ years of experience and over $100 million in career sales.",
    body, image="/headshot-pro.jpg", ld={"@context": "https://schema.org", "@type": "ProfilePage", "mainEntity": PERSON}))

# ---------- lender ----------
KK = {"name":"Kevin Kuper","title":"VP of Mortgage Lending","co":"OriginPoint","nmls":"756797","email":"Kevin.Kuper@originpoint.com",
      "mobile":"(803) 361-8249","office":"(803) 704-7082","addr":"111 E Main St, Suite C, Lexington, SC 29072",
      "profile":"https://www.originpoint.com/loan-officers/kevin-kuper-756797",
      "buy":"https://apply.originpoint.com/?loan-purpose=purchase&emp-id=1001818",
      "refi":"https://apply.originpoint.com/?loan-purpose=refinance&emp-id=1001818"}
LCSS = """<style>.lend{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:clamp(24px,4vw,60px);align-items:start;margin-top:26px}
.lcard{background:var(--navy);color:#fff;padding:clamp(22px,3vw,34px)}.lcard h2{color:#fff;margin:14px 0 2px}.lcard p{margin:4px 0;color:#d7dcea}.lcard a.t{color:#fff}
.kmono{width:72px;height:72px;border:2px solid var(--gold);display:grid;place-items:center;font:500 28px "Playfair Display",Georgia,serif;color:var(--gold)}
.ltypes{columns:2;gap:24px;padding-left:18px}.ltypes li{margin:6px 0;break-inside:avoid}
.lsteps{counter-reset:s;list-style:none;padding:0}.lsteps li{counter-increment:s;padding:10px 0 10px 46px;position:relative;border-bottom:1px solid var(--line)}
.lsteps li:before{content:counter(s);position:absolute;left:0;top:10px;width:30px;height:30px;border-radius:50%;background:var(--gold);color:var(--navy);display:grid;place-items:center;font-weight:600}
@media(max-width:800px){.lend{grid-template-columns:minmax(0,1fr)}.lcard{order:-1}.ltypes{columns:1}}</style>"""
tel = lambda p: "tel:+1" + re.sub(r"\D", "", p)
body = f"""{LCSS}<main>
<section class="band"><div class="wrap">
<span class="rule"></span><h1>Want to speak with a lender?</h1>
<p class="lede">Getting pre-approved before you shop shows sellers you're serious and tells you exactly what you can afford. When my clients ask who to call, I point them to a local lender I trust: Kevin Kuper with OriginPoint.</p>
<div class="lend">
<div>
<h2>Why talk to a lender first</h2>
<ol class="lsteps">
<li><b>Know your real budget.</b> A pre-approval looks at your income, credit and savings, so you're not guessing.</li>
<li><b>Make stronger offers.</b> In a competitive situation, sellers usually favor buyers who are already pre-approved.</li>
<li><b>Find the right loan.</b> A lender can compare options side by side, including programs with low down payments.</li>
<li><b>Close on time.</b> Starting early gives you time to sort out paperwork before you're under contract.</li>
</ol>
<h3 style="margin-top:28px">Loan programs available through OriginPoint</h3>
<ul class="ltypes"><li>Conventional loans</li><li>FHA loans</li><li>VA loans for veterans</li><li>USDA loans</li><li>Jumbo loans for higher-priced homes</li><li>Bank statement loans for the self-employed</li><li>Down payment assistance guidance</li><li>Refinancing</li></ul>
<p class="note">Program availability and approval depend on your situation. Ask Kevin which options fit you.</p>
<p style="margin-top:20px"><a href="/mortgage-calculator">Try the mortgage calculator first →</a></p>
</div>
<aside class="lcard">
<div class="kmono" aria-hidden="true">KK</div>
<h2>{KK['name']}</h2>
<p>{KK['title']}, {KK['co']}</p>
<p>NMLS #{KK['nmls']}</p>
<p style="margin-top:14px">Mobile: <a class="t" href="{tel(KK['mobile'])}">{KK['mobile']}</a><br>Office: <a class="t" href="{tel(KK['office'])}">{KK['office']}</a><br><a class="t" href="mailto:{KK['email']}">{KK['email']}</a></p>
<p style="margin-top:10px">{KK['addr']}</p>
<a class="btn" href="{KK['buy']}" target="_blank" rel="noopener" style="width:100%;margin-top:20px;background:var(--gold);color:var(--navy);border-color:var(--gold)">Start your pre-approval</a>
<a class="btn ghost" href="{tel(KK['mobile'])}" style="width:100%;margin-top:10px;color:#fff">Call Kevin</a>
<a class="btn ghost" href="{KK['refi']}" target="_blank" rel="noopener" style="width:100%;margin-top:10px;color:#fff">Refinance</a>
<p style="margin-top:14px;font-size:14px"><a class="t" href="{KK['profile']}" target="_blank" rel="noopener">View Kevin's OriginPoint profile →</a></p>
</aside>
</div>
<p class="note" style="margin-top:30px">You're always free to choose any lender you like. Loan applications, approvals, rates and terms are provided by OriginPoint, not by Gregg Johnson or Coldwell Banker Realty. Not a commitment to lend.</p>
</div></section>
<section class="band contact"><div class="wrap"><h2>Pre-approved? Let's go see some homes.</h2><p class="lede">Send me your wish list and I'll start lining up showings.</p><div class="row" style="margin-top:18px"><a class="btn" href="/#listings" style="background:var(--gold);color:var(--navy);border-color:var(--gold)">Browse homes</a><a class="btn ghost" href="/#contact" style="color:#fff">Contact Gregg</a></div></div></section>
</main>"""
ld = {"@context":"https://schema.org","@type":"WebPage","name":"Speak with a lender: Kevin Kuper, OriginPoint","about":{"@type":"Person","name":KK["name"],"jobTitle":KK["title"],"worksFor":{"@type":"Organization","name":KK["co"]},"telephone":"+1-803-361-8249","email":KK["email"],"url":KK["profile"]}}
urls.append(page("lender", "Get Pre-Approved | Speak with a Lender in Columbia SC | Gregg Johnson",
    "Want to speak with a lender? Get pre-approved with Kevin Kuper, VP of Mortgage Lending at OriginPoint in Lexington, SC (NMLS #756797).",
    body, ld=ld))

# ---------- where to eat ----------
DN = json.load(open(os.path.join(here, "dining.json"), encoding="utf-8"))
def gmap(q): return "https://www.google.com/maps/search/?api=1&query=" + urllib.parse.quote_plus(q)
def dcard(x, night=False):
    meal = "" if night else f'<span class="meal">{e(x["m"])}</span>'
    return f'<div class="fav"><h3>{e(x["t"])}</h3><small>{e(x["k"])}</small>{meal}<p>{e(x["d"])}</p><a href="{gmap(x["q"])}" target="_blank" rel="noopener">Directions &amp; hours on Google →</a></div>'
jump = "".join(f'<a href="#{g["id"]}">{e(g["n"].split(" and ")[0].split(",")[0])}</a>' for g in DN["areas"]) + '<a href="#nightlife">Nightlife</a>'
groups = "".join(f'<section class="band dgroup" id="{g["id"]}"><div class="wrap"><h2>{e(g["n"])}</h2><p class="note" style="margin-top:4px">Handy if you\'re looking at homes in {e(g["near"])}.</p><div class="favs">{"".join(dcard(x) for x in g["items"])}</div></div></section>' for g in DN["areas"])
night = "".join(dcard(x, True) for x in DN["nightlife"])
dupd = datetime.date.fromisoformat(DN["updated"]).strftime("%B %-d, %Y")
DCSS = """<style>.jump{display:flex;flex-wrap:wrap;gap:10px;margin-top:20px}.jump a{border:1px solid var(--line);background:var(--panel);padding:8px 14px;font-size:15px;text-decoration:none;color:var(--ink)}.jump a:hover{border-color:var(--gold)}
.meal{display:inline-block;margin-left:8px;font-size:13px;color:var(--mute)}.dgroup{padding-top:10px;padding-bottom:10px}.dgroup .favs{margin-top:18px}html{scroll-padding-top:90px}</style>"""
body = f"""{EXTRA_CSS}{DCSS}<main>
<section class="band"><div class="wrap">
<span class="rule"></span><h1>In town viewing a home? Here's where to eat.</h1>
<p class="lede">Lunch and dinner spots close to the homes you're touring, plus a few places for a night out. These are local favorites I'm happy to send clients to. Tap any spot for directions, hours and reviews on Google Maps.</p>
<nav class="jump" aria-label="Jump to an area">{jump}</nav>
</div></section>
{groups}
<section class="band faq" id="nightlife"><div class="wrap">
<span class="rule"></span><h2>Nightlife</h2>
<p class="lede">Rooftops, wine bars and late-night fun, mostly around Main Street and the Vista in downtown Columbia.</p>
<div class="favs">{night}</div>
</div></section>
<section class="band"><div class="wrap"><p class="note">Hours, menus and ownership change. Please check Google or call ahead before you go. List last updated {dupd}. Gregg isn't paid by any of these businesses.</p></div></section>
<section class="band contact"><div class="wrap"><h2>Want a tour of the neighborhood, too?</h2><p class="lede">I'll show you the homes and the places nearby that make an area feel like home.</p><div class="row" style="margin-top:18px"><a class="btn" href="/#areas" style="background:var(--gold);color:var(--navy);border-color:var(--gold)">Explore areas</a><a class="btn ghost" href="/#contact" style="color:#fff">Contact Gregg</a></div></div></section>
</main>"""
allspots = [x for g in DN["areas"] for x in g["items"]] + DN["nightlife"]
ld = {"@context": "https://schema.org", "@type": "ItemList", "name": "Restaurants and nightlife near homes for sale in Columbia, SC", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": x["t"], "url": gmap(x["q"])} for i, x in enumerate(allspots)]}
urls.append(page("where-to-eat", "Where to Eat Near Columbia SC Homes | Restaurants & Nightlife | Gregg Johnson",
    "In town viewing homes in Columbia, Irmo, Chapin, Lexington, West Columbia or Blythewood, SC? Local lunch, dinner and nightlife picks from REALTOR® Gregg Johnson.",
    body, ld=ld))

# ---------- sitemap + robots + 404 ----------
today = datetime.date.today().isoformat()
sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n" for u in urls) + "</urlset>\n"
open(os.path.join(out, "sitemap.xml"), "w").write(sm)
open(os.path.join(out, "robots.txt"), "w").write(f"User-agent: *\nAllow: /\nDisallow: /template\nDisallow: /404\n\nSitemap: {SITE}/sitemap.xml\n")
page("404", "Page not found | Gregg Johnson Real Estate", "That page isn't here.",
     '<main><section class="band"><div class="wrap"><h1>Sorry, that page isn\'t here.</h1><p class="lede">Try the <a href="/">home page</a>, your <a href="/#areas">area guides</a> or the <a href="/blog">blog</a>.</p></div></section></main>')
print(f"Built {len(urls)} pages into {out}")
