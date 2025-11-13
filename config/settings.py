import logging
from mini.mini_sdk import RobotType

# Robot Connection Settings
ROBOT_IP: str = "192.168.137.143"
ROBOT_PORT: int = 8800
ROBOT_TYPE: RobotType = RobotType.EDU
LOG_LEVEL: int = logging.INFO

PROGRAM_MODE_WAIT_TIME_SEC: int = 3

# AI Model Configuration
# Assumes Ollama is running locally.
OLLAMA_HOST: str = "http://127.0.0.1:11434"
OLLAMA_MODEL: str = "mistral"

AI_CONFIDENCE_THRESHOLD: float = 0.75

# Application Logic Settings
LISTEN_TIMEOUT_SECONDS: int = 30
LISTEN_RETRY_ATTEMPTS: int = 5

# Sensor & Navigation Settings
# Max distance (in mm) before an obstacle is considered "blocking"
OBSTACLE_THRESHOLD_MM: int = 300  # 30 cm

# Data Storage Paths
MAP_FILE_PATH: str = "data/maps/main_room_map.json"
ROUTES_DIRECTORY: str = "data/routes/"
PROFILES_DIRECTORY: str = "data/profiles/"
MESSAGES_DIRECTORY: str = "data/messages/"
