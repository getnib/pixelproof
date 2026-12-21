#!/usr/bin/env python3
"""PixelProof static conversion-tracking check.

Fetches ONE public page (HTML only) and flags common GA4 / Google Ads / Meta Pixel
setup problems that are visible in the markup. Zero dependencies (stdlib only).

Usage:  python3 pixelproof_check.py https://example.com/ [--json]

HONEST SCOPE: this reads the HTML of one page. It cannot see which tags actually
fire in a browser, what GTM triggers do, or what GA4/Ads/Meta receive. A clean
result here is NOT a clean bill of health; a FAIL here is a real signal worth
checking. The paid PixelProof audit ($75 flat, 48h) is the full review:
https://buy.stripe.com/dRm7sL2cL38G3L95ytfrW0a
"""
import json, re, sys, urllib.request, ssl
from collections import Counter

UA = "Mozilla/5.0 (compatible; PixelProofCheck/1.0; +https://getnib.github.io/pixelproof/)"


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*"})
    with urllib.request.urlopen(req, timeout=25, context=ssl.create_default_context()) as r:
        raw = r.read(2_000_000)
        return r.geturl(), r.status, raw.decode("utf-8", "replace")


def audit(html, final_url):
    f = []
    def add(sev, code, title, detail):
        f.append({"severity": sev, "code": code, "title": title, "detail": detail})

    gtm_ids = sorted(set(re.findall(r"GTM-[A-Z0-9]{4,10}", html)))
    ga4_ids = sorted(set(re.findall(r"\bG-[A-Z0-9]{6,12}\b", html)))
    aw_ids = sorted(set(re.findall(r"\bAW-\d{6,12}\b", html)))
    ua_ids = sorted(set(re.findall(r"\bUA-\d{4,10}-\d{1,4}\b", html)))
    has_gtm_loader = bool(re.search(r"googletagmanager\.com/gtm\.js", html))
    has_gtag_loader = bool(re.search(r"googletagmanager\.com/gtag/js", html))
    has_fbq = bool(re.search(r"fbq\(\s*['\"]init['\"]", html))
    has_fb_script = "connect.facebook.net" in html
    has_consent = bool(re.search(r"gtag\(\s*['\"]consent['\"]|consent\s*,\s*['\"]default['\"]", html))
    has_purchase = bool(re.search(r"['\"]purchase['\"]|['\"]begin_checkout['\"]|['\"]add_to_cart['\"]|['\"]generate_lead['\"]", html))
    has_capi_hint = bool(re.search(r"graph\.facebook\.com/.*events|facebook-conversion-api|fbevents|server[_ -]?side", html, re.I))
    http_assets = re.findall(r"src=['\"]http://[^'\"]+['\"]", html)

    if not (gtm_ids or ga4_ids or aw_ids or has_fbq):
        add("critical", "NO_TRACKING", "No GA4, Google Ads, GTM or Meta Pixel found in the HTML",
            "Nothing measurable was found on this page. Either tracking is injected elsewhere (server/theme app), or this property is sending no conversion data at all.")
    if gtm_ids and not has_gtm_loader:
        add("critical", "GTM_NO_LOADER", "GTM container ID present but gtm.js is not loaded",
            "Found %s but no 'googletagmanager.com/gtm.js' script. The container will never initialise." % ", ".join(gtm_ids))
    if len(gtm_ids) > 1:
        add("high", "MULTI_GTM", "Multiple GTM containers on one page: %s" % ", ".join(gtm_ids),
            "Two GTM containers usually means a theme/plugin injected a second container. Events can double-fire or be missed.")
    if len(ga4_ids) > 1 and has_gtag_loader:
        add("high", "MULTI_GA4", "Multiple GA4 measurement IDs found: %s" % ", ".join(ga4_ids),
            "Check whether all of these are intended; extra IDs usually come from a pasted snippet.")
    if (ga4_ids or aw_ids) and not has_gtag_loader and not gtm_ids:
        add("critical", "TAG_NO_LOADER", "GA4/Ads IDs present but gtag.js is not loaded and there is no GTM container",
            "IDs %s are in the markup but no loader script exists, so no hits are sent." % ", ".join(ga4_ids + aw_ids))
    if ua_ids:
        add("high", "LEGACY_UA", "Legacy Universal Analytics property ID(s) still in the page: %s" % ", ".join(ua_ids),
            "Universal Analytics stopped processing data in 2023. Anything still sending to UA- is lost, and it often means the GA4 event is missing too.")
    if aw_ids and not ga4_ids and not gtm_ids:
        add("medium", "ADS_ONLY", "Google Ads tag found without GA4 on the page",
            "Ads conversions without GA4 means no cross-check between the two; mismatches are the most common silent breakage.")
    if has_fbq and not has_fb_script:
        add("high", "PIXEL_INIT_NO_SCRIPT", "fbq('init') found but the fbevents.js loader is missing",
            "The Pixel is initialised but connect.facebook.net/fbevents.js is not loaded; no events are sent.")
    if has_fb_script and not has_fbq:
        add("medium", "PIXEL_SCRIPT_NO_INIT", "Meta Pixel script loaded but no fbq('init') on this page",
            "Usually harmless if init is in GTM, but verify the Pixel ID is set for this property.")
    if has_fbq and not has_capi_hint:
        add("info", "NO_CAPI_HINT", "No server-side (CAPI) signal visible in the page",
            "Browser-only Pixel is affected by ad blockers and ITP. Worth checking whether CAPI is configured (and deduplicated with event_id).")
    if (gtm_ids or has_gtag_loader or has_fbq) and not has_consent:
        add("info", "NO_CONSENT_MODE", "No consent-mode call found in the page",
            "Not a bug by itself, but if you buy EU/UK traffic, consent mode should be visible here or in GTM.")
    if has_purchase:
        add("info", "HARDCODED_EVENT_NAMES", "Event names like purchase/add_to_cart/generate_lead appear in the page HTML",
            "Confirm these are fired from dataLayer + GTM triggers (not pasted inline), and that value/currency are mapped; inline events break when the theme changes.")
    if http_assets:
        add("medium", "HTTP_ASSETS", "%d script(s) loaded over plain http://" % len(http_assets),
            "Mixed-content scripts are blocked in modern browsers; tracking loaded over http never fires.")
    if not has_gtm_loader and not has_gtag_loader and not has_fbq and (gtm_ids or ga4_ids or aw_ids):
        add("info", "NO_LOADER_CHECK", "Tracking IDs are present but loaded via an unknown mechanism",
            "Take a look at the network tab to confirm the hits go out.")

    checked = []
    if gtm_ids: checked.append("GTM: " + ", ".join(gtm_ids))
    if ga4_ids: checked.append("GA4: " + ", ".join(ga4_ids))
    if aw_ids: checked.append("Google Ads: " + ", ".join(aw_ids))
    if has_fbq: checked.append("Meta Pixel init present")
    if has_consent: checked.append("consent mode call present")
    return {"url": final_url, "checked": checked, "findings": f,
            "summary": dict(Counter(x["severity"] for x in f))}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not args:
        print(__doc__); sys.exit(2)
    url = args[0]
    try:
        final, status, html = fetch(url)
    except Exception as e:
        print("FETCH FAILED:", type(e).__name__, str(e)[:200]); sys.exit(1)
    res = audit(html, final)
    res["http_status"] = status
    if "--json" in sys.argv:
        print(json.dumps(res, indent=1)); return
    print("PixelProof static check — %s (HTTP %s)" % (final, status))
    print("Seen:", "; ".join(res["checked"]) or "nothing")
    sev_rank = {"critical": 0, "high": 1, "medium": 2, "info": 3}
    f = sorted(res["findings"], key=lambda x: sev_rank[x["severity"]])
    if not f:
        print("No static findings. (Static HTML only — a full audit checks what actually fires.)")
    for x in f:
        print("\n[%s] %s — %s\n  %s" % (x["severity"].upper(), x["code"], x["title"], x["detail"]))
    print("\nSummary:", res["summary"])
    print("Static HTML only. Full $75 audit in 48h: https://buy.stripe.com/dRm7sL2cL38G3L95ytfrW0a")


if __name__ == "__main__":
    main()
