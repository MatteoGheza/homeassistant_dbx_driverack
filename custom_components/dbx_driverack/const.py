"""Constants for the dbx DriveRack PA2 integration."""

from datetime import timedelta
from typing import Final

DOMAIN: Final = "dbx_driverack"

# Factory default of every PA2, printed in the manual. Not a secret.
DEFAULT_PASSWORD: Final = "administrator"  # noqa: S105

BANDS: Final = ("High", "Mid", "Low")
CHANNELS: Final = ("Left", "Right")

# Meters are the only values that have to be polled; everything else is pushed.
ONLINE_UPDATE_INTERVAL: Final = timedelta(seconds=1)

# The PA2 is often switched off for days. While it is unreachable the
# coordinator retries with a growing interval: 15 s, 30 s, 60 s, then every
# 2 minutes. One TCP connection attempt per retry, nothing else on the network.
OFFLINE_RETRY_MIN: Final = timedelta(seconds=15)
OFFLINE_RETRY_MAX: Final = timedelta(minutes=2)

AFS_MODES: Final = ("live", "fixed")

EVENT_FEEDBACK_DETECTED: Final = "larsen_detected"
EVENT_FEEDBACK_CLEARED: Final = "larsen_cleared"
