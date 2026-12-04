#!/usr/bin/env python3
"""CMLS (Paragon) RETS IDX connector for SCHomeFinder.com.

Runs on GitHub Actions. Uses only the Python standard library.

  python rets_sync.py metadata   -> writes rets-metadata.txt (classes, fields, lookups)
  python rets_sync.py sync       -> writes listings.json (needs rets_fields.json)

Environment:
  RETS_URL       login URL from CMLS
  RETS_USERNAME  e.g. gjohnson_idx
  RETS_PASSWORD  (GitHub secret, never committed)
"""
import base64, http.cookiejar, json, os, re, sys, time, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

UA = "SCHomeFinder/1.0"
RETS_VERSION = "RETS/1.8"


class Rets:
    def __init__(self, url, user, pw):
        self.login_url = url
        self.user, self.pw_len = user, len(pw)
        self.auth = "Basic " + base64.b64encode(f"{user}:{pw}".encode("utf-8")).decode()
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.caps = {}

    def _get(self, url, params=None, timeout=120):
        if params:
            url = url + ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers={
            "Authorization": self.auth, "RETS-Version": RETS_VERSION,
            "User-Agent": UA, "Accept": "*/*"})
        for attempt in range(4):
            try:
                with self.opener.open(req, timeout=timeout) as r:
                    return r.read(), dict(r.headers)
            except urllib.error.HTTPError as e:
                body = e.read()[:300]
                auth = e.headers.get_all("WWW-Authenticate") if e.headers else None
                raise SystemExit(f"HTTP {e.code} from {url.split('?')[0]}\n"
                                 f"  Server accepts: {auth}\n"
                                 f"  Sent: Basic auth for user {self.user!r} (password length {self.pw_len})\n"
                                 f"  Body: {body!r}")
            except Exception as e:  # network hiccup
                if attempt == 3:
                    raise
                time.sleep(5 * (attempt + 1))

    def login(self):
        body, _ = self._get(self.login_url)
        text = body.decode("utf-8", "replace")
        check_reply(text, "Login")
        for line in text.splitlines():
            line = line.strip()
            if "=" in line and not line.startswith("<"):
                k, v = line.split("=", 1)
                self.caps[k.strip().lower()] = urllib.parse.urljoin(self.login_url, v.strip())
        need = [c for c in ("search", "getmetadata") if c not in self.caps]
        if need:
            raise SystemExit(f"Login reply missing capability URLs {need}: {text[:800]}")
        print("Logged in. Capabilities:", ", ".join(sorted(self.caps)))

    def logout(self):
        if "logout" in self.caps:
            try:
                self._get(self.caps["logout"], timeout=30)
            except BaseException:
                pass

    def metadata(self, mtype, mid="0"):
        body, _ = self._get(self.caps["getmetadata"], {"Type": mtype, "ID": mid, "Format": "COMPACT"})
        text = body.decode("utf-8", "replace")
        check_reply(text, f"GetMetadata {mtype} {mid}")
        return text

    def search(self, cls, query, select=None, limit=2500, offset=1, count=1):
        p = {"SearchType": "Property", "Class": cls, "QueryType": "DMQL2", "Query": query,
             "Format": "COMPACT-DECODED", "Limit": str(limit), "Offset": str(offset),
             "StandardNames": "0", "Count": str(count)}
        if select:
            p["Select"] = ",".join(select)
        body, _ = self._get(self.caps["search"], p, timeout=300)
        text = body.decode("utf-8", "replace")
        code = reply_code(text)
        if code == "20201":  # no records found
            return [], 0, False
        check_reply(text, f"Search {cls}")
        rows = parse_compact(text)
        m = re.search(r'<COUNT Records="(\d+)"', text)
        total = int(m.group(1)) if m else len(rows)
        more = "<MAXROWS" in text
        return rows, total, more

    def photo_locations(self, ids, resource="Property", otype="Photo"):
        """Return {listing_id: [url, ...]} using Location=1 (URLs, not image bytes)."""
        if "getobject" not in self.caps:
            return {}
        out = {}
        for i in range(0, len(ids), 50):
            chunk = ids[i:i + 50]
            body, headers = self._get(self.caps["getobject"], {
                "Resource": resource, "Type": otype, "Location": "1",
                "ID": ",".join(f"{x}:*" for x in chunk)}, timeout=300)
            ctype = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
            if "multipart" in ctype:
                b = re.search(r'boundary="?([^";]+)"?', ctype).group(1).encode()
                parts = body.split(b"--" + b)
            else:
                parts = [headers_to_bytes(headers) + b"\r\n\r\n" + body]
            for part in parts:
                head = part.split(b"\r\n\r\n", 1)[0].decode("latin-1")
                cid = re.search(r"(?im)^Content-ID:\s*(\S+)", head)
                loc = re.search(r"(?im)^Location:\s*(\S+)", head)
                if cid and loc:
                    out.setdefault(cid.group(1).strip(), []).append(loc.group(1).strip())
            time.sleep(0.5)
        return out


def headers_to_bytes(h):
    return "\r\n".join(f"{k}: {v}" for k, v in h.items()).encode("latin-1", "replace")


def reply_code(text):
    m = re.search(r'<RETS\s+ReplyCode="(\d+)"', text)
    return m.group(1) if m else None


def check_reply(text, what):
    code = reply_code(text)
    if code not in (None, "0"):
        m = re.search(r'ReplyText="([^"]*)"', text)
        raise SystemExit(f"{what} failed: RETS {code} {m.group(1) if m else ''}")


