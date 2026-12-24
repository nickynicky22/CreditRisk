"""Génère les visuels optimisés du frontend à partir des images fournies.

Usage : python scripts/optimize_visuels.py <dossier_images_source>
Produit des fichiers WebP (affichage) et PNG (repli) dans frontend/public/images,
ainsi que le favicon et l'icône Apple dans frontend/public.
"""
from __future__ import annotations

import pathlib
import sys

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "frontend" / "public" / "images"
PUBLIC = ROOT / "frontend" / "public"

SOURCES = {
    # nom de sortie : (fichier source, largeur max, rogner les marges blanches)
    "logo-creditrisk": ("ab31f83cd4b6f0c9bad7ae29843921d5f9ed4e55d71e123ec00e65389350824c.png", 640, True),
    "bandeau-tableau-de-bord": ("316f872436cac43fed76c4a5462cc2141cb211973abad2c42463bbc6ef9a2dd0.png", 1280, False),
    "schema-capacite-remboursement": ("696981e5520c071f5e3b1bfd3541e150372b62b55feb5ba96e20404337a21097.png", 960, True),
    "schema-methodologie-scoring": ("cd1d903340c83c6b863b1b362b8ed0aa56cb7f504b0a84a986f61103a11d76f6.png", 960, True),
    "erreur-404": ("a067f35ff319a5b3f5b20eb0be4e28248974a8f75b55f16df04b55fe44556b1c.png", 600, True),
    "etat-vide-demandes": ("cf15aaa4a96e407a82e14a561a077c334d9a7b8f866341f6741f8cc6c4424ad0.png", 600, True),
    "etat-vide-clients": ("d027b21f494aa90ed0a7b5cdc105757cc6c1b67cb967e003e3679502ec7e80a3.png", 600, True),
}


def flatten_on_white(raw: Image.Image) -> Image.Image:
    """Compose l'image sur fond blanc (les sources sont souvent RGBA)."""
    if raw.mode in ("RGBA", "LA") or "transparency" in raw.info:
        rgba = raw.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.split()[-1])
        return background
    return raw.convert("RGB")


def content_bbox(image: Image.Image, pad: int = 20) -> tuple[int, int, int, int]:
    gray = image.convert("L")
    mask = gray.point(lambda v: 255 if v < 245 else 0)
    bbox = mask.getbbox()
    if bbox is None:
        return 0, 0, image.width, image.height
    x0, y0, x1, y1 = bbox
    return (
        max(0, x0 - pad),
        max(0, y0 - pad),
        min(image.width, x1 + pad),
        min(image.height, y1 + pad),
    )


def resize_to_width(image: Image.Image, max_width: int) -> Image.Image:
    if image.width <= max_width:
        return image
    ratio = max_width / image.width
    return image.resize((max_width, round(image.height * ratio)), Image.LANCZOS)


def save_pair(image: Image.Image, stem: str) -> None:
    png = OUT / f"{stem}.png"
    webp = OUT / f"{stem}.webp"
    image.save(png, "PNG", optimize=True)
    image.save(webp, "WEBP", quality=82, method=6)


def main() -> None:
    src_dir = pathlib.Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    logo_source = None
    for stem, (filename, max_width, trim) in SOURCES.items():
        with Image.open(src_dir / filename) as raw:
            image = flatten_on_white(raw)
            if stem == "logo-creditrisk":
                logo_source = image.copy()
            if trim:
                image = image.crop(content_bbox(image))
            image = resize_to_width(image, max_width)
            save_pair(image, stem)
            print(f"{stem}: {image.size}")

    # Favicon et icône Apple : monogramme CR seul, recadré en carré.
    if logo_source is not None:
        full = content_bbox(logo_source, pad=0)
        block = logo_source.crop(full)
        rows = [
            any(block.getpixel((x, y))[0] < 245 for x in range(block.width))
            for y in range(block.height)
        ]
        first_ink = rows.index(True)
        gap_start = None
        gap_len = 0
        for y in range(first_ink, len(rows)):
            if rows[y]:
                if gap_len >= max(12, block.height // 20):
                    gap_start = y - gap_len
                    break
                gap_len = 0
            else:
                gap_len += 1
        top = block.crop((0, 0, block.width, gap_start or block.height))
        box = content_bbox(top, pad=0)
        mono = top.crop(box)
        side = max(mono.width, mono.height)
        square = Image.new("RGB", (side, side), (255, 255, 255))
        square.paste(mono, ((side - mono.width) // 2, (side - mono.height) // 2))
        square.resize((180, 180), Image.LANCZOS).save(
            PUBLIC / "icone-creditrisk-180.png", "PNG", optimize=True
        )
        square.resize((32, 32), Image.LANCZOS).save(
            PUBLIC / "favicon-32.png", "PNG", optimize=True
        )
        print("favicon et icone Apple générés")


if __name__ == "__main__":
    main()
