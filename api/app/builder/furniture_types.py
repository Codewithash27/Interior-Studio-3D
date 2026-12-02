"""Furniture types: which names mean what, and the usual heights.

Used by the DXF reader and the furniture list reader. The 3D builder draws each type.
Order matters: longer, more specific names come first ("WALL CABINET" before "CABINET").
"""
import re

# (type, words that mean it, default height mm, height above floor mm when hung on a wall/ceiling)
TYPES = [
    ("wall_cabinet", ["WALL CABINET", "WALL UNIT", "OVERHEAD", "LOFT", "UPPER CABINET"], 700, 1500),
    ("tv_unit", ["TV UNIT", "TV CABINET", "MEDIA UNIT", "ENTERTAINMENT UNIT"], 500, 0),
    ("tv", ["TV", "TELEVISION", "SCREEN"], 750, 900),
    ("oven_tower", ["OVEN TOWER", "TALL UNIT", "PANTRY"], 2100, 0),
    ("fridge", ["FRIDGE", "REFRIGERATOR"], 1900, 0),
    ("wc", ["WC", "W C", "COMMODE", "WATER CLOSET", "TOILET SEAT", "EWC"], 800, 0),
    ("shower", ["SHOWER", "SHOWER AREA", "SHOWER ENCLOSURE", "SHOWER CUBICLE"], 2000, 0),
    ("bathtub", ["BATHTUB", "BATH TUB", "TUB"], 550, 0),
    ("sink", ["SINK", "BASIN"], 20, 900),
    ("hob", ["HOB", "COOKTOP", "STOVE", "BURNER"], 20, 900),
    ("island", ["ISLAND"], 900, 0),
    ("counter", ["BASE COUNTER", "COUNTER", "BASE CABINET", "VANITY", "PLATFORM"], 900, 0),
    ("wardrobe", ["WARDROBE", "ALMIRAH", "CLOSET", "CUPBOARD"], 2100, 0),
    ("bookshelf", ["BOOKSHELF", "BOOK SHELF", "SHELF", "RACK", "DISPLAY UNIT"], 2000, 0),
    ("bed", ["BED"], 450, 0),
    ("sofa", ["SOFA", "COUCH", "SEATER", "SECTIONAL"], 850, 0),
    ("armchair", ["ARMCHAIR", "ARM CHAIR", "LOUNGE CHAIR", "ACCENT CHAIR"], 850, 0),
    ("stool", ["STOOL", "OTTOMAN", "POUF"], 650, 0),
    ("chair", ["CHAIR"], 850, 0),
    ("coffee_table", ["COFFEE TABLE", "CENTER TABLE", "CENTRE TABLE"], 420, 0),
    ("side_table", ["SIDE TABLE", "BEDSIDE", "NIGHT STAND", "NIGHTSTAND", "END TABLE"], 550, 0),
    ("dining_table", ["DINING TABLE", "DINING"], 750, 0),
    ("desk", ["STUDY TABLE", "DESK", "WORK TABLE", "DRESSING"], 750, 0),
    ("table", ["TABLE"], 750, 0),
    ("rug", ["RUG", "CARPET", "MAT"], 15, 0),
    ("plant", ["PLANT", "PLANTER"], 1300, 0),
    ("lamp", ["FLOOR LAMP", "LAMP"], 1600, 0),
    ("light", ["PENDANT", "CHANDELIER", "HANGING LIGHT", "LIGHT"], 150, 2150),
    ("curtain", ["CURTAIN", "DRAPE"], 2600, 0),
    ("mirror", ["MIRROR"], 900, 900),
]
UNKNOWN = ("item", 750, 0)

# types that normally hang on a wall or the ceiling
MOUNTED = {"wall_cabinet", "tv", "light", "mirror"}
# types that sit on top of a counter
ON_COUNTER = {"sink", "hob"}


def _words(text: str) -> str:
    return " " + re.sub(r"[^A-Z0-9]+", " ", text.upper()).strip() + " "


def match(name: str) -> tuple[str, int, int]:
    """Name from a drawing or list -> (type, default height, default height above floor)."""
    text = _words(name)
    for type_, words, height, z in TYPES:
        if any(f" {w} " in text for w in words):
            return type_, height, z
    return UNKNOWN


def is_furniture_name(name: str) -> bool:
    return match(name)[0] != UNKNOWN[0]
