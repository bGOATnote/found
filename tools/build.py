"""Generate the finder site: one page per item plus a general page and 404 fallback."""
import json
import pathlib
import shutil

ROOT = pathlib.Path(__file__).resolve().parent.parent  # repo root, served by GitHub Pages
ITEMS = {
    "B1": {"name": "North Echo Pro 120", "kind": "board", "stolen": False},
    "B2": {"name": "Duotone Soar SLS 3'7\"", "kind": "board", "stolen": False},
    "B3": {"name": "North Atmos Hybrid 141", "kind": "board", "stolen": False},
    "B4": {"name": "North Atmos #2", "kind": "board", "stolen": False},
    "B5": {"name": "F-One Mitu Pro", "kind": "board", "stolen": False},
    "G1": {"name": "", "kind": "gear", "stolen": False},
}
CONFIG = {
    "owner": "Brandon",
    "phone": "13363378532",
    "phoneDisplay": "+1 336 337 8532",
    "ntfyTopic": "bd-boards-2fe59d726f3cd177",
    "reward": True,
    "items": ITEMS,
}

PAGE = (pathlib.Path(__file__).parent / "page.html").read_text()


def build():
    cfg = json.dumps(CONFIG, ensure_ascii=False)

    def page(item_id):
        return PAGE.replace("__CONFIG__", cfg).replace("__ITEM_ID__", json.dumps(item_id))

    (ROOT / "index.html").write_text(page(""))
    (ROOT / "404.html").write_text(page(""))
    for iid in ITEMS:
        d = ROOT / iid
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(page(iid))  # lowercase paths fall through to 404.html, which reads the path
    (ROOT / "config.json").write_text(json.dumps(CONFIG, ensure_ascii=False, indent=2) + "\n")
    (ROOT / "CNAME").write_text("found.thegoatnote.com\n")
    (ROOT / ".nojekyll").write_text("")
    (ROOT / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    print("pages written")


if __name__ == "__main__":
    build()
