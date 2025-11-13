import logging
from typing import Optional

from config import settings
from robot.navigation.planner import RoutePlan
from mini.apis.api_action import MoveRobotDirection

logger = logging.getLogger(__name__)

OPPOSITE_TURNS = {
    MoveRobotDirection.LEFTWARD: MoveRobotDirection.RIGHTWARD,
    MoveRobotDirection.RIGHTWARD: MoveRobotDirection.LEFTWARD,
}

STEPS_FOR_180_TURN = 6


class RouteRecorder:
    """
    Records a completed route and calculates the inverse route
    for the robot to return to its starting point.
    """

    def __init__(self):
        self.last_route: Optional[RoutePlan] = None
        logger.info("RouteRecorder initialized.")

    def save_route_for_return(self, route: RoutePlan):
        """
        Call this *before* the robot starts moving to save the plan.
        """
        logger.info(f"Saving route for return trip: {route}")
        self.last_route = route

    def get_return_route(self) -> Optional[RoutePlan]:
        """
        Calculates the reverse of the last saved route.
        
        - Turns (Left/Right) are inverted.
        - Moves (Forward/Backward) are reversed by turning 180,
          repeating the move, and turning 180 again.
        """
        if not self.last_route:
            logger.warning("Cannot get return route: No route was saved.")
            return None

        return_route: RoutePlan = []
        
        for (direction, steps) in reversed(self.last_route):
            
            opposite_turn = OPPOSITE_TURNS.get(direction)
            
            if opposite_turn:
                return_route.append((opposite_turn, steps))
                
            elif direction == MoveRobotDirection.FORWARD or direction == MoveRobotDirection.BACKWARD:
                return_route.append((MoveRobotDirection.LEFTWARD, STEPS_FOR_180_TURN))
                
                return_route.append((direction, steps))
                
                return_route.append((MoveRobotDirection.LEFTWARD, STEPS_FOR_180_TURN))
                
            else:
                logger.warning(f"Unknown direction '{direction}' in route, skipping.")
            
        logger.info(f"Generated smart return route: {return_route}")
        self.last_route = None
        
        return return_route