from enum import Enum

class AppMode(str, Enum):
    """
    Defines the distinct operational modes of the robot.
    Using an Enum makes state transitions safer and more readable.
    """
    OFF = "off"
    BOOTING = "booting"
    WORKING = "working"
    COMPOSING = "composing"
    SENDING = "sending"
    RECEIVING = "receiving"
    RETURNING = "returning"
