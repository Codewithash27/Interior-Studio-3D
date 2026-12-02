"""Layouts of the sample rooms used by make_sample_rooms.py. All sizes in mm.

Each item: (label, x, y, width, depth, height, z_from_floor, colour)
x runs west -> east, y runs south -> north. The door is in the south wall.
"""

KITCHEN = {
    "name": "KITCHEN",
    "title": "Kitchen",
    "size": (3600, 3000),  # width (x), depth (y)
    "height": 2700,
    "door": (1200, 2100),  # x range in the south wall
    "window": (1200, 2400),  # x range in the north wall
    "items": [
        ("FRIDGE", 0, 0, 700, 650, 1900, 0, "#d9d9d6"),
        ("COUNTER", 0, 650, 600, 1750, 900, 0, "#e8e2d6"),
        ("BASE COUNTER", 0, 2400, 3600, 600, 900, 0, "#e8e2d6"),
        ("SINK", 1350, 2480, 800, 440, 20, 900, "#b9c2c7"),
        ("HOB", 2650, 2460, 650, 480, 20, 900, "#3b3b3b"),
        ("WALL CABINET", 0, 2650, 1150, 350, 700, 1500, "#cfc3ae"),
        ("WALL CABINET", 2450, 2650, 1150, 350, 700, 1500, "#cfc3ae"),
        ("OVEN TOWER", 3000, 0, 600, 650, 2100, 0, "#a68a64"),
        ("ISLAND", 1300, 1250, 1400, 800, 900, 0, "#a68a64"),
        ("STOOL", 1450, 850, 350, 350, 650, 0, "#5c4c38"),
        ("STOOL", 1825, 850, 350, 350, 650, 0, "#5c4c38"),
        ("STOOL", 2200, 850, 350, 350, 650, 0, "#5c4c38"),
        ("PENDANT LIGHT", 1400, 1550, 300, 200, 150, 2150, "#b08d57"),
    ],
    "style": {
        "title": "Kitchen style reference",
        "palette": [("Warm white", "#f3eee4"), ("Natural oak", "#a68a64"), ("Brass", "#b08d57"),
                    ("Sage green", "#9aa98f"), ("Quartz grey", "#d9d9d6")],
        "notes": ["Handleless doors, matt finish", "Oak island with quartz top",
                  "Brass pendant lights over the island", "Open shelf above the sink"],
    },
}

HALL = {
    "name": "HALL",
    "title": "Hall (living room)",
    "size": (5000, 4000),
    "elevation": "east",  # the TV wall
    "height": 2800,
    "door": (300, 1200),
    "window": (1500, 3500),
    "items": [
        ("RUG", 1300, 1000, 2700, 2000, 15, 0, "#c9b89c"),
        ("3-SEATER SOFA", 300, 900, 950, 2300, 850, 0, "#8c7b6a"),
        ("COFFEE TABLE", 1800, 1600, 1100, 650, 420, 0, "#6e5238"),
        ("TV UNIT", 4500, 1100, 450, 1900, 500, 0, "#a68a64"),
        ("TV", 4860, 1350, 80, 1400, 800, 900, "#222222"),
        ("ARMCHAIR", 1700, 3000, 850, 800, 850, 0, "#9aa98f"),
        ("ARMCHAIR", 3000, 3000, 850, 800, 850, 0, "#9aa98f"),
        ("SIDE TABLE", 300, 3350, 500, 500, 550, 0, "#6e5238"),
        ("BOOKSHELF", 3400, 0, 1300, 400, 2000, 0, "#cfc3ae"),
        ("PLANT", 4450, 3450, 450, 450, 1300, 0, "#5f7f52"),
        ("FLOOR LAMP", 400, 400, 350, 350, 1600, 0, "#b08d57"),
    ],
    "style": {
        "title": "Hall style reference",
        "palette": [("Ivory", "#f6f0e4"), ("Taupe fabric", "#8c7b6a"), ("Walnut", "#6e5238"),
                    ("Sage", "#9aa98f"), ("Brass", "#b08d57")],
        "notes": ["Low 3-seater sofa in taupe fabric", "Walnut coffee and side tables",
                  "Two sage armchairs by the window", "Wall-mounted TV over an oak unit"],
    },
}

