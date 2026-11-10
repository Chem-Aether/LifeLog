import io
import json
import sqlite3
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw


ICON_SIZE = 72
SPRITE_PADDING = 2
SPRITE_CELL = ICON_SIZE + SPRITE_PADDING * 2
SVG_CONTENT_SIZE = 52


@lru_cache(maxsize=2)
def _build_sprite(path: str, modified_ns: int, file_size: int):
    del modified_ns, file_size
    database = Path(path)
    connection = sqlite3.connect(f"file:{database.as_posix()}?mode=ro", uri=True)
    try:
        rows = connection.execute(
            "SELECT id, data FROM subway_icon ORDER BY id"
        ).fetchall()
    finally:
        connection.close()

    if not rows:
        raise FileNotFoundError("No subway SVG icons are available")

    columns = min(8, len(rows))
    row_count = (len(rows) + columns - 1) // columns
    sprite = Image.new("RGBA", (columns * SPRITE_CELL, row_count * SPRITE_CELL), (0, 0, 0, 0))
    metadata = {}

    # Importing registers SVG support in Pillow; the renderer is bundled in the wheel.
    import pillow_lunasvg  # noqa: F401

    for index, (icon_id, svg) in enumerate(rows):
        with Image.open(io.BytesIO(svg.encode("utf-8"))) as source:
            source.load(scale=SVG_CONTENT_SIZE / max(source.size))
            source.thumbnail((SVG_CONTENT_SIZE, SVG_CONTENT_SIZE), Image.Resampling.LANCZOS)
            icon = source.convert("RGBA")

        card = Image.new("RGBA", (ICON_SIZE, ICON_SIZE), (0, 0, 0, 0))
        draw = ImageDraw.Draw(card)
        draw.rounded_rectangle(
            (0, 0, ICON_SIZE - 1, ICON_SIZE - 1),
            radius=14,
            fill="#ffffff",
            outline="#dce4e8",
            width=2,
        )
        card.alpha_composite(icon, ((ICON_SIZE - icon.width) // 2, (ICON_SIZE - icon.height) // 2))

        column, row = index % columns, index // columns
        x, y = column * SPRITE_CELL + SPRITE_PADDING, row * SPRITE_CELL + SPRITE_PADDING
        sprite.alpha_composite(card, (x, y))
        metadata[f"subway-station-icon-{icon_id}"] = {
            "x": x,
            "y": y,
            "width": ICON_SIZE,
            "height": ICON_SIZE,
            "pixelRatio": 2,
        }

    png = io.BytesIO()
    sprite.save(png, format="PNG", optimize=True)
    return json.dumps(metadata, ensure_ascii=False, separators=(",", ":")).encode("utf-8"), png.getvalue()


def sprite_assets(path: Path):
    if not path.is_file():
        raise FileNotFoundError(f"Subway GeoPackage not found: {path}")
    stat = path.stat()
    return _build_sprite(str(path.resolve()), stat.st_mtime_ns, stat.st_size)
