"""DXF reader: the kitchen and hall test drawings must come out exactly as drawn."""
import ezdxf
import pytest

from app.builder import furniture_types as ft
from app.builder.dxf_reader import ReadError, read_dxf
from scripts.make_sample_rooms import make_dxf
from scripts.rooms_data import GUEST_BEDROOM, HALL, KITCHEN, TOILET


@pytest.fixture(params=[KITCHEN, HALL, GUEST_BEDROOM, TOILET], ids=["kitchen", "hall", "guest_bedroom", "toilet"])
def room_and_result(request, tmp_path):
    room = request.param
    path = tmp_path / f"{room['name']}_PLAN_ELEVATION.dxf"
    make_dxf(room, path)
    return room, read_dxf(path)


def test_room_outline_and_name(room_and_result):
    room, r = room_and_result
    w, d = room["size"]
    assert r["outline"] == [[0, 0], [w, 0], [w, d], [0, d]]
    assert r["wall_thickness"] == 150
    assert r["name"] == room["name"].replace("_", " ").title()
    assert r["notes"] == []


def test_door_and_window(room_and_result):
    room, r = room_and_result
    door = [o for o in r["openings"] if o["type"] == "door"]
    window = [o for o in r["openings"] if o["type"] == "window"]
    assert [(o["wall"], o["from"], o["to"]) for o in door] == [(0, *room["door"])]  # south wall
    w0, w1 = room["window"]
    width = room["size"][0]
    # the north wall runs right to left (the outline goes round the room), so it is measured from the right end
    assert [(o["wall"], o["from"], o["to"]) for o in window] == [(2, width - w1, width - w0)]


def test_every_item_found_with_size_and_type(room_and_result):
    room, r = room_and_result
    expected = sorted((lab, x, y, w, d) for lab, x, y, w, d, *_ in room["items"])
    got = sorted((f["label"], f["x"], f["y"], f["w"], f["d"]) for f in r["furniture"])
    assert got == expected
    assert all(f["type"] != "item" for f in r["furniture"])  # every name understood


def test_heights_of_hung_and_counter_items(tmp_path):
    path = tmp_path / "k.dxf"
    make_dxf(KITCHEN, path)
    by_label = {f["label"]: f for f in read_dxf(path)["furniture"]}
    assert by_label["WALL CABINET"]["z"] == 1500
    assert by_label["PENDANT LIGHT"]["z"] == 2150
    assert by_label["SINK"]["z"] == 900 and by_label["HOB"]["z"] == 900  # on the counter
    assert by_label["FRIDGE"]["z"] == 0


def test_furniture_faces_away_from_its_wall(tmp_path):
    path = tmp_path / "h.dxf"
    make_dxf(HALL, path)
    by_label = {f["label"]: f for f in read_dxf(path)["furniture"]}
    assert by_label["3-SEATER SOFA"]["rotation"] == 90  # against the west wall, faces east
    assert by_label["TV UNIT"]["rotation"] == 270  # against the east wall, faces west
    assert by_label["BOOKSHELF"]["rotation"] == 180  # against the south wall, faces north


def test_names_to_types():
    assert ft.match("6FT BY 6FT 3IN BED")[0] == "bed"
    assert ft.match("WALL CABINET")[0] == "wall_cabinet"
    assert ft.match("BEDSIDE TABLE")[0] == "side_table"
    assert ft.match("FOLDING STUDY TABLE")[0] == "desk"
    assert ft.match("3-SEATER SOFA")[0] == "sofa"
    assert ft.match("HANDLE MATCH")[0] == "item"  # not a rug ("MAT" only as a whole word)
    assert ft.match("MASTER BEDROOM")[0] == "item"
    assert ft.match("WC")[0] == "wc" and ft.match("EWC")[0] == "wc"
    assert ft.match("SHOWER AREA")[0] == "shower"
    assert ft.match("WASH BASIN")[0] == "sink"


