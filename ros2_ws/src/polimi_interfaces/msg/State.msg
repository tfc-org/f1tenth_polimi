# What a controller is doing about the mode, on its own topic: at each change and at a fixed rate, so a silent one is noticed.

# /map/state, the mapping controller
string NO_MAP = "no map"
string STARTING = "starting"
string MAPPING = "mapping"
string SAVING = "saving"
string SAVED = "saved"
# /localization/state, the localization controller
string LOCALIZED = "localized"
string UNCERTAIN = "uncertain"
string NOT_LOCALIZED = "not localized"
# /auto/state, the driving controller
string READY = "ready"
string PLANNING = "planning"
string DRIVING = "driving"
string FINISHED = "finished"
# /map/state and /auto/state
string FAILED = "failed"

string name           # one of its topic's states above
uint32 mode_number    # Mode.number it answers to: the "failed" of the last run cannot end the new one
string reason         # for the operator: why, when it failed or is not ready
