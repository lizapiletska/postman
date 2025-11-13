import re
import logging
from typing import List, Tuple, Optional, Dict, Any
from mini.apis.api_action import MoveRobotDirection

logger = logging.getLogger(__name__)

RoutePlan = List[Tuple[MoveRobotDirection, int]]

ANGLE_PER_TURN_STEP_DEG = 360.0 / 12.0  # 30.0 degrees per step


class Planner:
    """
    Translates an AI-generated JSON route plan into an
    executable RoutePlan for the RobotController.
    """

    def __init__(self):
        """
        Initializes the planner with a mapping from AI string commands
        to the robot's SDK Enum values.
        """
        logger.info("Planner initialized. Will parse AI route_plan JSON.")
        self.direction_map = {
            "FORWARD": MoveRobotDirection.FORWARD,
            "BACKWARD": MoveRobotDirection.BACKWARD,
            "LEFTWARD": MoveRobotDirection.LEFTWARD,
            "RIGHTWARD": MoveRobotDirection.RIGHTWARD,
        }

    def _convert_degrees_to_steps(self, degrees: int) -> int:
        """
        Converts a degree value from the AI into the
        robot's hardware steps.
        """
        if degrees <= 0:
            return 1

        steps = int(round(degrees / ANGLE_PER_TURN_STEP_DEG))
        return max(1, steps)

    def parse_plan_to_route(self, ai_plan: List[Dict[str, Any]]) -> Optional[RoutePlan]:
        """
        Parses the AI-generated route_plan JSON array into an
        executable RoutePlan.
        
        Input: [
            {"direction": "FORWARD", "value": 5},
            {"direction": "LEFTWARD", "value": None}  <-- This is the bug
        ]
        Output: [
            (MoveRobotDirection.FORWARD, 5),
            (MoveRobotDirection.LEFTWARD, 3)  <-- This is the fix
        ]
        """
        if not ai_plan:
            logger.error("AI route_plan is empty or None.")
            return None
        
        route_plan: RoutePlan = []
        
        for i, step in enumerate(ai_plan):
            try:
                direction_str = step.get("direction").upper()
                sdk_direction = self.direction_map[direction_str]
                value = step.get("value")

                if sdk_direction in (MoveRobotDirection.LEFTWARD, MoveRobotDirection.RIGHTWARD):
                    if value is None:
                        logger.warning(f"Step {i}: AI gave no value for {direction_str}. Defaulting to 90 degrees.")
                        value = 90
                    
                    turn_steps = self._convert_degrees_to_steps(int(value))
                    route_plan.append((sdk_direction, turn_steps))

                elif sdk_direction in (MoveRobotDirection.FORWARD, MoveRobotDirection.BACKWARD):
                    if value is None:
                        logger.error(f"Step {i}: AI gave no value for {direction_str}. Skipping step.")
                        continue
                    
                    route_plan.append((sdk_direction, int(value)))

            except Exception as e:
                logger.error(f"Error parsing step {i}: {step}. Error: {e}", exc_info=True)
                continue
                
        if not route_plan:
            logger.error(f"Failed to create any valid route from AI plan: {ai_plan}")
            return None
            
        logger.info(f"Successfully parsed AI plan into route: {route_plan}")
        return route_plan