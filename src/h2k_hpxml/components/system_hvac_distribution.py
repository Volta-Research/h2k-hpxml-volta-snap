from collections import OrderedDict

from ..core import data_utils as obj


# HOT2000 has two fan sections: Type1/FansAndPump is the air handler fan in every
# heating hour (a furnace, or a ducted heat pump heating, even when Type 1 is
# baseboards), and Type2/<system>/CoolingParameters/FansAndPump is the fan in cooling
# hours only. OpenStudio-HPXML gives the systems on one air handler a single fan and
# rejects different motor types on one distribution system, so one section governs:
# Type 1 when the air handler heats (a furnace or a heat pump on Type 2), otherwise
# (a central AC with no ducted heating) the cooling section. hasEnergyEfficientMotor
# "true" is an ECM (OpenStudio-HPXML "BPM"), otherwise a standard PSC motor. Fan
# power stays at OpenStudio-HPXML's W/cfm default for the motor type: HOT2000's fan
# wattage is a value at an airflow OpenStudio-HPXML only sizes during the run.
TYPE2_HEAT_PUMPS = ("AirHeatPump", "GroundHeatPump", "WaterHeatPump")
TYPE2_SYSTEMS = ("AirConditioning",) + TYPE2_HEAT_PUMPS


def _type2_system(heating_cooling):
    type2 = heating_cooling.get("Type2") if isinstance(heating_cooling, dict) else None
    if not isinstance(type2, dict):
        return None, {}
    for key in TYPE2_SYSTEMS:
        if isinstance(type2.get(key), dict):
            return key, type2[key]
    return None, {}


def _motor_type(fans):
    flag = fans.get("@hasEnergyEfficientMotor") if isinstance(fans, dict) else None
    if flag is None:
        return None
    return "BPM" if str(flag).strip().lower() == "true" else "PSC"


def get_air_handler_fan_motor_type(h2k_dict):
    heating_cooling = obj.get_val(h2k_dict, "HouseFile,House,HeatingCooling") or {}
    type1 = heating_cooling.get("Type1") if isinstance(heating_cooling, dict) else None
    type1 = type1 if isinstance(type1, dict) else {}
    type2_key, type2_system = _type2_system(heating_cooling)
    if "Furnace" in type1 or type2_key in TYPE2_HEAT_PUMPS:
        return _motor_type(type1.get("FansAndPump"))
    if type2_key == "AirConditioning":
        cooling_parameters = type2_system.get("CoolingParameters")
        fans = cooling_parameters.get("FansAndPump") if isinstance(cooling_parameters, dict) else None
        return _motor_type(fans)
    return None


def _uses_air_handler(system_dict):
    if not system_dict or not system_dict.get("DistributionSystem"):
        return False
    if isinstance(system_dict.get("HeatingSystemType"), dict):
        return "Furnace" in system_dict["HeatingSystemType"]
    if "CoolingSystemType" in system_dict:
        return system_dict["CoolingSystemType"] == "central air conditioner"
    if "HeatPumpType" in system_dict:
        return system_dict["HeatPumpType"] in ("air-to-air", "ground-to-air")
    return False


def apply_air_handler_fan_motor_type(system_dicts, motor_type):
    if motor_type is None:
        return
    for system_dict in system_dicts:
        if _uses_air_handler(system_dict):
            system_dict.setdefault("extension", {})["FanMotorType"] = motor_type


