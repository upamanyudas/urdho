"""Constants for Urdho."""

DOMAIN = "urdho"
NAME_PREFIXES = ("SAJ", "JZN")  # what the I.E. Control app scans for

# Where Sitting and Standing go: "preset_1".."preset_3", or "height" (cm in <posture>_height)
SIT, STAND = "sit", "stand"
DEFAULT_TARGET = {SIT: "preset_1", STAND: "preset_2"}
DEFAULT_HEIGHT_CM = {SIT: 75.0, STAND: 110.0}
