"""Post-render step: list the homepage in sitemap.xml as https://davidblazar.com/
rather than .../index.html, so the sitemap matches the page's canonical tag.
Without this, Google sees two addresses for the homepage and flags
"Duplicate without user-selected canonical"."""
import os
import re

out_dir = os.environ.get("QUARTO_PROJECT_OUTPUT_DIR", "_site")
path = os.path.join(out_dir, "sitemap.xml")
if os.path.exists(path):
    with open(path, encoding="utf-8") as f:
        xml = f.read()
    xml = re.sub(r"(<loc>[^<]*/)index\.html(</loc>)", r"\1\2", xml)
    with open(path, "w", encoding="utf-8") as f:
        f.write(xml)