# Returns the HVAC distribution system based on the specified type
# "air"
# "hydronic"
# Distribution System Efficiency (DSE) is NOT SUPPORTED (no h2k representation)
# This function must run after heating/cooling/heat pump systems are built
def get_hvac_distribution(h2k_dict, model_data):
    heating_dist_type = model_data.get_heating_distribution_type()
    ac_hp_dist_type = model_data.get_ac_hp_distribution_type()
    supplemental_heating_dist_types = model_data.get_suppl_heating_distribution_types()  # A list
    model_data.get_system_id("primary_heating")
    model_data.get_system_id("air_conditioning")
    model_data.get_system_id("air_heat_pump")
    model_data.get_system_id("ground_heat_pump")
    model_data.get_system_id("water_heat_pump")

    # TODO: Better handle determination of which floor areas to include here (total area assumed)
    ag_heated_floor_area = model_data.get_building_detail("ag_heated_floor_area")
    bg_heated_floor_area = model_data.get_building_detail("bg_heated_floor_area")

    hvac_dist_systems = []

    # We have already "activated" distribution system types with the model_data.set_xx_distribution_type() method
    # We combine them here and loop through them, removing duplicates such that if two systems call for the same
    # type of distribution they will use the same one.
    # This behaviour is supported by the pre-defined distribution system ids set up at the beginning of the get_systems() function
    for hvac_dist_type in list(
        OrderedDict.fromkeys([heating_dist_type, ac_hp_dist_type, *supplemental_heating_dist_types])
    ):
        if "air_" in str(hvac_dist_type):
            # “regular velocity”, “gravity”, or “fan coil” are the supported types
            # Not all of these are defined in h2k
            [base_type, sub_type] = hvac_dist_type.split("_")
            # Currently only handling regular velocity with default duct inputs
            hvac_dist_dict = {
                "SystemIdentifier": {"@id": model_data.get_system_id("hvac_air_distribution")},
                "DistributionSystemType": {
                    "AirDistribution": {
                        "AirDistributionType": sub_type,
                        "DuctLeakageMeasurement": [
                            {
                                "DuctType": "supply",
                                "DuctLeakage": {
                                    "Units": "CFM25",
                                    "Value": 0,
                                    "TotalOrToOutside": "to outside",
                                },
                            },
                            {
                                "DuctType": "return",
                                "DuctLeakage": {
                                    "Units": "CFM25",
                                    "Value": 0,
                                    "TotalOrToOutside": "to outside",
                                },
                            },
                        ],
                        "Ducts": [
                            {
                                "SystemIdentifier": {"@id": "Ducts1"},
                                "DuctType": "supply",
                                "DuctInsulationRValue": 0.0,
                            },
                            {
                                "SystemIdentifier": {"@id": "Ducts2"},
                                "DuctType": "return",
                                "DuctInsulationRValue": 0.0,
                            },
                        ],
                    }
                },
                "ConditionedFloorAreaServed": ag_heated_floor_area + bg_heated_floor_area,
            }

            hvac_dist_systems = [*hvac_dist_systems, hvac_dist_dict]

        elif "hydronic_" in str(hvac_dist_type):
            # HydronicDistributionType choices are “radiator”, “baseboard”, “radiant floor”, “radiant ceiling”, or “water loop”.
            # However, h2k does not include sufficient information to determine which is used, so we default to "radiator" (without radiant floor explicitly defined)

            [base_type, sub_type] = hvac_dist_type.split("_")

            # If the file has radiant heating specified then use that instead of the default sub_type ("radiator")
            radiant_type = get_radiant_heating_type(h2k_dict, model_data)

            hvac_dist_dict = {
                "SystemIdentifier": {"@id": model_data.get_system_id("hvac_hydronic_distribution")},
                "DistributionSystemType": {
                    "HydronicDistribution": {
                        "HydronicDistributionType": (
                            radiant_type if radiant_type is not None else sub_type
                        ),
                    }
                },
                "ConditionedFloorAreaServed": ag_heated_floor_area + bg_heated_floor_area,
            }

            hvac_dist_systems = [*hvac_dist_systems, hvac_dist_dict]

    return hvac_dist_systems


radiant_map = [
    {"AtticCeiling": "radiant ceiling"},
    {"FlatRoof": "radiant ceiling"},
    {"AboveCrawlspace": "radiant floor"},
    {"SlabOnGrade": "radiant floor"},
    {"AboveBasement": "radiant floor"},
    {"Basement": "radiant floor"},
]


def get_radiant_heating_type(h2k_dict, model_data):
    if "RadiantHeating" not in obj.get_val(h2k_dict, "HouseFile,House,HeatingCooling").keys():
        return None

    radiant_heating = obj.get_val(h2k_dict, "HouseFile,House,HeatingCooling,RadiantHeating")

    fraction_area_list = []
    for location in radiant_map:
        fraction_area_list = [
            *fraction_area_list,
            float(radiant_heating[list(location.keys())[0]]["@fractionOfArea"]),
        ]

    largest_type_index = fraction_area_list.index(max(fraction_area_list))

    radiant_type = list(radiant_map[largest_type_index].values())[0]

    return radiant_type
