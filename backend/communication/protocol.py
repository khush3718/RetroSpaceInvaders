"""
WebSocket communication protocol for Space Invaders game.
"""
import json
from typing import Dict, Any, Optional
from enum import Enum


class MessageType(Enum):
    """Types of messages exchanged between client and server."""
    # Client to Server
    INPUT = "input"
    CONNECT = "connect"
    DISCONNECT = "disconnect"
    
    # Server to Client
    GAME_STATE = "game_state"
    HEATMAP_UPDATE = "heatmap_update"
    GAME_EVENT = "game_event"
    ERROR = "error"


class MessageProtocol:
    """Handles message serialization and deserialization."""
    
    @staticmethod
    def create_message(msg_type: MessageType, data: Dict[str, Any]) -> str:
        """Create a JSON message."""
        message = {
            "type": msg_type.value,
            "timestamp": __import__('time').time(),
            "data": data
        }
        return json.dumps(message)
    
    @staticmethod
    def parse_message(message: str) -> Optional[Dict[str, Any]]:
        """Parse a JSON message."""
        try:
            parsed = json.loads(message)
            if "type" not in parsed or "data" not in parsed:
                return None
            return parsed
        except json.JSONDecodeError:
            return None
    
    @staticmethod
    def create_game_state_message(game_state: Dict[str, Any]) -> str:
        """Create a game state update message."""
        return MessageProtocol.create_message(MessageType.GAME_STATE, game_state)
    
    @staticmethod
    def create_heatmap_message(heatmap_data: Dict[str, Any]) -> str:
        """Create a heatmap update message."""
        return MessageProtocol.create_message(MessageType.HEATMAP_UPDATE, heatmap_data)
    
    @staticmethod
    def create_input_message(command: str, params: Dict[str, Any] = None) -> str:
        """Create an input command message."""
        data = {"command": command}
        if params:
            data.update(params)
        return MessageProtocol.create_message(MessageType.INPUT, data)
    
    @staticmethod
    def create_game_event_message(event: str, details: Dict[str, Any] = None) -> str:
        """Create a game event message."""
        data = {"event": event}
        if details:
            data.update(details)
        return MessageProtocol.create_message(MessageType.GAME_EVENT, data)
    
    @staticmethod
    def create_error_message(error: str, details: str = "") -> str:
        """Create an error message."""
        return MessageProtocol.create_message(MessageType.ERROR, {
            "error": error,
            "details": details
        })
    
    @staticmethod
    def validate_input_message(data: Dict[str, Any]) -> bool:
        """Validate an input message."""
        return "command" in data and isinstance(data["command"], str)
    
    @staticmethod
    def extract_command(data: Dict[str, Any]) -> Optional[str]:
        """Extract command from input message data."""
        return data.get("command") if MessageProtocol.validate_input_message(data) else None