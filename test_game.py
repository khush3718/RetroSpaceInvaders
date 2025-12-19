#!/usr/bin/env python3
"""
Simple test script to verify the game components work
"""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

def test_imports():
    """Test that all modules can be imported"""
    try:
        print("Testing imports...")
        
        # Test core modules
        from core.game_objects import Player, Invader, Bullet, Vector2D, InvaderType
        print("✓ Core game objects imported")
        
        from core.game_state import GameState
        print("✓ Game state imported")
        
        from core.physics import PhysicsEngine
        print("✓ Physics engine imported")
        
        from ai.prediction import PredictionEngine
        print("✓ AI prediction engine imported")
        
        from communication.protocol import MessageProtocol
        print("✓ Communication protocol imported")
        
        from communication.websocket_server import WebSocketServer
        print("✓ WebSocket server imported")
        
        print("All imports successful!")
        return True
        
    except Exception as e:
        print(f"✗ Import failed: {e}")
        return False

def test_basic_functionality():
    """Test basic game functionality"""
    try:
        print("\nTesting basic functionality...")
        
        # Test game objects
        from core.game_objects import Player, Invader, Bullet, Vector2D, InvaderType, ObjectType
        
        player = Player(Vector2D(400, 550))
        print(f"✓ Player created at position ({player.position.x}, {player.position.y})")
        
        invader = Invader(Vector2D(100, 100), InvaderType.SMALL, 0, 0)
        print(f"✓ Invader created: {invader.invader_type.name}")
        
        bullet = Bullet(Vector2D(400, 500), Vector2D(0, -300), ObjectType.PLAYER)
        print(f"✓ Bullet created with velocity ({bullet.velocity.x}, {bullet.velocity.y})")
        
        # Test game state
        from core.game_state import GameState
        from core.physics import PhysicsEngine
        from ai.prediction import PredictionEngine
        
        game_state = GameState()
        game_state.initialize_game()
        print(f"✓ Game state initialized with {len(game_state.invaders)} invaders")
        
        # Test physics
        physics = PhysicsEngine()
        print("✓ Physics engine created")
        
        # Test AI prediction
        ai_predictor = PredictionEngine()
        print("✓ AI prediction engine created")
        
        print("Basic functionality tests passed!")
        return True
        
    except Exception as e:
        print(f"✗ Functionality test failed: {e}")
        return False

def test_game_loop():
    """Test a simple game loop iteration"""
    try:
        print("\nTesting game loop...")
        
        from core.game_state import GameState
        from core.physics import PhysicsEngine
        from ai.prediction import PredictionEngine
        
        # Create game components
        game_state = GameState()
        physics_engine = PhysicsEngine()
        prediction_engine = PredictionEngine()
        
        # Initialize game
        game_state.initialize_game()
        
        # Simulate one update cycle
        dt = 1/60  # 60 FPS
        
        # Update game state
        game_state.update(dt)
        
        # Get all active objects
        all_objects = []
        if game_state.player and game_state.player.active:
            all_objects.append(game_state.player)
        all_objects.extend([inv for inv in game_state.invaders if inv.active])
        all_objects.extend([bullet for bullet in game_state.bullets if bullet.active])
        
        # Update physics
        physics_engine.update(dt, all_objects)
        
        # Update AI predictions
        heatmap_data = prediction_engine.update(game_state.bullets)
        
        print(f"✓ Game loop completed successfully")
        print(f"  - Active objects: {len(all_objects)}")
        print(f"  - Player lives: {game_state.player.lives}")
        print(f"  - Score: {game_state.score}")
        print(f"  - Game status: {game_state.game_status.value}")
        
        return True
        
    except Exception as e:
        print(f"✗ Game loop test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("Space Invaders Game Test Suite")
    print("=" * 40)
    
    success = True
    
    # Run tests
    success &= test_imports()
    success &= test_basic_functionality()
    success &= test_game_loop()
    
    print("\n" + "=" * 40)
    if success:
        print("✓ All tests passed! Game is ready to run.")
        print("\nTo start the game:")
        print("1. Run: python run_server.py")
        print("2. Open frontend/index.html in your browser")
    else:
        print("✗ Some tests failed. Check the errors above.")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())