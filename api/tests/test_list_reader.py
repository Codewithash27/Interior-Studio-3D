"""Furniture list -> furniture, and drawing + list -> room.json."""
import pytest

from app import furniture_list
from app.builder import list_reader
from app.builder.room import make_room
from scripts.make_sample_rooms import make_dxf
from scripts.rooms_data import HALL, KITCHEN


def rows(header, *data):
    return {"columns": header, "rows": [list(map(str, r)) for r in data], "truncated": False}


HEADER = ["item", "width_mm", "depth_mm", "height_mm", "x_mm", "y_mm", "rotation", "colour"]


def test_template_matches_the_hall_drawing(tmp_path):
    """The template's example rows are the hall's sofa, table, TV unit and armchair."""
    path = tmp_path / "list.xlsx"
    path.write_bytes(furniture_list.template_xlsx())
    items = list_reader.read_rows(furniture_list.read_table(path), [])
    hall = {}
    for lab, x, y, w, d, *_ in HALL["items"]:
        hall.setdefault(lab, []).append((x, y, w, d))  # the hall has two armchairs
    for it, name in zip(items, ["3-SEATER SOFA", "COFFEE TABLE", "TV UNIT", "ARMCHAIR"]):
        assert (it["x"], it["y"], it["w"], it["d"]) in hall[name]


def test_turned_furniture_swaps_sides_on_plan():
    notes = []
    items = list_reader.read_rows(rows(HEADER, ["wardrobe", 1800, 600, "", 0, 500, 90, ""]), notes)
    assert (items[0]["w"], items[0]["d"], items[0]["rotation"]) == (600, 1800, 90)
    assert items[0]["h"] == 2100  # usual wardrobe height
    assert notes == []


def test_units_colours_and_column_names():
    header = ["Furniture", "Width (cm)", "Depth (cm)", "Height", "X (m)", "Y (m)", "Facing", "Color"]
    items = list_reader.read_rows(rows(header, ["Bed king", 180, 200, "", 1.2, 0.5, 180, "Walnut veneer"]), [])
    it = items[0]
    assert (it["type"], it["w"], it["d"], it["x"], it["y"]) == ("bed", 1800, 2000, 1200, 500)
    assert it["colour"] == "#6e5238"


def test_wall_items_and_counter_items_get_heights():
    items = list_reader.read_rows(rows(
        HEADER,
        ["base counter", 3000, 600, "", 0, 2400, 0, ""],
        ["sink", 800, 450, "", 1300, 2480, 0, ""],
        ["wall cabinet", 1000, 350, "", 0, 2650, 0, ""],
    ), [])
    by = {i["type"]: i for i in items}
    assert by["sink"]["z"] == 900
    assert by["wall_cabinet"]["z"] == 1500


def test_bad_rows_are_skipped_with_clear_messages():
    notes = []
    items = list_reader.read_rows(rows(
        HEADER,
        ["sofa", "", 900, "", 0, 0, 0, ""],          # no width
        ["table", "abc", 600, "", 0, 0, 0, ""],      # not a number
        ["chair", 500, 500, "", 0, 0, 45, ""],       # odd rotation
        ["", 1, 1, 1, 1, 1, 1, ""],                  # empty name: ignored silently
        ["spaceship", 900, 900, "", 0, 0, 0, "mauve"],  # unknown name and colour: kept
    ), notes)
    assert [i["label"] for i in items] == ["SPACESHIP"]
    assert items[0]["type"] == "item"
    text = " ".join(notes)
    assert "row 2 (sofa)" in text and "row 3 (table)" in text and "row 4 (chair)" in text
    assert "'spaceship' is not a known furniture name" in text and "colour 'mauve'" in text


def test_missing_columns_is_an_error():
    with pytest.raises(list_reader.ListError, match="width"):
        list_reader.read_rows(rows(["item", "x", "y", "depth"], ["sofa", 0, 0, 900]), [])


def test_list_replaces_drawing_furniture(tmp_path):
    dxf = tmp_path / "k.dxf"
    make_dxf(KITCHEN, dxf)
    csv = tmp_path / "list.csv"
    csv.write_text("item;width_mm;depth_mm;x_mm;y_mm\nfridge;700;650;0;0\nisland;1400;800;1300;1250\n")
    room = make_room(dxf, [csv])
    assert [f["label"] for f in room["furniture"]] == ["FRIDGE", "ISLAND"]
    assert room["outline"][2] == [3600, 3000]  # walls still from the drawing
    assert any("instead of the drawing" in n for n in room["notes"])


def test_unusable_list_keeps_drawing_furniture(tmp_path):
    dxf = tmp_path / "k.dxf"
    make_dxf(KITCHEN, dxf)
    csv = tmp_path / "list.csv"
    csv.write_text("name,colour\nsofa,red\n")
    room = make_room(dxf, [csv])
    assert len(room["furniture"]) == len(KITCHEN["items"])
    assert any("missing these columns" in n for n in room["notes"])


def test_furniture_outside_the_room_is_reported(tmp_path):
    dxf = tmp_path / "k.dxf"
    make_dxf(KITCHEN, dxf)
    csv = tmp_path / "list.csv"
    csv.write_text("item,width_mm,depth_mm,x_mm,y_mm\nsofa,2000,900,3000,0\n")
    room = make_room(dxf, [csv])
    assert any("sticks out of the room" in n for n in room["notes"])


def test_master_bedroom_with_its_furniture_list():
    """The real sample drawing + samples/MASTER_BEDROOM_FURNITURE_LIST.xlsx."""
    from pathlib import Path

    samples = Path(__file__).resolve().parents[2] / "samples"
    room = make_room(samples / "MASTER_BEDROOM_PLAN__ELEVATION__FALSE_CEILING.dxf",
                     [samples / "MASTER_BEDROOM_FURNITURE_LIST.xlsx"])
    types = sorted(f["type"] for f in room["furniture"])
    assert types == ["bed", "desk", "desk", "side_table", "side_table", "wardrobe"]
    assert not any("sticks out" in n for n in room["notes"])
    assert len([o for o in room["openings"] if o["type"] == "door"]) == 2
