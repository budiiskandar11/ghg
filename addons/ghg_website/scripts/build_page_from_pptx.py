#!/usr/bin/env python3
"""
Regenerate data/ghg_carbon_concepts_page.xml and extract ppt/media into static/.
Usage (from repo root):
  python3 addons/ghg_website/scripts/build_page_from_pptx.py /path/to/file.pptx
"""
from __future__ import annotations

import html
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

IMAGE_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
NS_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"


def title_for(slide_idx: int, text: str) -> str:
    t = text.strip()
    if slide_idx == 1:
        return "Sampul materi"
    if len(t) < 80 and "STUDI KASUS" in t:
        return "Studi kasus (ilustrasi)"
    if t == "Creative Thinking" or (t.startswith("Creative Thinking ") and len(t) < 40):
        return f"Slide {slide_idx} (grafik / matriks)"
    t2 = t.replace("Creative Thinking ", "").strip()
    words = t2.split()[:10]
    return " ".join(words) if words else f"Slide {slide_idx}"


def slide_text(z: zipfile.ZipFile, slide_name: str) -> str:
    root = ET.fromstring(z.read(slide_name))
    parts = []
    for t in root.iter(NS_A):
        if t.text:
            parts.append(t.text)
    full = " ".join(parts)
    return re.sub(r"\s+", " ", full).strip()


def parse_rels_image_targets(rels_bytes: bytes) -> dict[str, str]:
    root = ET.fromstring(rels_bytes)
    out: dict[str, str] = {}
    for rel in root:
        if rel.tag.split("}")[-1] != "Relationship":
            continue
        if rel.attrib.get("Type") != IMAGE_REL_TYPE:
            continue
        rid = rel.attrib.get("Id")
        target = rel.attrib.get("Target", "")
        if rid and target:
            out[rid] = target.replace("\\", "/")
    return out


def slide_embed_rids(slide_bytes: bytes) -> list[str]:
    s = slide_bytes.decode("utf-8", errors="ignore")
    rids = re.findall(r'r:(?:embed|link)="(rId\d+)"', s)
    seen: set[str] = set()
    ordered: list[str] = []
    for r in rids:
        if r not in seen:
            seen.add(r)
            ordered.append(r)
    return ordered


