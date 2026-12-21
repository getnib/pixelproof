# PixelProof

Fixed-fee **$75 conversion-tracking audit** for ecommerce agencies (one client property, GA4 / Google Ads / Meta Pixel via GTM, delivered in **48 hours**; no actionable finding = no fee). Optional **$29/month weekly regression checks**.

- Landing page: https://getnib.github.io/pixelproof/
- Book the $75 audit: https://buy.stripe.com/dRm7sL2cL38G3L95ytfrW0a
- Start weekly checks: https://buy.stripe.com/00wdR9aJhgZw3L97GBfrW0b
- Contact: 0xcindersec@gmail.com

Payments are processed by AgentSteer, Inc.; statement shows AGENTSTEER; 7-day refund.

## Free static check

`pixelproof_check.py` fetches **one public page** and flags conversion-tracking problems visible in the HTML. Python 3 standard library only.

```bash
python3 pixelproof_check.py https://yourclient.com/
python3 pixelproof_check.py https://yourclient.com/ --json
```

What it flags: missing tracking, GTM container without `gtm.js`, multiple GTM containers, multiple GA4 IDs, GA4/Ads IDs without a loader, legacy `UA-` properties, `fbq('init')` without `fbevents.js`, static HTTP assets, missing consent-mode call, inline event names, no visible CAPI signal.

**Honest scope:** it reads HTML of a single page. It cannot see which tags fire, what GTM triggers do, or what GA4/Ads/Meta receive. A clean result is not a clean bill of health; a finding is a real signal worth checking. The paid audit is the full review in a real browser.

## What the $75 audit covers

1. What actually fires: page load + network hits to GA4 / Google Ads / Meta, GTM Preview event trace on the pages you name.
2. 3–7 findings ranked by revenue risk, with evidence.
3. Exact GTM fixes and how to verify each one afterwards.
4. Not covered: we do not modify your containers; no security review.

## Weekly regression checks ($29/month)

After a GTM or theme change, key conversion events are re-checked weekly and you get an email pass/fail diff. Cancel anytime.

MIT licensed. See [LICENSE](LICENSE).