def _split(s, delim):
    if s.startswith(delim) and s.endswith(delim) and len(s) >= 2:
        s = s[1:-1]
    return s.split(delim)


def parse_compact(text):
    m = re.search(r'<DELIMITER value="([0-9A-Fa-f]{2})"', text)
    delim = chr(int(m.group(1), 16)) if m else "\t"
    cols = re.search(r"<COLUMNS>(.*?)</COLUMNS>", text, re.S)
    if not cols:
        return []
    names = _split(cols.group(1), delim)
    return [dict(zip(names, _split(d, delim))) for d in re.findall(r"<DATA>(.*?)</DATA>", text, re.S)]


def compact_table(text):
    """Parse a COMPACT metadata block into (attrs, [row dicts])."""
    blocks = []
    for m in re.finditer(r"<(METADATA-[A-Z_]+)([^>]*)>(.*?)</\1>", text, re.S):
        attrs = dict(re.findall(r'(\w+)="([^"]*)"', m.group(2)))
        blocks.append((m.group(1), attrs, parse_compact(m.group(3))))
    return blocks


def run_metadata(r):
    lines = [f"CMLS RETS metadata, generated {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())}", ""]
    res = compact_table(r.metadata("METADATA-RESOURCE"))
    for _, _, rows in res:
        for row in rows:
            lines.append(f"RESOURCE {row.get('ResourceID')}  key={row.get('KeyField')}  classes={row.get('ClassCount')}")
    classes = compact_table(r.metadata("METADATA-CLASS", "Property"))
    cls_ids = []
    lines.append("")
    for _, _, rows in classes:
        for row in rows:
            cls_ids.append(row.get("ClassName"))
            lines.append(f"CLASS {row.get('ClassName')}: {row.get('VisibleName')} / {row.get('Description')}")
    lookups_needed = set()
    for c in cls_ids:
        lines += ["", f"=== FIELDS Property:{c} ===", "SystemName | LongName | DataType | MaxLength | Interpretation | LookupName | Searchable"]
        for _, _, rows in compact_table(r.metadata("METADATA-TABLE", f"Property:{c}")):
            for f in rows:
                lines.append(" | ".join(f.get(k, "") for k in ("SystemName", "LongName", "DataType", "MaximumLength", "Interpretation", "LookupName", "Searchable")))
                if f.get("LookupName") and re.search(r"status|type|city|county|area|style|water|subdiv", f.get("LongName", ""), re.I):
                    lookups_needed.add(f["LookupName"])
    for lk in sorted(lookups_needed):
        try:
            blocks = compact_table(r.metadata("METADATA-LOOKUP_TYPE", f"Property:{lk}"))
        except SystemExit as e:
            lines.append(f"(lookup {lk} unavailable: {e})")
            continue
        lines += ["", f"=== LOOKUP {lk} ==="]
        for _, _, rows in blocks:
            for v in rows[:400]:
                lines.append(f"{v.get('Value')} = {v.get('LongValue')}")
    for otype in ("METADATA-OBJECT",):
        try:
            for _, _, rows in compact_table(r.metadata(otype, "Property")):
                lines += ["", "=== OBJECT TYPES ==="] + [f"{o.get('ObjectType')} : {o.get('Description')}" for o in rows]
        except SystemExit as e:
            lines.append(f"(object metadata unavailable: {e})")
    open("rets-metadata.txt", "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"Wrote rets-metadata.txt ({len(lines)} lines)")


def run_sync(r):
    if not os.path.exists("rets_fields.json"):
        print("rets_fields.json not configured yet; nothing to sync.")
        return
    cfg = json.load(open("rets_fields.json", encoding="utf-8"))
    listings = []
    for cls in cfg["classes"]:
        offset, total = 1, None
        while True:
            rows, total, more = r.search(cls["class"], cls["query"], cfg.get("select"), limit=cfg.get("page", 2500), offset=offset)
            for row in rows:
                row["_class"] = cls["class"]
            listings += rows
            print(f"{cls['class']}: {len(rows)} rows (total {total}, offset {offset})")
            if not rows or (not more and offset + len(rows) > (total or 0)):
                break
            offset += len(rows)
            time.sleep(1)
    key = cfg["key"]
    if cfg.get("photos", True):
        ids = [row[key] for row in listings if row.get(key)]
        locs = r.photo_locations(ids)
        for row in listings:
            row["_photos"] = locs.get(row.get(key), [])
    out = {"updated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "count": len(listings), "listings": listings}
    json.dump(out, open("listings.json", "w", encoding="utf-8"), separators=(",", ":"), ensure_ascii=False)
    print(f"Wrote listings.json with {len(listings)} listings")


def main():
    mode = (sys.argv[1] if len(sys.argv) > 1 else "sync").strip().lower()
    url, user, pw = (os.environ.get(k, "").strip() for k in ("RETS_URL", "RETS_USERNAME", "RETS_PASSWORD"))
    if not (url and user and pw):
        raise SystemExit("Missing RETS_URL, RETS_USERNAME or RETS_PASSWORD (add RETS_PASSWORD as a GitHub secret).")
    r = Rets(url, user, pw)
    r.login()
    try:
        run_metadata(r) if mode == "metadata" else run_sync(r)
    finally:
        r.logout()


if __name__ == "__main__":
    main()
