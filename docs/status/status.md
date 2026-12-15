| HPXML Section           | Status     |
| ----------------------- | ---------- |
| Software Info           | complete   |
| Building                | (complete) |
| Building Site           | (complete) |
| Building Summary        | (complete) |
| Climate Zones           | (complete) |
| Enclosure               | (complete) |
| Systems                 | (complete) |
| Appliances              | (complete) |
| Lighting & Ceiling Fans | (complete) |
| Pools & Permanent Spas  | (complete) |
| Misc Loads              | (complete) |

| H2k MURB Section                       | Status                             |
| -------------------------------------- | ---------------------------------- |
| Specifications, Number Of              | (complete)                         |
| Specifications, Floor Areas            | (complete)                         |
| Natural Air Infiltration, Common Areas | (complete)                         |
| Additional Openings, Opening Counts    | (complete)                         |
| Hot Water, Connected Units             | (complete)                         |
| Multiple Systems                       | (not supported by h2k simulations) |
| ERS Atypical Loads - MURB-only         | (complete/not supported)           |
| Occupants & Baseload multipliers       | (not started)                      |

| HOT2000 input not translated                                                                                                 | Why                                                                                                                                                                                            |
| ---------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Bi-energy boiler (`isBiEnergy`, `switchoverTemperature`): an electric element that takes over above a switchover temperature | OpenStudio-HPXML has no switchover input for boilers. The boiler is modelled on its own fuel for the whole year. Dual-fuel w/ switchover should be handled via heat pump + cutoff temperature. |
| HRV preheater capacity (`preheaterCapacity`)                                                                                 | OpenStudio-HPXML only takes preheating on shared (multifamily) ventilation systems, not on an in-unit HRV.                                                                                     |
| HRV low-temperature ventilation reduction (`lowTempVentReduction`)                                                           | No OpenStudio-HPXML input: the HRV runs its scheduled hours at all outdoor temperatures.                                                                                                       |
| HRV cold-air ducts (supply and exhaust duct lengths and insulation)                                                          | No OpenStudio-HPXML input for ventilation duct losses.                                                                                                                                         |
| Skylight overhangs (header height and overhang width on a skylight)                                                          | OpenStudio-HPXML's skylights have no overhang inputs (v1.12 ignores the element), so none are written.                                                                                         |
