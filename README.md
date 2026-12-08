# found.thegoatnote.com

Lost-and-found page behind the QR stickers on Brandon's boards and kite gear.
Each sticker opens `found.thegoatnote.com/<ID>` (B1–B5, G1).

## Change things without reprinting

Edit `config.json` on GitHub (pencil icon → Commit). Live within about 10 minutes.

- Mark an item stolen: set `"stolen": true` under its ID. A red notice appears on that item's page.
- Turn the reward line off or on: `"reward": false` / `true`.
- Rename an item: change its `"name"`.
- Phone number: `"phone"` (digits only, with country code) and `"phoneDisplay"`.

## Alerts

Scans, location shares and finder messages arrive in the free **ntfy** app,
subscribed to the topic in `config.json` (`ntfyTopic`).

## Rebuilding the pages

`tools/build.py` regenerates the pages from `tools/page.html`;
`tools/test_site.py` runs the browser checks.
