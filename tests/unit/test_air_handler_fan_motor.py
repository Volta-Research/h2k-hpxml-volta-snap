"""HOT2000's fan motor box (FansAndPump hasEnergyEfficientMotor) sets FanMotorType on the systems that
share an air handler: the Type 1 section when the air handler heats, otherwise the cooling section."""

from h2k_hpxml.components.system_hvac_distribution import (
    apply_air_handler_fan_motor_type,
    get_air_handler_fan_motor_type,
)


def _h2k(type1, type2=None):
    heating_cooling = {"Type1": type1}
    if type2 is not None:
        heating_cooling["Type2"] = type2
    return {"HouseFile": {"House": {"HeatingCooling": heating_cooling}}}


def _type2(key, efficient):
    return {key: {"CoolingParameters": {"FansAndPump": {"@hasEnergyEfficientMotor": efficient}}}}


def test_efficient_motor_is_bpm_and_standard_is_psc():
    assert get_air_handler_fan_motor_type(_h2k({"FansAndPump": {"@hasEnergyEfficientMotor": "true"}, "Furnace": {}})) == "BPM"
    assert get_air_handler_fan_motor_type(_h2k({"FansAndPump": {"@hasEnergyEfficientMotor": "false"}, "Furnace": {}})) == "PSC"


def test_no_ducted_system_or_no_flag_leaves_the_default():
    assert get_air_handler_fan_motor_type(_h2k({"FansAndPump": {"@hasEnergyEfficientMotor": "true"}, "Baseboards": {}})) is None
    assert get_air_handler_fan_motor_type(_h2k({"FansAndPump": {}, "Furnace": {}})) is None
    assert get_air_handler_fan_motor_type(_h2k({"Baseboards": {}}, {"@shadingInF280Cooling": "x"})) is None


def test_the_heating_section_governs_a_furnace_with_a_central_ac():
    h2k = _h2k({"FansAndPump": {"@hasEnergyEfficientMotor": "true"}, "Furnace": {}}, _type2("AirConditioning", "false"))
    assert get_air_handler_fan_motor_type(h2k) == "BPM"


def test_the_heating_section_governs_a_heat_pump_even_with_baseboards():
    h2k = _h2k({"FansAndPump": {"@hasEnergyEfficientMotor": "false"}, "Baseboards": {}}, _type2("AirHeatPump", "true"))
    assert get_air_handler_fan_motor_type(h2k) == "PSC"


def test_the_cooling_section_governs_a_central_ac_with_no_ducted_heating():
    h2k = _h2k({"FansAndPump": {"@hasEnergyEfficientMotor": "false"}, "Baseboards": {}}, _type2("AirConditioning", "true"))
    assert get_air_handler_fan_motor_type(h2k) == "BPM"


def test_only_systems_on_the_air_handler_get_the_motor_type():
    furnace = {"DistributionSystem": {"@idref": "d"}, "HeatingSystemType": {"Furnace": None}}
    stove = {"HeatingSystemType": {"Stove": None}}
    central_ac = {"DistributionSystem": {"@idref": "d"}, "CoolingSystemType": "central air conditioner"}
    ashp = {"DistributionSystem": {"@idref": "d"}, "HeatPumpType": "air-to-air", "extension": {"X": 1}}
    mini_split = {"HeatPumpType": "mini-split"}
    apply_air_handler_fan_motor_type([furnace, stove, central_ac, ashp, mini_split, {}], "BPM")
    assert furnace["extension"]["FanMotorType"] == "BPM"
    assert central_ac["extension"]["FanMotorType"] == "BPM"
    assert ashp["extension"] == {"X": 1, "FanMotorType": "BPM"}
    assert "extension" not in stove and "extension" not in mini_split


def test_none_changes_nothing():
    furnace = {"DistributionSystem": {"@idref": "d"}, "HeatingSystemType": {"Furnace": None}}
    apply_air_handler_fan_motor_type([furnace], None)
    assert "extension" not in furnace