GUEST_BEDROOM = {
    "name": "GUEST_BEDROOM",
    "title": "Guest bedroom",
    "size": (3600, 3300),
    "height": 2800,
    "door": (2600, 3500),
    "window": (1200, 2600),
    "elevation": "north",
    "items": [
        ("QUEEN BED", 0, 900, 2100, 1650, 450, 0, "#cdbfa8"),
        ("SIDE TABLE", 0, 400, 450, 450, 550, 0, "#6e5238"),
        ("SIDE TABLE", 0, 2600, 450, 450, 550, 0, "#6e5238"),
        ("WARDROBE", 600, 0, 1800, 600, 2100, 0, "#cfc3ae"),
        ("STUDY TABLE", 3000, 1300, 600, 1200, 750, 0, "#a68a64"),
        ("CHAIR", 2500, 1700, 450, 450, 850, 0, "#6e5238"),
        ("ARMCHAIR", 2800, 2600, 800, 700, 850, 0, "#9aa98f"),
        ("CURTAIN", 1100, 3180, 1600, 120, 2600, 0, "#d8cfc0"),
        ("PLANT", 2350, 2700, 400, 400, 1300, 0, "#5f7f52"),
    ],
    "style": {
        "title": "Guest bedroom style reference",
        "palette": [("Warm white", "#f3eee4"), ("Linen", "#cdbfa8"), ("Walnut", "#6e5238"),
                    ("Sage", "#9aa98f"), ("Brass", "#b08d57")],
        "notes": ["Queen bed with an upholstered headboard", "Walnut bedside tables",
                  "Sliding wardrobe in light oak", "Study corner by the window"],
    },
}

TOILET = {
    "name": "TOILET",
    "title": "Toilet",
    "size": (2400, 1800),
    "height": 2700,
    "door": (200, 950),
    "window": (1550, 2150),
    "elevation": "north",
    "items": [
        ("VANITY", 0, 900, 550, 850, 850, 0, "#a68a64"),
        ("WASH BASIN", 120, 1060, 380, 520, 20, 850, "#f7f7f5"),
        ("MIRROR", 0, 1000, 60, 650, 800, 1100, "#c9d6dc"),
        ("WC", 750, 1150, 400, 650, 800, 0, "#f7f7f5"),
        ("SHOWER", 1500, 900, 900, 900, 2000, 0, "#dfe9ec"),
    ],
    "style": {
        "title": "Toilet style reference",
        "palette": [("White", "#f7f7f5"), ("Stone grey", "#b9b5ac"), ("Oak", "#a68a64"),
                    ("Glass", "#dfe9ec"), ("Brushed steel", "#9a9a96")],
        "notes": ["Wall-hung WC", "Oak vanity with a white basin", "Glass shower in the corner",
                  "Large mirror over the vanity"],
    },
}

# --- Test set 1: L-shaped living + dining room; furniture named inside its outline ---
LIVING_DINING = {
    "name": "LIVING_DINING",
    "title": "Living and dining room (L-shaped)",
    "size": (6000, 4800),
    "outline": [(0, 0), (6000, 0), (6000, 2700), (3800, 2700), (3800, 4800), (0, 4800)],
    "height": 2900,
    "door": (600, 1500),
    "window": (900, 2900),
    "elevation": "north",
    "items": [
        ("RUG", 1250, 2900, 1300, 1600, 15, 0, "#c9b89c"),
        ("3-SEATER SOFA", 150, 2500, 950, 2200, 850, 0, "#5d6b7a"),
        ("COFFEE TABLE", 1500, 3200, 650, 1000, 420, 0, "#6e5238"),
        ("TV UNIT", 3350, 2900, 450, 1700, 500, 0, "#2f2f2f"),
        ("TV", 3730, 3150, 70, 1200, 750, 950, "#1f1f1f"),
        ("ARMCHAIR", 2000, 4050, 800, 700, 850, 0, "#b08d57"),
        ("PLANT", 150, 1700, 450, 450, 1300, 0, "#5f7f52"),
        ("BOOKSHELF", 1800, 0, 1200, 400, 2000, 0, "#cfc3ae"),
        ("DINING TABLE", 3800, 900, 1600, 900, 750, 0, "#8a5a33"),
        ("CHAIR", 3950, 400, 450, 450, 850, 0, "#2f2f2f"),
        ("CHAIR", 4750, 400, 450, 450, 850, 0, "#2f2f2f"),
        ("CHAIR", 3950, 1850, 450, 450, 850, 0, "#2f2f2f"),
        ("CHAIR", 4750, 1850, 450, 450, 850, 0, "#2f2f2f"),
        ("PENDANT LIGHT", 4200, 1200, 400, 300, 150, 2150, "#b08d57"),
        ("DISPLAY UNIT", 5600, 400, 400, 1800, 1800, 0, "#cfc3ae"),
    ],
    "style": {
        "title": "Living and dining style reference",
        "palette": [("Warm white", "#f3eee4"), ("Slate blue", "#5d6b7a"), ("Walnut", "#6e5238"),
                    ("Brass", "#b08d57"), ("Charcoal", "#2f2f2f")],
        "notes": ["Slate blue 3-seater facing the TV wall", "Walnut coffee table on a sand rug",
                  "Dining for four with a brass pendant", "Open display unit in the dining corner"],
    },
}

