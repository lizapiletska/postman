import asyncio
import logging
from typing import Dict, Any, Optional, TYPE_CHECKING

from ai.memory import MemoryManager
from ai.security import SecurityManager
from config import prompts
from core.app_modes import AppMode
from core.context import set_state
from core.state_manager import StateManager
from robot.movement.route_recorder import RouteRecorder
from robot.navigation.planner import Planner, RoutePlan
from robot.navigation.obstacle_detector import ObstacleDetector
from mini.apis.api_action import MoveRobotDirection

if TYPE_CHECKING:
    from core.movement_controller import MovementController
    from vision.visual_mapper import VisualMapper
    from core.robot_state import RobotState
    from robot.vision.face_manager import FaceManager

logger = logging.getLogger(__name__)

class DeliveryFlow:
    def __init__(self,
                 state_manager: StateManager,
                 memory: MemoryManager,
                 planner: Planner,
                 security: SecurityManager,
                 recorder: RouteRecorder,
                 detector: ObstacleDetector,
                 movement_controller: 'MovementController',
                 robot_state: 'RobotState',
                 visual_mapper: 'VisualMapper',
                 face_manager: 'FaceManager'):

        self.state_manager = state_manager
        self.memory = memory
        self.planner = planner
        self.security = security
        self.recorder = recorder
        self.detector = detector
        self.movement_controller = movement_controller
        self.robot_state = robot_state
        self.visual_mapper = visual_mapper
        self.face_manager = face_manager

    async def get_route_for_job(self, job: Dict[str, Any]) -> Optional[RoutePlan]:
        recipient_name = job['recipient_name']
        known_route = self.memory.get_known_route_for_recipient(recipient_name)

        if known_route:
            await self.state_manager.safe_say(prompts.RETURN_TO_SENDER_CONFIRM_ADDRESS.format(recipient_name))
            text = await self.state_manager.safe_listen()
            self.memory.log_exchange("user", text) 

            if text:
                ai_data = await self.state_manager.safe_analyze_ai(text)
                if ai_data and ai_data.get('intent') == "CONFIRM_YES":
                    logger.info("User confirmed using saved route.")
                    return known_route

        logger.info("Parsing new address from AI-generated route_plan.")

        route_plan_json = job.get('route_plan')

        if not route_plan_json:
            logger.error(f"Job {job['id']} has no route_plan JSON. Cannot create route.")
            return None

        return self.planner.parse_plan_to_route(route_plan_json)

    async def execute_delivery_flow(self, job: Dict[str, Any], route_plan: RoutePlan) -> bool:
        """
        Handles the full SENDING -> RECEIVING -> Security check logic.
        
        *** MODIFIED ***
        Implements the new "Face ID first, then password fallback" logic.
        """
        self.recorder.save_route_for_return(route_plan)

        move_success = await self._safe_execute_route(route_plan)
        if not move_success:
            await self.state_manager.safe_say(prompts.ERROR_OBSTACLE_BLOCKING)
            return False

        set_state(mode=AppMode.RECEIVING)
        self.memory.load_conversation_log(job['id'])

        await self.state_manager.safe_say(
            f"{prompts.RECEIVER_KNOCK} {prompts.RECEIVER_CONFIRM_IDENTITY.format(job['recipient_name'])}"
        )

        text = await self.state_manager.safe_listen()
        self.memory.log_exchange("user", text)

        if not text:
            await self.state_manager.safe_say(prompts.ERROR_NO_ANSWER)
            self.memory.finalize_conversation_log(job['id'])
            return False

        ai_data = await self.state_manager.safe_analyze_ai(text)
        if not ai_data or ai_data.get('intent') != 'CONFIRM_YES':
            await self.state_manager.safe_say("My mistake. I will return this message.")
            self.memory.finalize_conversation_log(job['id'])
            return False

        await self.state_manager.safe_say(prompts.RECEIVER_MESSAGE_ANNOUNCE.format(job['sender_name']))

        if job['password']:
            recipient_name = job['recipient_name']
            logger.info(f"Message for {recipient_name} is password protected.")

            is_verified = False

            # Try Face ID first
            # will check enrollment AND say "please look at me"
            try:
                if await self.face_manager.verify_face_by_name(recipient_name):
                    is_verified = True
                    logger.info(f"Face ID verification successful for {recipient_name}.")
                    await self.state_manager.safe_say(f"Thank you, {recipient_name}. Identity confirmed.")
                else:
                    logger.info(f"Face ID failed for {recipient_name}. Falling back to password.")
                    await self.state_manager.safe_say("I could not verify your face. Let's try the password instead.")
            
            except Exception as e:
                logger.error(f"Error during face verification: {e}. Falling back to password.")
                await self.state_manager.safe_say("I had an error with my camera. Let's use the password.")
            
            # If Face ID failed, fall back to password
            if not is_verified:
                await self.state_manager.safe_say(prompts.RECEIVER_ASK_FOR_PASSWORD)
                text = await self.state_manager.safe_listen()
                self.memory.log_exchange("user", text)
                
                if not text: 
                    await self.state_manager.safe_say(prompts.ERROR_LISTEN_TIMEOUT)
                    self.memory.finalize_conversation_log(job['id'])
                    return False
                    
                ai_data = await self.state_manager.safe_analyze_ai(text)
                spoken_pass = ai_data.get('password')

                if not self.security.verify_password(spoken_pass, job['password']):

                    await self.state_manager.safe_say(prompts.ERROR_PASSWORD_FAIL)
                    await self.state_manager.safe_say(prompts.ERROR_IDENTITY_FAIL)
                    self.memory.finalize_conversation_log(job['id'])
                    return False

                is_verified = True
                logger.info("Password verification successful.")

        await self.state_manager.safe_say(f"The message is: {job['message_body']}")

        x, y, heading = self.robot_state.get_state()

        self.memory.save_route_for_recipient(
            job['recipient_name'], route_plan, x, y, heading
        )

        self.visual_mapper.add_permanent_location(x, y, job['recipient_name'])

        await self.state_manager.safe_say(prompts.SAVING_NEW_ADDRESS.format(job['recipient_name']))

        self.memory.finalize_conversation_log(job['id'])
        return True

    async def _safe_execute_route(self, route_plan: RoutePlan) -> bool:
        set_state(isWalking=True)
        try:
            for (direction, steps) in route_plan:
                if direction == MoveRobotDirection.FORWARD:
                    if await self.detector.is_path_blocked():
                        logger.warning("Obstacle detected! Aborting route.")
                        return False

                await self.movement_controller.move(direction, steps)
                await asyncio.sleep(0.5)

            return True 
        except Exception as e:
            logger.error(f"Error during route execution: {e}")
            return False
        finally:
            set_state(isWalking=False)

    async def go_home(self):
        return_route = self.recorder.get_return_route()
        if return_route:
            await self.state_manager.safe_say(prompts.HEADING_BACK_TO_START)
            set_state(isWalking=True)
            try:
                for (direction, steps) in return_route:
                    await self.movement_controller.move(direction, steps)
                    await asyncio.sleep(0.5)
            finally:
                set_state(isWalking=False)
        else:
            logger.warning("Could not get a return route. Staying in place.")
