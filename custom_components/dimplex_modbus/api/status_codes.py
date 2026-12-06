"""Dimplex WPM L/M status codes, initially for WPM_L23.2.

Source: MODBUS_L23.2_Register.xlsx, Sheet1, L/M-Software column.
Only explicitly documented code descriptions are included, except for
zero in LOCK_CODES and SENSOR_FAULT_CODES (local interpretation).
"""


# Sheet1, rows 23–53
STATUS_CODES = {
    0: 'Aus',
    1: 'Aus',
    2: 'Heizen',
    3: 'Schwimmbad',
    4: 'Warmwasser',
    5: 'Kühlen',
    10: 'Abtauen',
    11: 'Durchflussüberwachung',
    24: 'Verzögerung Betriebsmodusumschaltung',
    30: 'Sperre (siehe Wert für Sperren L-Software)',
}


# Sheet1, rows 58–95
LOCK_CODES = {
    0: 'Keine Sperre',
    2: 'Volumenstrom',
    5: 'Funktionskontrolle',
    6: 'Einsatzgrenze HT',
    7: 'Systemkontrolle',
    8: 'Verzögerung Umschaltung Kühlen',
    9: 'Pumpenvorlauf',
    10: 'Mindeststandzeit',
    11: 'Netzbelastung',
    12: 'Schaltspielsperre',
    13: 'Warmwasser Nacherwärmung',
    14: 'Regenerativ',
    15: 'EVU-Sperre',
    16: 'Sanftanlasser',
    17: 'Durchfluss',
    18: 'Einsatzgrenze Wärmepumpe',
    19: 'Hochdruck',
    20: 'Niederdruck',
    21: 'Einsatzgrenze Wärmequelle',
    23: 'System Grenze',
    24: 'Last Primärkreis',
    25: 'Sperre Extern',
    29: 'Inverter',
    31: 'Aufwärmen',
    33: 'EvD Initialisierung',
    34: '2.Wärmeerzeuger freigegeben',
    35: 'Störung (siehe Wert für Störmeldungen)',
}


# Sheet1, rows 100–130
FAULT_CODES = {
    0: 'kein Fehler',
    1: 'Fehler N17.1',
    2: 'Fehler N17.2',
    3: 'Fehler N17.3',
    4: 'Fehler N17.4',
    6: 'Elektronisches Ex.Ventil',
    10: 'WPIO',
    12: 'Inverter',
    13: 'WQIF',
    15: 'Sensorfehler',
    16: 'Niederdruck Sole',
    19: '!Primärkreis',
    20: '!Abtauen',
    21: '!Niederdruck Sole',
    22: '!Warmwasser',
    23: '!Last Verdichter',
    24: '!Codierung',
    25: '!Niederdruck',
    26: '!Frostschutz',
    28: '!Hochdruck',
    29: '!Temperatur Differenz',
    30: '!Heisgasthermostat',
    31: '!Durchfluss',
    32: '!Aufwärmen',
}


# Sheet1, rows 137–163
SENSOR_FAULT_CODES = {
    0: 'Kein Sensorfehler',
    1: 'Außenfühler (R1)',
    2: 'Rücklauffühler (R2)',
    3: 'Warmwasserfühler (R3)',
    4: 'Codierung (R7)',
    5: 'Vorlauffühler (R9)',
    6: '2.Heizkreisfühler (R5)',
    7: '3.Heizkreisfühler (R13)',
    8: 'Regenerativfühler (R13)',
    9: 'Raumfühler 1',
    10: 'Raumfühler 2',
    11: 'Fühler Wärmequellenaustritt (R6)',
    12: 'Fühler Wärmequelleneintritt (R24)*',
    14: 'Kollektorfühler (R23)',
    15: 'Niederdrucksensor (R25)',
    16: 'Hochdrucksensor (R26)',
    17: 'Raumfeuchte 1',
    18: 'Raumfeuchte 2',
    19: 'Fühler Frostschutz-Kälte',
    20: 'Heißgas',
    21: 'Rücklauffühler (R2.1)',
    22: 'Schwimmbadfühler (R20)',
    23: 'Vorlauffühler Kühlen Passiv (R11)',
    24: 'Rücklauffühler Kühlen Passiv (R4)',
    26: 'Fühler Solarspeicher (R22)',
    28: 'Anforderungsfühler Heizen (R2.2)',
    29: 'RTM Econ',
    30: 'Anforderungsfühler Kühlen (R39)',
}


# Sheet1, rows 169–175
OPERATING_MODES = {
    0: "Sommer",
    1: "Winter",
    2: "Urlaub",
    3: "Party",
    4: "2.Wärmeerzeuger",
    5: "Kühlen",
}


def decode_code(codes: dict[int, str], value: int | None) -> str:
    """Return a description without hiding unknown or unavailable values."""
    if value is None:
        return "Nicht verfügbar"

    return codes.get(value, f"Unbekannter Code ({value})")
