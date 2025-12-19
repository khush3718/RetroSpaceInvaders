"""
WebSocket server for real-time communication with the Space Invaders frontend.
"""
import asyncio
import websockets
import json
import logging
from typing import Set, Dict, Any, Optional
from websockets.server import WebSocketServerProtocol
from .protocol import MessageProtocol, MessageType


class WebSocketServer:
    """WebSocket server for handling client connections and message routing."""
    
    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.clients: Set[WebSocketServerProtocol] = set()
        self.message_handlers: Dict[str, callable] = {}
        self.running = False
        self.server = None
        
        # Set up logging
        logging.basicConfig(level=logging.INFO)
        self.logger = logging.getLogger(__name__)
    
    def register_handler(self, message_type: str, handler: callable):
        """Register a message handler for a specific message type."""
        self.message_handlers[message_type] = handler
        self.logger.info(f"Registered handler for message type: {message_type}")
    
    async def start_server(self):
        """Start the WebSocket server."""
        self.logger.info(f"Starting WebSocket server on {self.host}:{self.port}")
        
        try:
            async def handler(websocket):
                await self.handle_client(websocket)
            
            self.server = await websockets.serve(
                handler,
                self.host,
                self.port,
                ping_interval=20,
                ping_timeout=10
            )
            self.running = True
            self.logger.info("WebSocket server started successfully")
            
            # Keep the server running
            await self.server.wait_closed()
            
        except Exception as e:
            self.logger.error(f"Failed to start WebSocket server: {e}")
            raise
    
    async def stop_server(self):
        """Stop the WebSocket server."""
        if self.server:
            self.logger.info("Stopping WebSocket server")
            self.running = False
            self.server.close()
            await self.server.wait_closed()
            
            # Close all client connections
            if self.clients:
                await asyncio.gather(
                    *[client.close() for client in self.clients],
                    return_exceptions=True
                )
            self.clients.clear()
            self.logger.info("WebSocket server stopped")
    
    async def handle_client(self, websocket: WebSocketServerProtocol):
        """Handle a new client connection."""
        self.logger.info(f"New client connected from {websocket.remote_address}")
        self.clients.add(websocket)
        
        try:
            # Send welcome message
            welcome_msg = MessageProtocol.create_game_event_message(
                "connected", 
                {"message": "Connected to Space Invaders server"}
            )
            await websocket.send(welcome_msg)
            
            # Handle messages from this client
            async for message in websocket:
                await self.process_message(websocket, message)
                
        except websockets.exceptions.ConnectionClosed:
            self.logger.info(f"Client {websocket.remote_address} disconnected")
        except Exception as e:
            self.logger.error(f"Error handling client {websocket.remote_address}: {e}")
        finally:
            self.clients.discard(websocket)
    
    async def process_message(self, websocket: WebSocketServerProtocol, message: str):
        """Process a message from a client."""
        try:
            parsed_message = MessageProtocol.parse_message(message)
            if not parsed_message:
                error_msg = MessageProtocol.create_error_message(
                    "Invalid message format",
                    "Message could not be parsed as JSON"
                )
                await websocket.send(error_msg)
                return
            
            message_type = parsed_message.get("type")
            message_data = parsed_message.get("data", {})
            
            # Route message to appropriate handler
            if message_type in self.message_handlers:
                try:
                    await self.message_handlers[message_type](websocket, message_data)
                except Exception as e:
                    self.logger.error(f"Error in message handler for {message_type}: {e}")
                    error_msg = MessageProtocol.create_error_message(
                        "Handler error",
                        f"Error processing {message_type} message"
                    )
                    await websocket.send(error_msg)
            else:
                self.logger.warning(f"No handler registered for message type: {message_type}")
                error_msg = MessageProtocol.create_error_message(
                    "Unknown message type",
                    f"No handler for message type: {message_type}"
                )
                await websocket.send(error_msg)
                
        except Exception as e:
            self.logger.error(f"Error processing message: {e}")
            error_msg = MessageProtocol.create_error_message(
                "Processing error",
                "Failed to process message"
            )
            await websocket.send(error_msg)
    
    async def broadcast_message(self, message: str):
        """Broadcast a message to all connected clients."""
        if not self.clients:
            return
        
        # Send to all clients, removing any that have disconnected
        disconnected_clients = set()
        
        for client in self.clients.copy():
            try:
                await client.send(message)
            except websockets.exceptions.ConnectionClosed:
                disconnected_clients.add(client)
            except Exception as e:
                self.logger.error(f"Error broadcasting to client: {e}")
                disconnected_clients.add(client)
        
        # Remove disconnected clients
        self.clients -= disconnected_clients
    
    async def send_to_client(self, websocket: WebSocketServerProtocol, message: str):
        """Send a message to a specific client."""
        try:
            await websocket.send(message)
        except websockets.exceptions.ConnectionClosed:
            self.clients.discard(websocket)
        except Exception as e:
            self.logger.error(f"Error sending message to client: {e}")
            self.clients.discard(websocket)
    
    async def broadcast_game_state(self, game_state: Dict[str, Any]):
        """Broadcast game state to all clients."""
        message = MessageProtocol.create_game_state_message(game_state)
        await self.broadcast_message(message)
    
    async def broadcast_heatmap_update(self, heatmap_data: Dict[str, Any]):
        """Broadcast heatmap update to all clients."""
        message = MessageProtocol.create_heatmap_message(heatmap_data)
        await self.broadcast_message(message)
    
    async def broadcast_game_event(self, event: str, details: Dict[str, Any] = None):
        """Broadcast a game event to all clients."""
        message = MessageProtocol.create_game_event_message(event, details)
        await self.broadcast_message(message)
    
    def get_client_count(self) -> int:
        """Get the number of connected clients."""
        return len(self.clients)
    
    def is_running(self) -> bool:
        """Check if the server is running."""
        return self.running