"""Configuration for 220k-row Retail POS Star Schema, Promotions, and Dynamic RLS."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_RAW_DIR = BASE_DIR / "data" / "raw"
DATA_EXPORT_DIR = BASE_DIR / "data" / "export"
IMAGES_DIR = BASE_DIR / "images"
DOCS_DIR = BASE_DIR / "docs"
ASSETS_DIR = BASE_DIR / "assets"

SNAPSHOT_JSON = ASSETS_DIR / "readout_snapshot.json"
STAR_SCHEMA_PNG = DOCS_DIR / "star_schema_diagram.png"

RANDOM_STATE = 42
POS_ROWS = 220_000

REGIONS = ["North", "South", "West", "East"]

RLS_SECURITY_MAP = [
    {"SecurityKey": 1, "ManagerEmail": "ananya.sharma@retailcorp.in", "ManagerName": "Ananya Sharma", "AssignedRegion": "North", "RoleScope": "Regional Manager"},
    {"SecurityKey": 2, "ManagerEmail": "karthik.rajan@retailcorp.in", "ManagerName": "Karthik Rajan", "AssignedRegion": "South", "RoleScope": "Regional Manager"},
    {"SecurityKey": 3, "ManagerEmail": "rohan.desai@retailcorp.in", "ManagerName": "Rohan Desai", "AssignedRegion": "West", "RoleScope": "Regional Manager"},
    {"SecurityKey": 4, "ManagerEmail": "priya.banerjee@retailcorp.in", "ManagerName": "Priya Banerjee", "AssignedRegion": "East", "RoleScope": "Regional Manager"},
]

PROMO_CATALOG = [
    {"PromotionKey": 1, "PromoCode": "NO_PROMO", "PromoType": "No Promo", "DiscountPct": 0.00, "ActiveDaysTarget": 215},
    {"PromotionKey": 2, "PromoCode": "BANK_8", "PromoType": "Bank Cashback 8%", "DiscountPct": 0.08, "ActiveDaysTarget": 45},
    {"PromotionKey": 3, "PromoCode": "FEST_12", "PromoType": "Festival Bundle 12%", "DiscountPct": 0.12, "ActiveDaysTarget": 40},
    {"PromotionKey": 4, "PromoCode": "FLASH_28", "PromoType": "Flash Clearance 28%", "DiscountPct": 0.28, "ActiveDaysTarget": 35},
    {"PromotionKey": 5, "PromoCode": "MEGA_35", "PromoType": "End-of-Season Mega 35%", "DiscountPct": 0.35, "ActiveDaysTarget": 30},
]