def test_chairs_face_their_table(tmp_path):
    for room, label, rot in ((GUEST_BEDROOM, "CHAIR", 90), (KITCHEN, "STOOL", 180)):
        path = tmp_path / f"{room['name']}.dxf"
        make_dxf(room, path)
        seats = [f for f in read_dxf(path)["furniture"] if f["label"] == label]
        assert seats and all(f["rotation"] == rot for f in seats)


def test_drawing_without_walls_gives_clear_error(tmp_path):
    doc = ezdxf.new()
    doc.modelspace().add_line((0, 0), (1000, 0))
    path = tmp_path / "empty.dxf"
    doc.saveas(path)
    with pytest.raises(ReadError, match="No room outline"):
        read_dxf(path)


def test_not_a_drawing(tmp_path):
    path = tmp_path / "bad.dxf"
    path.write_text("hello")
    with pytest.raises(ReadError):
        read_dxf(path)


def test_master_bedroom_sample_best_effort():
    """The real sample: walls are loose lines in a block, doors are blocks, the bed is a named block."""
    from pathlib import Path

    sample = Path(__file__).resolve().parents[2] / "samples" / "MASTER_BEDROOM_PLAN__ELEVATION__FALSE_CEILING.dxf"
    r = read_dxf(sample)
    assert r["name"] == "Master Bedroom"
    w, d = r["outline"][2]
    assert 2700 <= w <= 3100 and 3900 <= d <= 4300  # written size 4.23 x 3.03 m
    assert [f["type"] for f in r["furniture"]] == ["bed"]
    assert len([o for o in r["openings"] if o["type"] == "door"]) == 2
    assert any("TOILET" in n for n in r["notes"])  # tells what was not built


def test_l_shaped_room_and_facing(tmp_path):
    from scripts.rooms_data import LIVING_DINING

    path = tmp_path / "LIVING_DINING_PLAN.dxf"
    make_dxf(LIVING_DINING, path)
    r = read_dxf(path)
    assert r["outline"] == [list(p) for p in LIVING_DINING["outline"]]  # the real L shape, not a box
    by = {f["label"]: f for f in r["furniture"]}
    assert len(r["furniture"]) == len(LIVING_DINING["items"])
    assert by["3-SEATER SOFA"]["rotation"] == 90  # back to the left wall, faces right
    assert by["TV UNIT"]["rotation"] == 270  # against the inner wall of the L, faces left
    assert r["notes"] == []


def test_wall_lines_and_furniture_blocks(tmp_path):
    from scripts.rooms_data import STUDY

    path = tmp_path / "STUDY_PLAN.dxf"
    make_dxf(STUDY, path)
    r = read_dxf(path)
    assert r["name"] == "Study Room"
    assert r["outline"][2] == [3400, 3000]  # snapped onto the wall lines (no leak through the door gap)
    assert [(o["type"], o["wall"], o["from"], o["to"]) for o in r["openings"] if o["type"] == "door"] == \
        [("door", 0, 2300, 3200)]
    labels = sorted(f["label"] for f in r["furniture"])
    assert labels == sorted(lab for lab, *_ in STUDY["items"])  # each block once, with a clean name
    assert not any("not built" in n for n in r["notes"])  # sheet titles are not rooms


def test_drawing_without_furniture_plus_list_in_cm(tmp_path):
    import openpyxl

    from app.builder.room import make_room
    from scripts.rooms_data import KIDS_ROOM

    dxf = tmp_path / "KIDS_ROOM_PLAN.dxf"
    make_dxf(KIDS_ROOM, dxf)
    assert read_dxf(dxf)["furniture"] == []
    xlsx = tmp_path / "list.xlsx"
    wb = openpyxl.Workbook()
    for row in KIDS_ROOM["list_rows"]:
        wb.active.append(row)
    wb.save(xlsx)
    room = make_room(dxf, [xlsx])
    bed = next(f for f in room["furniture"] if f["type"] == "bed")
    assert (bed["x"], bed["y"], bed["w"], bed["d"]) == (1300, 1900, 2000, 1000)  # cm -> mm, turned
