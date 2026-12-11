# AUTO-GENERATED — DO NOT EDIT.
# Written from platform/helium/common/enums.py and limits.py by:
#   platform/bin/sync-shared-constants.py

from typing import Final, Literal

RESOURCE_STATUSES: Final[dict[int, str]] = {
    0: "Owned",
    1: "Rented",
    2: "Ordered",
    4: "Needed",
    6: "To Sell",
    7: "Digital",
}
RESOURCE_CONDITIONS: Final[dict[int, str]] = {
    0: "Brand New",
    1: "Refurbished",
    2: "Used - Like New",
    3: "Used - Very Good",
    4: "Used - Good",
    5: "Used - Acceptable",
    6: "Used - Poor",
    7: "Broken",
    8: "Digital",
}
ResourceStatus = Literal[
    "Owned",
    "Rented",
    "Ordered",
    "Needed",
    "To Sell",
    "Digital",
]
UNGRADED: Final = "-1/100"
NO_GRADE: Final = -1
RECURRENCE_HORIZON_YEARS: Final = 5
MIN_CYCLE_LENGTH: Final = 2
MAX_CYCLE_LENGTH: Final = 20
MIN_GRADE_SCALE_BANDS: Final = 2
MAX_GRADE_SCALE_BANDS: Final = 20
GradeScalePreset = Literal[
    "4.0",
    "4.0 with +/-",
    "4.33 with +/-",
    "7.0",
    "9.0",
    "10.0",
    "1.0-5.0 (pass at 50%)",
    "1.0-5.0 (pass at 75%)",
]
GRADE_SCALE_PRESETS: Final[dict[GradeScalePreset, int]] = {
    "4.0": 1,
    "4.0 with +/-": 2,
    "4.33 with +/-": 3,
    "7.0": 5,
    "9.0": 6,
    "10.0": 7,
    "1.0-5.0 (pass at 50%)": 8,
    "1.0-5.0 (pass at 75%)": 9,
}
OAUTH_SCOPES: Final = (
    "planner:read",
    "planner:notes:read",
    "planner:import",
)
