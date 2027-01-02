# The operating mode, on /system/mode: at each change and at a fixed rate, so a silent mode node is noticed.
# No time stamp: the age counts from the arrival, as the Jetson's clock can be set back.

string IDLE = "IDLE"
string MAPPING_WAITING = "MAPPING_WAITING"
string MAPPING = "MAPPING"
string MAPPING_AUTO = "MAPPING_AUTO"
string MAPPING_SAVING = "MAPPING_SAVING"
string DRIVE = "DRIVE"
string LAPS_WAITING = "LAPS_WAITING"
string LAPS = "LAPS"

string name      # one of the modes above
uint32 number    # goes up at each change: a State says which one it answers to
bool new_map     # the operator asked for a new, empty map
