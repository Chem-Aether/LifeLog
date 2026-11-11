import json
from pathlib import Path


with Path("config/application.json").open("r", encoding="utf-8") as file:
    CONFIG = json.load(file)

SERVER = CONFIG["server"]
STORAGE = CONFIG["storage"]
TILES = CONFIG["tiles"]

HOST = SERVER["host"]
PORT = SERVER["port"]
CORS_ORIGINS = SERVER["cors"]["origins"]
CORS_METHODS = SERVER["cors"]["methods"]
CORS_HEADERS = SERVER["cors"]["headers"]

DATA_DIR = Path(STORAGE["data_dir"]).resolve()
POI_PATH = Path(STORAGE["poi"]).resolve()
RAILWAY_ROUTING_PATH = Path(STORAGE["railway_routing"]).resolve()
ADMIN_BOUNDARIES_PATH = Path(STORAGE["admin_boundaries"]).resolve()
AIRPORTS_PATH = Path(STORAGE["airports"]).resolve()
SUBWAY_PATH = Path(STORAGE["subway"]).resolve()

TILE_CACHE_SIZE = TILES["cache_size"]
TILE_MIN_ZOOM = TILES["min_zoom"]
TILE_MAX_ZOOM = TILES["max_zoom"]
SPYDERSERVER_BASE_URL = CONFIG["integrations"]["spyderserver"]["base_url"].rstrip("/")


def load_tile_sources() -> list[dict]:
    return TILES["sources"]