# --- Test set 2: study room drawn like many real drawings: walls as loose lines, room name with its size,
#     door as a DOOR block, furniture as named blocks (no text labels) ---
STUDY = {
    "name": "STUDY",
    "title": "Study room (wall lines + blocks)",
    "size": (3400, 3000),
    "height": 2750,
    "door": (2300, 3200),
    "window": (800, 2400),
    "elevation": "north",
    "walls_as": "lines",
    "door_as": "block",
    "furniture_as": "blocks",
    "room_label": "STUDY ROOM",
    "label_at": (1900, 1200),
    "items": [
        ("RUG", 1000, 800, 1300, 900, 15, 0, "#c9b89c"),
        ("STUDY DESK", 900, 2350, 1600, 650, 750, 0, "#a68a64"),
        ("OFFICE CHAIR", 1450, 1750, 550, 550, 900, 0, "#2f2f2f"),
        ("BOOKSHELF", 0, 300, 400, 1600, 2000, 0, "#6e5238"),
        ("SOFA 2 SEATER", 2700, 600, 700, 1500, 800, 0, "#7a8b6f"),
        ("SIDE TABLE", 2900, 2150, 450, 450, 550, 0, "#6e5238"),
        ("FLOOR LAMP", 3000, 150, 350, 350, 1600, 0, "#b08d57"),
        ("PLANT", 150, 2450, 450, 450, 1200, 0, "#5f7f52"),
    ],
    "style": {
        "title": "Study room style reference",
        "palette": [("Off white", "#f2efe8"), ("Oak", "#a68a64"), ("Walnut", "#6e5238"),
                    ("Olive", "#7a8b6f"), ("Black", "#2f2f2f")],
        "notes": ["Long oak desk under the window", "Walnut bookshelf on the left wall",
                  "Olive 2-seater for reading", "Warm floor lamp in the corner"],
    },
}

# --- Test set 3: kids room; the drawing has only walls, door and window.
#     All furniture comes from the furniture list, written in centimetres ---
KIDS_ROOM = {
    "name": "KIDS_ROOM",
    "title": "Kids room (furniture from the list, in cm)",
    "size": (3300, 3000),
    "height": 2700,
    "door": (300, 1200),
    "window": (1500, 2700),
    "elevation": "north",
    "furniture_as": "none",
    "items": [],
    "list_rows": [
        ["item", "width_cm", "depth_cm", "height_cm", "x_cm", "y_cm", "rotation", "colour"],
        ["single bed", 100, 200, "", 130, 190, 270, "sage"],
        ["study desk", 120, 60, 75, 0, 140, 90, "white"],
        ["chair", 45, 45, "", 70, 175, 270, "yellow"],
        ["wardrobe", 120, 60, "", 180, 0, 180, "white"],
        ["bookshelf", 80, 35, 150, 20, 265, 0, "oak"],
        ["rug", 150, 100, "", 80, 70, 0, "blue"],
        ["pouf", 60, 60, 40, 220, 100, 0, "pink"],
        ["toy box", 80, 40, 50, 290, 90, 270, "red"],
    ],
    "style": {
        "title": "Kids room style reference",
        "palette": [("White", "#f3f1ec"), ("Sage", "#9aa98f"), ("Sky blue", "#5d7a99"),
                    ("Sunny yellow", "#d9b65a"), ("Oak", "#a68a64")],
        "notes": ["Single bed with the head at the right wall", "Study desk with a yellow chair",
                  "Blue rug in the play area", "Toy box and a soft pouf"],
    },
}

ROOM_SETS = {
    "kitchen_hall": [KITCHEN, HALL],
    "bedroom_toilet": [GUEST_BEDROOM, TOILET],
    "living_dining": [LIVING_DINING],
    "study": [STUDY],
    "kids_room": [KIDS_ROOM],
}
ROOMS = ROOM_SETS["kitchen_hall"]
