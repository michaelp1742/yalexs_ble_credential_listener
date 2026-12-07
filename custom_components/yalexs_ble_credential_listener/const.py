"""Constants for the Yale Access Bluetooth Credential Listener integration."""

DOMAIN = "yalexs_ble_credential_listener"
OWNER_DOMAIN = "yalexs_ble"
CONF_ATTRIBUTION = "attribution"
CONF_LOCK_MODEL = "lock_model"
EVENT_LOCK_ACTIVITY = "yalexs_ble_credential_listener_lock_activity"

# A record read later than this after a change, such as a relock read in the drain after
# a reconnect, is not matched to the change.
ACTIVITY_WINDOW_SECONDS = 10.0
# How long no further record must come before the candidate's cause is set.
ACTIVITY_DEBOUNCE_SECONDS = 0.75

ATTR_MASTER_CODE = "master_code"
ATTR_SLOT = "slot"
ATTR_SOURCE = "source"

SOURCE_AUTO_LOCK = "auto_lock"
SOURCE_MANUAL = "manual"
SOURCE_PIN = "pin"
SOURCE_REMOTE = "remote"
SOURCE_RF = "rf"
