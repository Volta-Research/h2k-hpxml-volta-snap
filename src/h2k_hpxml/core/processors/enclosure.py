"""
Building enclosure processing for H2K to HPXML translation.

This module handles processing of all building enclosure components including walls,
floors, ceilings, foundations, windows, doors, and air infiltration systems.
"""

from ...components.enclosure_basements import get_basements
from ...components.enclosure_ceilings import get_ceilings
from ...components.enclosure_crawlspaces import get_crawlspaces
from ...components.enclosure_floors import get_floors
from ...components.enclosure_infiltration import get_infiltration
from ...components.enclosure_slabs import get_slabs
from ...components.enclosure_walls import get_attached_walls
from ...components.enclosure_walls import get_walls
from ...exceptions import HPXMLGenerationError
from ...utils.logging import get_logger

# Get logger for this module
logger = get_logger(__name__)


_CONDITIONED_SLAB_LOCATIONS = ("conditioned space", "basement - conditioned")
_ATTICS = ("attic - vented", "attic - unvented")
_OTHER_SPACES = ("other housing unit", "other heated space", "other multifamily buffer space", "other non-freezing space")


def conditioned_floor_surfaces_area(slabs, floors):
    """Sum of conditioned slab and floor areas (ft2), as OpenStudio-HPXML's ConditionedFloorArea check counts them:
    slabs in conditioned space or a conditioned basement, and floors in conditioned space that are not over an attic
    and are not ceilings to another unit or space."""

    def area(surface):
        try:
            return float(surface.get("Area", 0) or 0)
        except (TypeError, ValueError):
            return 0.0

    total = sum(area(slab) for slab in slabs if slab.get("InteriorAdjacentTo") in _CONDITIONED_SLAB_LOCATIONS)
    for floor in floors:
        if floor.get("InteriorAdjacentTo") != "conditioned space":
            continue
        exterior = floor.get("ExteriorAdjacentTo")
        if exterior in _ATTICS:
            continue
        if exterior in _OTHER_SPACES and floor.get("FloorOrCeiling") == "ceiling":
            continue
        total += area(floor)
    return total


