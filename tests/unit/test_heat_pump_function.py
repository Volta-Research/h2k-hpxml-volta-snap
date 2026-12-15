"""HOT2000's Equipment Function ("Heating" or "Heating/Cooling") decides whether a heat
pump serves the cooling load, for every Type 2 heat pump type."""

import pytest

from h2k_hpxml.components.system_heat_pumps import get_heat_pump


class _ModelData:
    def __init__(self):
        self.details = {}

    def get_building_detail(self, key):
        return self.details.get(key)

    def set_building_details(self, values):
        self.details.update(values)

    def get_system_id(self, key):
        return f"{key}_id"

    def add_warning_message(self, message):
        pass

    def set_ac_hp_distribution_type(self, value):
        pass


def _h2k(system, function, equipment_type="Central split system"):
    data = {
        "Equipment": {"Type": {"English": equipment_type}, "Function": {"English": function}},
        "Specifications": {
            "OutputCapacity": {"@value": "7", "English": "Calculated"},
            "HeatingEfficiency": {"@value": "3.5", "@isCop": "true"},
            "CoolingEfficiency": {"@value": "4", "@isCop": "true"},
        },
        "Temperature": {"CutoffType": {"English": "Balance point"}},
        "CoolingParameters": {"@sensibleHeatRatio": "0.8"},
    }
    return {"HouseFile": {"House": {"HeatingCooling": {"Type2": {system: data}}}}}


CASES = [
    ("AirHeatPump", "Central split system", "air-to-air", "SEER", 10),
    ("AirHeatPump", "Mini-split ductless", "mini-split", "SEER", 10),
    ("GroundHeatPump", "Central split system", "ground-to-air", "EER", 16),
    ("WaterHeatPump", "Central split system", "ground-to-air", "EER", 16),
]


@pytest.mark.parametrize("system, equipment_type, hpxml_type, units, placeholder", CASES)
def test_heating_only_heat_pumps_serve_no_cooling(system, equipment_type, hpxml_type, units, placeholder):
    heat_pump = get_heat_pump(_h2k(system, "Heating", equipment_type), _ModelData())
    assert heat_pump["HeatPumpType"] == hpxml_type
    assert heat_pump["FractionCoolLoadServed"] == 0
    assert heat_pump["AnnualCoolingEfficiency"] == {"Units": units, "Value": placeholder}
    assert heat_pump["CoolingSensibleHeatFraction"] == 0.76


@pytest.mark.parametrize("system, equipment_type, hpxml_type, units, placeholder", CASES)
def test_heating_and_cooling_heat_pumps_serve_the_cooling_load(system, equipment_type, hpxml_type, units, placeholder):
    heat_pump = get_heat_pump(_h2k(system, "Heating/Cooling", equipment_type), _ModelData())
    assert heat_pump["HeatPumpType"] == hpxml_type
    assert heat_pump["FractionCoolLoadServed"] == 1
    assert heat_pump["AnnualCoolingEfficiency"]["Units"] == units
    assert heat_pump["AnnualCoolingEfficiency"]["Value"] != placeholder
    assert heat_pump["CoolingSensibleHeatFraction"] == 0.8
