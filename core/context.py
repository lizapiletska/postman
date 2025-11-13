import contextvars
from typing import Any, Dict
from core.app_modes import AppMode

_mode = contextvars.ContextVar("mode", default=AppMode.OFF)
_isSpeaking = contextvars.ContextVar("isSpeaking", default=False)
_isListening = contextvars.ContextVar("isListening", default=False)
_isAiAnalyzing = contextvars.ContextVar("isAiAnalyzing", default=False)
_isWalking = contextvars.ContextVar("isWalking", default=False)

STATE_VARS = {
    "mode": _mode,
    "isSpeaking": _isSpeaking,
    "isListening": _isListening,
    "isAiAnalyzing": _isAiAnalyzing,
    "isWalking": _isWalking,
}

def set_state(**kwargs: Any) -> None:
    """
    Sets one or more state variables in the current context.
    
    Example:
        set_state(mode=AppMode.WORKING, isListening=True)
    """
    for key, value in kwargs.items():
        if key in STATE_VARS:
            STATE_VARS[key].set(value)
        else:
            raise AttributeError(f"'{key}' is not a valid state variable.")

def get_state() -> Dict[str, Any]:
    """
    Retrieves all current state variables from the context as a dictionary.
    """
    return {
        key: var.get()
        for key, var in STATE_VARS.items()
    }
