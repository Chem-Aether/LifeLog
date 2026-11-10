import math
import gzip
from functools import lru_cache

from .overzoom import overzoom_mvt
from .registry import TileSourceRegistry
from .subway import SubwayTileSource


def tile_center(z: int, x: int, y: int) -> tuple[float, float]:
    size = 1 << z
    longitude = (x + 0.5) / size * 360.0 - 180.0
    latitude = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * (y + 0.5) / size))))
    return longitude, latitude


class TileService:
    def __init__(self, registry: TileSourceRegistry, subway_path, cache_size: int = 512):
        self.registry = registry
        self.subway = SubwayTileSource(subway_path)
        self.get = lru_cache(maxsize=cache_size)(self._get)

    def reload(self) -> None:
        self.get.cache_clear()
        self.registry.reload()

    def _get(self, z: int, x: int, y: int):
        longitude, latitude = tile_center(z, x, y)
        base_result = None
        for source in self.registry.candidates(z, longitude, latitude):
            for source_z in range(min(z, source.max_zoom), source.serve_min_zoom - 1, -1):
                delta = z - source_z
                source_x = x >> delta
                source_y = y >> delta
                tile = source.reader.get(source_z, source_x, source_y)
                if tile is None:
                    continue
                if delta == 0:
                    base_result = (tile, source.id, False)
                else:
                    child_mask = (1 << delta) - 1
                    base_result = (overzoom_mvt(tile, delta, x & child_mask, y & child_mask), source.id, True)
                break
            if base_result is not None:
                break

        subway_tile = self.subway.get(z, x, y)
        if base_result is None and subway_tile is None:
            return None
        if base_result is None:
            merged = subway_tile
            source_id, overzoomed = "subway", False
        elif subway_tile is None:
            return base_result
        else:
            base_tile, source_id, overzoomed = base_result
            base_raw = gzip.decompress(base_tile) if base_tile[:2] == b"\x1f\x8b" else base_tile
            # MVT tiles contain only repeated field-3 layer messages. Concatenating
            # valid Tile messages appends layers without re-encoding the basemap.
            merged = gzip.compress(base_raw + subway_tile, compresslevel=5)
            source_id = f"{source_id},subway"
        if base_result is None:
            merged = gzip.compress(merged, compresslevel=5)
        return merged, source_id, overzoomed
