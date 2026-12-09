#!/usr/bin/env python3
"""
Builds a self-contained Fueltools Interactive Technical Datasheet HTML
(Official Approved Model: FT FUELTOOLS logo, uppercase codes, zero supplier refs,
draggable CAD pins, live elastomer variants, and 2000x1080 PNG + PDF export).

Usage:
  python3 build_ficha.py <product_config.json> <output.html>
"""
import base64
import json
import mimetypes
import os
import subprocess
import sys
import tempfile


SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE_PATH = os.path.join(SKILL_DIR, "resources", "template_ficha_topologica.html")
LOGO_PATH = os.path.join(SKILL_DIR, "resources", "logo_fueltools.png")


def image_to_data_uri(path: str, max_dim: int = 800, prefer_png: bool = False) -> str:
    ext = os.path.splitext(path)[1].lower()
    use_png = prefer_png or ext == ".png"
    with tempfile.TemporaryDirectory() as tmp:
        out_ext = "png" if use_png else "jpeg"
        out_file = os.path.join(tmp, f"img.{out_ext}")
        cmd = ["sips", "-s", "format", out_ext, "-Z", str(max_dim)]
        if not use_png:
            cmd += ["-s", "formatOptions", "88"]
        cmd += [path, "--out", out_file]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        mime = "image/png" if use_png else "image/jpeg"
        b64 = base64.b64encode(open(out_file, "rb").read()).decode("ascii")
        return f"data:{mime};base64,{b64}"


def main() -> None:
    if len(sys.argv) < 3:
        print("Usage: python3 build_ficha.py <product_config.json> <output.html>")
        sys.exit(1)

    cfg_path = sys.argv[1]
    out_html = sys.argv[2]

    cfg = json.load(open(cfg_path, "r", encoding="utf-8"))

    # Enforce UPPERCASE on official Fueltools codes
    meta = cfg.get("meta", {})
    meta["code"] = str(meta.get("code", "")).upper()
    meta["category"] = str(meta.get("category", "INYECTOR DE COMBUSTIBLE")).upper()
    meta["subcategory"] = str(meta.get("subcategory", "MPI · MULTIPUNTO")).upper()
    meta["badge"] = str(meta.get("badge", "MPI")).upper()
    meta["kits"] = str(meta.get("kits", "")).upper()
    cfg["meta"] = meta

    for part in cfg.get("parts", []):
        part["code"] = str(part.get("code", "")).upper()

    # Encode assets from paths
    asset_paths = cfg.pop("asset_paths", {})
    assets = {
        "logoFt": image_to_data_uri(LOGO_PATH, max_dim=320, prefer_png=True),
    }
    for key, fpath in asset_paths.items():
        if not os.path.exists(fpath):
            raise FileNotFoundError(f"Asset '{key}' not found: {fpath}")
        if key == "cadClean":
            assets[key] = image_to_data_uri(fpath, max_dim=760, prefer_png=True)
        elif key == "injClean":
            assets[key] = image_to_data_uri(fpath, max_dim=760, prefer_png=False)
        else:
            assets[key] = image_to_data_uri(fpath, max_dim=280, prefer_png=False)

    template = open(TEMPLATE_PATH, "r", encoding="utf-8").read()
    assert "/*__CONFIG_JSON__*/{}" in template, "Missing CONFIG placeholder in template"
    assert "/*__ASSETS_JSON__*/{}" in template, "Missing ASSETS placeholder in template"

    rendered = template.replace("/*__CONFIG_JSON__*/{}", json.dumps(cfg, ensure_ascii=False), 1)
    rendered = rendered.replace("/*__ASSETS_JSON__*/{}", json.dumps(assets), 1)

    os.makedirs(os.path.dirname(os.path.abspath(out_html)), exist_ok=True)
    open(out_html, "w", encoding="utf-8").write(rendered)
    print(f"Built Fueltools datasheet: {out_html} ({len(rendered):,} bytes)")


if __name__ == "__main__":
    main()
