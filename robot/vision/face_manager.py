import asyncio
import logging
from typing import TYPE_CHECKING, Optional, List
from mini.pb2.codemao_facerecognisetask_pb2 import FaceRecogniseTaskResponse
from mini.pb2.codemao_faceinfo_pb2 import FaceInfoResponse
if TYPE_CHECKING:
    from robot.controller import RobotController
    from core.state_manager import StateManager

logger = logging.getLogger(__name__)

class FaceManager:
    """
    Handles verifying a person's identity against the
    robot's pre-existing (enrolled) face database.
    
    This class does NOT enroll or modify faces.
    """

    def __init__(self, 
                 controller: 'RobotController', 
                 state_manager: 'StateManager'):
        self.controller = controller
        self.state_manager = state_manager
        self._known_face_list: Optional[List[FaceInfoResponse]] = None

    async def _fetch_known_faces(self):
        """
        Internal: Gets the list of all faces from the robot
        and caches it.
        """
        logger.info("Fetching known face list from robot...")
        self._known_face_list = await self.controller.get_all_faces()
        if self._known_face_list is None:
            logger.error("Could not fetch known face list from robot.")
            self._known_face_list = []
        else:
            names = [f.name for f in self._known_face_list]
            logger.info(f"Loaded {len(names)} known faces: {names}")

    async def is_person_enrolled(self, name: str) -> bool:
        """
        Checks if a person with this name is in the robot's
        "friends" (enrolled) list.
        """
        if self._known_face_list is None:
            await self._fetch_known_faces()
        for face in self._known_face_list:
            if face.name.lower() == name.lower():
                logger.info(f"Checked database: '{name}' is enrolled.")
                return True

        logger.info(f"Checked database: '{name}' is NOT enrolled.")
        return False

    async def verify_face_by_name(self, expected_name: str, timeout: int = 10) -> bool:
        """
        Performs a Face ID check to verify a specific person.
        
        Args:
            expected_name: The name of the person we are looking for.
            timeout: How long to wait for a face.
            
        Returns:
            True if the *expected* face was seen, False otherwise.
        """
        logger.info(f"Attempting face verification for: {expected_name}")

        if not await self.is_person_enrolled(expected_name):
            logger.warning(f"Face verify impossible: '{expected_name}' is not in the robot's face database.")
            return False

        await self.state_manager.safe_say(f"Please look at me to verify your identity, {expected_name}.")
        face_response: Optional[FaceRecogniseTaskResponse] = \
            await self.controller.wait_for_face_recognition(timeout=timeout)
        
        if face_response is None:
            logger.warning("Face verification FAILED: No face was recognized in time.")
            return False
        for face in face_response.faceInfos:
            if face.name.lower() == expected_name.lower():
                logger.info(f"Face verification SUCCESS: Matched {expected_name}.")
                return True

        seen_names = [f.name for f in face_response.faceInfos]
        logger.warning(
            f"Face verification FAILED: Saw {seen_names}, "
            f"but did not see expected user '{expected_name}'."
        )
        return False