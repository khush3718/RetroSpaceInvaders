"""
Main game server that coordinates all game systems and handles client communication.
"""
import asyncio
import time
import logging
from typing import Dict, Any, Optional
from websockets.server import WebSocketServerProtocol

import sys
import os
sys.path.append(os.path.dirname(__file__))
from core.game_state import GameState
from core.physics import PhysicsEngine
from ai.prediction import PredictionEngine
from communication.websocket_server import WebSocketServer
from communication.protocol import MessageProtocol, MessageType


class GameLoop:
    """Main game loop that coordinates all game systems."""
    
    def __init__(self, target_fps: int = 60):
        self.target_fps = target_fps
        self.frame_time = 1.0 / target_fps
        self.running = False
        
        # Initialize game systems
        self.game_state = GameState()
        self.physics_engine = PhysicsEngine()
        self.prediction_engine = PredictionEngine()
        self.websocket_server = WebSocketServer()
        
        # Performance tracking
        self.last_frame_time = 0.0
        self.frame_count = 0
        self.fps_counter = 0.0
        self.last_fps_update = 0.0
        
        # Set up logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
        
        # Register message handlers
        self.setup_message_handlers()
    
    def setup_message_handlers(self):
        """Set up WebSocket message handlers."""
        self.websocket_server.register_handler(
            MessageType.INPUT.value, 
            self.handle_input_message
        )
        self.websocket_server.register_handler(
            MessageType.CONNECT.value, 
            self.handle_connect_message
        )
    
    async def handle_input_message(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle input messages from clients."""
        command = MessageProtocol.extract_command(data)
        if command:
            self.game_state.process_input(command)
    
    async def handle_connect_message(self, websocket: WebSocketServerProtocol, data: Dict[str, Any]):
        """Handle client connection messages."""
        try:
            # Send current game state to newly connected client
            game_state_data = self.game_state.to_dict()
            message = MessageProtocol.create_game_state_message(game_state_data)
            await self.websocket_server.send_to_client(websocket, message)
        except Exception as e:
            self.logger.error(f"Error in handle_connect_message: {e}")
            error_msg = MessageProtocol.create_error_message("connect_failed", str(e))
            await self.websocket_server.send_to_client(websocket, error_msg)
    
    async def start(self):
        """Start the game server and main loop."""
        self.logger.info("Starting Space Invaders game server")
        
        # Start in menu mode (don't initialize game yet)
        # Game will be initialized when client sends "start_game" command
        self.running = True
        
        # Start WebSocket server in background
        server_task = asyncio.create_task(self.websocket_server.start_server())
        
        # Start main game loop
        game_loop_task = asyncio.create_task(self.run_game_loop())
        
        try:
            # Run both tasks concurrently
            await asyncio.gather(server_task, game_loop_task)
        except KeyboardInterrupt:
            self.logger.info("Received shutdown signal")
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop the game server."""
        self.logger.info("Stopping game server")
        self.running = False
        await self.websocket_server.stop_server()
    
    async def run_game_loop(self):
        """Main game loop running at target FPS."""
        self.last_frame_time = time.time()
        
        while self.running:
            frame_start = time.time()
            
            # Calculate delta time
            dt = frame_start - self.last_frame_time
            self.last_frame_time = frame_start
            
            # Update game systems
            await self.update_game(dt)
            
            # Calculate frame timing
            frame_end = time.time()
            frame_duration = frame_end - frame_start
            
            # Sleep to maintain target FPS
            sleep_time = max(0, self.frame_time - frame_duration)
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
            
            # Update performance counters
            self.update_performance_counters(frame_end)
    
    async def update_game(self, dt: float):
        """Update all game systems for one frame."""
        try:
            # Update game state
            self.game_state.update(dt)
            
            # Get all active game objects
            all_objects = []
            if self.game_state.player and self.game_state.player.active:
                all_objects.append(self.game_state.player)
            all_objects.extend([inv for inv in self.game_state.invaders if inv.active])
            all_objects.extend([bullet for bullet in self.game_state.bullets if bullet.active])
            
            # Update physics and handle collisions
            self.physics_engine.update(dt, all_objects)
            self.physics_engine.process_collision_responses(self.game_state)
            
            # Update AI predictions and heatmap
            heatmap_data = self.prediction_engine.update(self.game_state.bullets)
            
            # Broadcast updates to clients
            await self.broadcast_updates(heatmap_data)
            
        except Exception as e:
            self.logger.error(f"Error in game update: {e}")
    
    async def broadcast_updates(self, heatmap_data: Optional[Dict[str, Any]]):
        """Broadcast game state and heatmap updates to all clients."""
        try:
            # Always broadcast game state
            game_state_data = self.game_state.to_dict()
            await self.websocket_server.broadcast_game_state(game_state_data)
            
            # Broadcast heatmap updates if available
            if heatmap_data:
                await self.websocket_server.broadcast_heatmap_update(heatmap_data)
            
            # Broadcast game events
            await self.broadcast_game_events()
            
        except Exception as e:
            self.logger.error(f"Error broadcasting updates: {e}")
    
    async def broadcast_game_events(self):
        """Broadcast important game events."""
        # Check for game over
        if self.game_state.game_status.value == "game_over":
            await self.websocket_server.broadcast_game_event(
                "game_over",
                {
                    "final_score": self.game_state.score,
                    "level": self.game_state.level,
                    "is_high_score": self.game_state.is_high_score()
                }
            )
        
        # Check for level completion
        active_invaders = [inv for inv in self.game_state.invaders if inv.active]
        if not active_invaders and self.game_state.game_status.value == "playing":
            await self.websocket_server.broadcast_game_event(
                "level_complete",
                {
                    "level": self.game_state.level,
                    "score": self.game_state.score
                }
            )
    
    def update_performance_counters(self, current_time: float):
        """Update FPS and performance counters."""
        self.frame_count += 1
        
        # Update FPS counter every second
        if current_time - self.last_fps_update >= 1.0:
            self.fps_counter = self.frame_count / (current_time - self.last_fps_update)
            self.frame_count = 0
            self.last_fps_update = current_time
            
            # Log performance info occasionally
            if int(current_time) % 10 == 0:  # Every 10 seconds
                self.logger.info(f"FPS: {self.fps_counter:.1f}, Clients: {self.websocket_server.get_client_count()}")
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get current performance statistics."""
        return {
            "fps": self.fps_counter,
            "target_fps": self.target_fps,
            "connected_clients": self.websocket_server.get_client_count(),
            "game_status": self.game_state.game_status.value,
            "active_objects": {
                "invaders": len([inv for inv in self.game_state.invaders if inv.active]),
                "bullets": len([bullet for bullet in self.game_state.bullets if bullet.active]),
                "player_lives": self.game_state.player.lives if self.game_state.player else 0
            }
        }


# Main entry point
async def main():
    """Main entry point for the game server."""
    game_loop = GameLoop()
    
    try:
        await game_loop.start()
    except KeyboardInterrupt:
        print("\nShutting down game server...")
    except Exception as e:
        print(f"Error running game server: {e}")
    finally:
        await game_loop.stop()


if __name__ == "__main__":
    asyncio.run(main())