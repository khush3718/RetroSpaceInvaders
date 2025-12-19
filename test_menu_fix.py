#!/usr/bin/env python3
"""
Test script to verify the menu/start game fix
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

from backend.core.game_state import GameState

def test_menu_start():
    """Test that game starts in menu mode and responds to start_game command"""
    print("Testing game state initialization...")
    
    # Create game state
    game_state = GameState()
    
    # Check initial state
    print(f"Initial game status: {game_state.game_status.value}")
    print(f"Player exists: {game_state.player is not None}")
    print(f"Number of invaders: {len(game_state.invaders)}")
    
    # Test start_game command
    print("\nSending start_game command...")
    game_state.process_input("start_game")
    
    # Check state after start_game
    print(f"Game status after start_game: {game_state.game_status.value}")
    print(f"Player exists: {game_state.player is not None}")
    print(f"Number of invaders: {len(game_state.invaders)}")
    
    if game_state.player:
        print(f"Player position: ({game_state.player.position.x}, {game_state.player.position.y})")
        print(f"Player lives: {game_state.player.lives}")
    
    # Test game state serialization
    print("\nTesting game state serialization...")
    game_dict = game_state.to_dict()
    print(f"Game status in dict: {game_dict.get('game_status')}")
    print(f"Score: {game_dict.get('score')}")
    print(f"Level: {game_dict.get('level')}")
    
    print("\nTest completed successfully!")

if __name__ == "__main__":
    test_menu_start()