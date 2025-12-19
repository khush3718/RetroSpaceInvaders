#!/usr/bin/env python3
"""
Space Invaders Game Server Startup Script
"""
import asyncio
import sys
import os

# Add the backend directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

from backend.game_server import main

if __name__ == "__main__":
    print("Starting Space Invaders Game Server...")
    print("Server will be available at: ws://localhost:8765")
    print("Open frontend/index.html in your browser to play!")
    print("Press Ctrl+C to stop the server")
    print("-" * 50)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nServer stopped by user")
    except Exception as e:
        print(f"Server error: {e}")
        sys.exit(1)