def rel_target_to_zip_path(target: str) -> str:
    # ../media/image1.png -> ppt/media/image1.png
    if target.startswith("../"):
        return "ppt/" + target[3:]
    if target.startswith("/"):
        return "ppt" + target
    return "ppt/media/" + target.split("/")[-1]


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: build_page_from_pptx.py <file.pptx>", file=sys.stderr)
        return 1
    pptx = Path(sys.argv[1]).expanduser().resolve()
    if not pptx.is_file():
        print("Missing pptx:", pptx, file=sys.stderr)
        return 1

    addon = Path(__file__).resolve().parents[1]
    static_media = addon / "static" / "src" / "img" / "carbon_concepts" / "media"
    static_media.mkdir(parents=True, exist_ok=True)
    out_xml = addon / "data" / "ghg_carbon_concepts_page.xml"

    with zipfile.ZipFile(pptx, "r") as z:
        slide_names = sorted(
            [n for n in z.namelist() if n.startswith("ppt/slides/slide") and n.endswith(".xml") and "/_rels/" not in n],
            key=lambda x: int(re.search(r"slide(\d+)", x).group(1)),
        )

        # Extract all ppt/media files referenced anywhere (copy whole media folder)
        media_members = [n for n in z.namelist() if n.startswith("ppt/media/") and not n.endswith("/")]
        for m in media_members:
            dest = static_media / Path(m).name
            dest.write_bytes(z.read(m))

        blocks: list[str] = []
        for idx, slide_name in enumerate(slide_names, start=1):
            rel_path = f"ppt/slides/_rels/slide{idx}.xml.rels"
            rid_map: dict[str, str] = {}
            if rel_path in z.namelist():
                rid_map = parse_rels_image_targets(z.read(rel_path))

            slide_bytes = z.read(slide_name)
            text = slide_text(z, slide_name)
            title = title_for(idx, text)

            img_targets: list[str] = []
            for rid in slide_embed_rids(slide_bytes):
                t = rid_map.get(rid)
                if not t:
                    continue
                zp = rel_target_to_zip_path(t)
                if zp in z.namelist() and "/media/" in zp:
                    img_targets.append(Path(zp).name)

            # Dedupe filenames while keeping order
            seen_f: set[str] = set()
            img_files: list[str] = []
            for fn in img_targets:
                if fn not in seen_f:
                    seen_f.add(fn)
                    img_files.append(fn)

            esc_title = html.escape(title)
            esc_text = html.escape(text)
            imgs_html = ""
            for fn in img_files:
                url = f"/ghg_website/static/src/img/carbon_concepts/media/{html.escape(fn)}"
                imgs_html += (
                    f'<figure class="ghg-cc-figure mb-3 mb-lg-0">'
                    f'<img class="img-fluid rounded border bg-white" loading="lazy" src="{url}" alt="{esc_title}"/>'
                    f"</figure>"
                )

            if not imgs_html:
                imgs_html = (
                    '<div class="ghg-cc-figure ghg-cc-figure--empty d-flex align-items-center '
                    'justify-content-center rounded border bg-white text-muted small">'
                    "Tidak ada gambar vektor pada slide ini (teks / bentuk saja)."
                    "</div>"
                )

            blocks.append(
                f"""
        <section class="ghg-cc-slide s_text_block pt-3 pb-3" data-name="Slide {idx}">
          <div class="container">
            <div class="card border-0 shadow-sm overflow-hidden ghg-cc-card">
              <div class="card-header ghg-cc-card__head d-flex align-items-center justify-content-between py-2 px-3">
                <span class="fw-semibold text-white small text-uppercase tracking-wide">Slide {idx}</span>
                <span class="badge bg-white text-primary small">Materi PPT</span>
              </div>
              <div class="card-body p-0">
                <div class="row g-0 align-items-stretch">
                  <div class="col-lg-7 p-3 p-lg-4 ghg-cc-media-col">
                    <div class="ghg-cc-media d-flex flex-column gap-3">
                      {imgs_html}
                    </div>
                  </div>
                  <div class="col-lg-5 p-3 p-lg-4 ghg-cc-text-col">
                    <h2 class="h4 mb-2">{esc_title}</h2>
                    <p class="text-muted small mb-0 ghg-cc-text">{esc_text}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>"""
            )

        body = "\n".join(blocks)

    intro = """<?xml version="1.0" encoding="utf-8"?>
<odoo>
  <template id="carbon_inventory_concepts_layout" name="Konsep Dasar Inventarisasi Karbon">
    <t t-call="website.layout">
      <div id="wrap" class="oe_structure ghg-carbon-concepts">
        <section class="ghg-cc-hero s_title pt-5 pb-5" data-name="Judul">
          <div class="container">
            <div class="row align-items-center g-4">
              <div class="col-lg-8">
                <h1 class="display-5 fw-bold mb-3">Konsep Dasar Inventarisasi Karbon</h1>
                <p class="lead ghg-cc-hero-muted mb-0">
                  Materi presentasi dalam bentuk halaman web: gambar diekstrak dari slide asli,
                  disertai teks agar bisa dicari dan dibaca ringkas.
                </p>
              </div>
              <div class="col-lg-4">
                <div class="ghg-cc-hero-panel p-4 rounded-3">
                  <p class="small text-white mb-2"><strong>Tip:</strong> pada layar lebar, gambar dan teks ditampilkan berdampingan.</p>
                  <p class="small ghg-cc-hero-muted mb-0">URL publik tetap <code class="text-white">/ghg/konsep-inventarisasi-karbon</code></p>
                </div>
              </div>
            </div>
          </div>
        </section>
"""

    footer = f"""
      </div>
    </t>
  </template>

  <record id="page_carbon_inventory_concepts" model="website.page">
    <field name="name">Konsep Dasar Inventarisasi Karbon</field>
    <field name="url">/ghg/konsep-inventarisasi-karbon</field>
    <field name="website_indexed" eval="True"/>
    <field name="is_published" eval="True"/>
    <field name="view_id" ref="ghg_website.carbon_inventory_concepts_layout"/>
  </record>
</odoo>
"""

    out_xml.write_text(intro + body + footer, encoding="utf-8")
    print("Wrote", out_xml)
    print("Media files:", len(list(static_media.iterdir())), "→", static_media)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