def process_enclosure_components(h2k_dict, hpxml_dict, model_data, add_test_wall):
    """
    Process all building enclosure components and update HPXML structure.

    Args:
        h2k_dict: Parsed H2K dictionary
        hpxml_dict: Parsed HPXML dictionary
        model_data: ModelData instance for tracking building information
        add_test_wall: Boolean flag for adding test walls

    Returns:
        None: Modifies hpxml_dict and model_data in place

    Raises:
        HPXMLGenerationError: If enclosure processing fails
    """
    logger.info("Processing building enclosure components")

    try:
        # ================ 7. HPXML Section: Enclosure ================
        walls, floors, attics, roofs, windows = [], [], [], [], []
        skylights, doors, rim_joists, foundations = [], [], [], []
        foundation_walls, slabs = [], []
        # Subcomponents (windows, doors, rim joists) all collected through parents

        # Walls
        wall_results = get_walls(h2k_dict, model_data)
        walls = [*walls, *wall_results["walls"]]
        windows = [*windows, *wall_results["windows"]]
        doors = [*doors, *wall_results["doors"]]
        rim_joists = [*rim_joists, *wall_results["rim_joists"]]

        # Exposed Floors
        floor_results = get_floors(h2k_dict, model_data)
        floors = [*floors, *floor_results["floors"]]

        # Ceilings
        ceiling_results = get_ceilings(h2k_dict, model_data)
        attics = [*attics, *ceiling_results["attics"]]
        roofs = [*roofs, *ceiling_results["roofs"]]
        walls = [*walls, *ceiling_results["gable_walls"]]
        skylights = [*skylights, *ceiling_results["skylights"]]
        floors = [*floors, *ceiling_results["ceiling_floors"]]

        # Basements
        basement_results = get_basements(h2k_dict, model_data)
        windows = [*windows, *basement_results["windows"]]
        doors = [*doors, *basement_results["doors"]]
        rim_joists = [*rim_joists, *basement_results["rim_joists"]]
        foundations = [*foundations, *basement_results["foundations"]]
        foundation_walls = [*foundation_walls, *basement_results["foundation_walls"]]
        slabs = [*slabs, *basement_results["slabs"]]
        walls = [*walls, *basement_results["pony_walls"]]
        floors = [*floors, *basement_results["floors"]]

        # Crawlspaces
        crawlspace_results = get_crawlspaces(h2k_dict, model_data)
        windows = [*windows, *crawlspace_results["windows"]]
        doors = [*doors, *crawlspace_results["doors"]]
        rim_joists = [*rim_joists, *crawlspace_results["rim_joists"]]
        foundations = [*foundations, *crawlspace_results["foundations"]]
        foundation_walls = [*foundation_walls, *crawlspace_results["foundation_walls"]]
        slabs = [*slabs, *crawlspace_results["slabs"]]
        floors = [*floors, *crawlspace_results["floors"]]

        # Slab-on-grades
        slab_results = get_slabs(h2k_dict, model_data)
        slabs = [*slabs, *slab_results["slabs"]]

        # Airtightness
        infiltration = get_infiltration(h2k_dict, model_data)

        # Handle attached walls for attached homes
        attached_wall_results = get_attached_walls(h2k_dict, model_data, add_test_wall)
        walls = [*walls, *attached_wall_results["walls"]]

        # xmltodict unparse handles empty dicts/lists
        # Garages between Foundations and Roofs if they are modelled
        hpxml_dict["HPXML"]["Building"]["BuildingDetails"]["Enclosure"] = {
            "AirInfiltration": infiltration,
            **({"Attics": {"Attic": attics}} if attics != [] else {}),
            **({"Foundations": {"Foundation": foundations}} if foundations != [] else {}),
            **({"Roofs": {"Roof": roofs}} if roofs != [] else {}),
            **({"RimJoists": {"RimJoist": rim_joists}} if rim_joists != [] else {}),
            **({"Walls": {"Wall": walls}} if walls != [] else {}),
            **(
                {"FoundationWalls": {"FoundationWall": foundation_walls}}
                if foundation_walls != []
                else {}
            ),
            **({"Floors": {"Floor": floors}} if floors != [] else {}),
            **({"Slabs": {"Slab": slabs}} if slabs != [] else {}),
            **({"Windows": {"Window": windows}} if windows != [] else {}),
            **({"Skylights": {"Skylight": skylights}} if skylights != [] else {}),
            **({"Doors": {"Door": doors}} if doors != [] else {}),
        }

        # ConditionedFloorArea is H2K's above-grade plus below-grade heated floor area. Slab-on-grade and exposed
        # floors are floors of above-grade storeys, already in the above-grade area, so they are not added again.
        # For a whole-MURB, h2k above-grade and below-grade heated floor areas already include
        # common spaces and non-residential units, so they are not added again here.
        ag_heated_floor_area = model_data.get_building_detail("ag_heated_floor_area")
        bg_heated_floor_area = model_data.get_building_detail("bg_heated_floor_area")
        conditioned_floor_area = ag_heated_floor_area + bg_heated_floor_area

        # OpenStudio-HPXML requires ConditionedFloorArea >= the sum of conditioned slab and floor areas
        # (EPvalidator.sch). H2K's heated areas are separate inputs from the component areas, so raise it to that
        # sum only when it would otherwise fail validation.
        surfaces_area = conditioned_floor_surfaces_area(slabs, floors)
        if surfaces_area > conditioned_floor_area:
            conditioned_floor_area = surfaces_area

        # Update the building construction dict with the final floor area
        building_const_dict = hpxml_dict["HPXML"]["Building"]["BuildingDetails"]["BuildingSummary"][
            "BuildingConstruction"
        ]
        building_const_dict["ConditionedFloorArea"] = conditioned_floor_area

        logger.info(f"Heated Floor Area (ft2): {building_const_dict['ConditionedFloorArea']}")
        logger.debug("Building enclosure components processed successfully")

    except Exception as e:
        raise HPXMLGenerationError(
            f"Failed to process enclosure components: {e}", component="enclosure"
        )
