import logging
from typing import Optional

logger = logging.getLogger(__name__)


class SecurityManager:
    """
    Handles message protection: password verification.
    Face and identity checks are now handled by the FaceManager.
    """

    def __init__(self):
        """
        Initializes the security manager.
        It is only responsible for passwords.
        """
        logger.info("SecurityManager initialized (password-only).")

    def verify_password(self, spoken_password: str, correct_password: str) -> bool:
        """
        Checks if the spoken password matches the one stored in the message job.
        
        This is a simple, case-insensitive string comparison.
        """
        if not correct_password or not spoken_password:
            return False
            
        is_correct = spoken_password.lower().strip() == correct_password.lower().strip()
        
        if is_correct:
            logger.info("Password verification successful.")
        else:
            logger.warning(
                f"Password verification FAILED. "
                f"Spoken: '{spoken_password}', Expected: '{correct_password}'"
            )
        return is_correct
