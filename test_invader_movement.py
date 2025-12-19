#!/usr/bin/env python3
"""
Test script to verify invader movement is working
"""
import sys
import os
sys.path.append(os.path.dirname(__file__))

from backend.core.game_state import GameState

def test_invader_movement():
    """Test that invaders move correctly after game starts"""
    print("Testing invader movement...")
    
    # Create and start game
    game_state = GameState()
    game_state.process_input("start_game")
    
    print(f"Game started with {len(game_state.invaders)} invaders")
    
    # Get initial positions of first few invaders
    initial_positions = []
    for i in range(min(3, len(game_state.invaders))):
        inv = game_state.invaders[i]
        initial_positions.append((inv.position.x, inv.position.y))
        print(f"Invader {i} initial position: ({inv.position.x}, {inv.position.y})")
    
    print(f"Initial invader direction: {game_state.invader_direction}")
    
    # Simulate a few game updates
    dt = 1/60  # 60 FPS
    for frame in range(10):
        game_state.update(dt)
    
    print(f"\nAfter 10 frames:")
    print(f"Invader direction: {game_state.invader_direction}")
    
    # Check if positions changed
    for i in range(min(3, len(game_state.invaders))):
        inv = game_state.invaders[i]
        old_x, old_y = initial_positions[i]
        new_x, new_y = inv.position.x, inv.position.y
        
        print(f"Invader {i}: ({old_x}, {old_y}) -> ({new_x}, {new_y})")
        print(f"  Movement: dx={new_x - old_x:.2f}, dy={new_y - old_y:.2f}")
        print(f"  Velocity: ({inv.velocity.x}, {inv.velocity.y})")
    
    # Test more frames to see if they hit edge and drop
    print(f"\nSimulating more frames to test edge detection...")
    for frame in range(200):  # More frames to potentially hit edge
        game_state.update(dt)
        if frame % 50 == 0:
            first_inv = game_state.invaders[0]
            print(f"Frame {frame}: Invader 0 at ({first_inv.position.x:.1f}, {first_inv.position.y:.1f}), direction: {game_state.invader_direction}")
    
    print("\nInvader movement test completed!")

if __name__ == "__main__":
    test_invader_movement()