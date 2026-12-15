"""ConditionedFloorArea is H2K's above- plus below-grade heated area; component areas only raise it when
OpenStudio-HPXML's check (CFA >= conditioned slab and floor areas) would otherwise fail."""

from h2k_hpxml.core.processors.enclosure import conditioned_floor_surfaces_area


def test_slab_on_grade_and_exposed_floors_are_counted_like_the_validator():
    slabs = [{"InteriorAdjacentTo": "conditioned space", "Area": 818.06}]
    floors = [
        {"InteriorAdjacentTo": "conditioned space", "ExteriorAdjacentTo": "outside", "Area": "60.3"},
        {"InteriorAdjacentTo": "conditioned space", "ExteriorAdjacentTo": "attic - vented", "Area": 900},
    ]
    assert round(conditioned_floor_surfaces_area(slabs, floors), 2) == 878.36


def test_unconditioned_slabs_and_ceilings_to_other_units_are_not_counted():
    slabs = [
        {"InteriorAdjacentTo": "crawlspace - vented", "Area": 500},
        {"InteriorAdjacentTo": "basement - conditioned", "Area": 700},
    ]
    floors = [
        {"InteriorAdjacentTo": "conditioned space", "ExteriorAdjacentTo": "other housing unit", "FloorOrCeiling": "ceiling", "Area": 400},
        {"InteriorAdjacentTo": "conditioned space", "ExteriorAdjacentTo": "basement - unconditioned", "Area": 300},
        {"InteriorAdjacentTo": "garage", "ExteriorAdjacentTo": "outside", "Area": 200},
    ]
    assert conditioned_floor_surfaces_area(slabs, floors) == 1000


def test_no_surfaces_is_zero():
    assert conditioned_floor_surfaces_area([], []) == 0
