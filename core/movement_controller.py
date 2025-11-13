import logging
from typing import TYPE_CHECKING
from mini.apis.api_action import MoveRobotDirection

if TYPE_CHECKING:
    from robot.controller import RobotController
    from core.robot_state import RobotState
    from vision.visual_mapper import VisualMapper

logger = logging.getLogger(__name__)

class MovementController:
    def __init__(self,
                 controller: 'RobotController',
                 robot_state: 'RobotState',
                 visual_mapper: 'VisualMapper'):
        self.controller = controller
        self.robot_state = robot_state
        self.visual_mapper = visual_mapper

    async def move(self, direction: MoveRobotDirection, steps: int):
        """
        Executes a move and updates all state-tracking modules.
        """
        try:
            success = await self.controller.move(direction, steps)

            if success:
                self.robot_state.move(direction, steps)

                x, y, heading = self.robot_state.get_state()
                self.visual_mapper.update_robot_state(x, y, heading)
            else:
                logger.warning(f"Physical move {direction.name} failed. State not updated.")
                
        except Exception as e:
            logger.error(f"Error during guarded move: {e}", exc_info=True)