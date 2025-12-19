# Design Document

## Overview

The retro Space Invaders game will be implemented as a hybrid Python-HTML application that combines classic arcade gameplay with modern predictive AI features. The system uses Python for core game logic, physics calculations, and AI predictions, while HTML/CSS handles the presentation layer with authentic Win95 styling. Real-time communication between the backend and frontend enables smooth gameplay with live danger heatmap updates.

## Architecture

The system follows a client-server architecture pattern with clear separation of concerns:

```
┌─────────────────┐    WebSocket    ┌─────────────────┐
│   HTML/CSS/JS   │ ←──────────────→ │   Python Core   │
│   Frontend      │                 │   Game Engine   │
│                 │                 │                 │
│ • Rendering     │                 │ • Game Logic    │
│ • Win95 UI      │                 │ • Physics       │
│ • Input Capture │                 │ • AI Predictor  │
│ • Heatmap       │                 │ • State Mgmt    │
└─────────────────┘                 └─────────────────┘
```

The Python backend runs the authoritative game simulation while the frontend provides responsive visual feedback and user interaction. WebSocket communication ensures low-latency updates for real-time gameplay.

## Components and Interfaces

### Core Game Engine (Python)
- **GameState**: Manages overall game state, lives, score, level progression
- **GameObject**: Base class for all game entities (Player, Invader, Bullet)
- **PhysicsEngine**: Handles movement, collision detection, and boundary checking
- **InputHandler**: Processes player commands received from frontend
- **GameLoop**: Main update cycle running at 60 FPS

### AI Prediction System (Python)
- **TrajectoryAnalyzer**: Analyzes current bullet paths and velocities
- **PredictionEngine**: Uses simple linear extrapolation to forecast bullet positions
- **HeatmapGenerator**: Converts predictions into grid-based risk values
- **PatternRecognizer**: Learns from bullet firing patterns to improve predictions

### Communication Layer
- **WebSocketServer**: Handles real-time bidirectional communication
- **MessageProtocol**: Defines JSON message format for game state updates
- **EventDispatcher**: Routes game events to appropriate handlers

### Frontend Renderer (HTML/CSS/JS)
- **GameCanvas**: HTML5 canvas for rendering game objects
- **Win95StyleManager**: CSS classes and styling for retro aesthetics
- **HeatmapOverlay**: Translucent layer showing danger predictions
- **InputCapture**: Keyboard event handling and command transmission

## Data Models

### Game Objects
```python
class GameObject:
    position: Vector2D
    velocity: Vector2D
    bounds: Rectangle
    active: bool
    sprite_id: str

class Player(GameObject):
    lives: int
    can_shoot: bool
    last_shot_time: float

class Invader(GameObject):
    type: InvaderType  # Different point values
    row: int
    column: int

class Bullet(GameObject):
    owner: ObjectType  # PLAYER or ENEMY
    damage: int
```

### Game State
```python
class GameState:
    player: Player
    invaders: List[Invader]
    bullets: List[Bullet]
    score: int
    level: int
    game_status: GameStatus  # PLAYING, PAUSED, GAME_OVER
    high_scores: List[HighScore]
```

### AI Prediction Data
```python
class BulletPrediction:
    bullet_id: str
    current_position: Vector2D
    predicted_positions: List[Vector2D]  # Next 1 second
    confidence: float

class HeatmapCell:
    grid_x: int
    grid_y: int
    danger_level: float  # 0.0 to 1.0
    contributing_bullets: List[str]
```

## Correctness Properties

*A property is a characteristic or behavior that should hold true across all valid executions of a system-essentially, a formal statement about what the system should do. Properties serve as the bridge between human-readable specifications and machine-verifiable correctness guarantees.*

### Movement and Boundary Properties

**Property 1: Player movement respects boundaries**
*For any* player ship position and movement input, the ship should never move beyond screen boundaries regardless of input commands
**Validates: Requirements 1.1, 1.3**

**Property 2: Player shooting mechanics**
*For any* game state, pressing spacebar should create exactly one bullet when no player bullet exists, and should have no effect when a bullet is already active
**Validates: Requirements 1.2**

**Property 3: Bullet cleanup at boundaries**
*For any* bullet (player or enemy), when it reaches screen boundaries, it should be removed from the active bullet list
**Validates: Requirements 1.5, 3.4**

### Fleet Movement Properties

**Property 4: Invader fleet cohesion**
*For any* invader fleet configuration, all remaining invaders should move together as a group, maintaining relative positions during horizontal movement
**Validates: Requirements 2.2, 2.4**

**Property 5: Fleet boundary behavior**
*For any* invader fleet at screen edge, contact with the boundary should trigger downward movement and direction reversal for the entire fleet
**Validates: Requirements 2.3**

**Property 6: Wave progression**
*For any* game state where all invaders are destroyed, a new wave should be spawned with increased difficulty parameters
**Validates: Requirements 2.5**

### Collision and Combat Properties

**Property 7: Collision detection accuracy**
*For any* two game objects with overlapping boundaries, the collision system should detect the intersection and trigger appropriate responses
**Validates: Requirements 7.1, 7.2**

**Property 8: Bullet-target interactions**
*For any* bullet-target collision, both objects should be destroyed and appropriate scoring/damage effects should be applied immediately
**Validates: Requirements 1.4, 3.3, 7.3**

**Property 9: Player death consistency**
*For any* collision between the player ship and enemy objects (invaders or bullets), the player should lose a life and death should be handled consistently
**Validates: Requirements 3.3, 7.4**

### AI Prediction Properties

**Property 10: Trajectory prediction accuracy**
*For any* active enemy bullet, the AI predictor should generate mathematically correct future position predictions based on current velocity and position
**Validates: Requirements 4.1**

**Property 11: Heatmap correspondence**
*For any* set of bullet predictions, the danger heatmap values should accurately reflect the calculated risk levels for each grid cell
**Validates: Requirements 4.2**

**Property 12: Prediction responsiveness**
*For any* change in bullet state (creation, destruction, direction change), the AI predictions should update to reflect the new threat landscape
**Validates: Requirements 4.3**

### Scoring Properties

**Property 13: Score calculation consistency**
*For any* invader destruction, the score system should award points based on the invader's type and position according to defined scoring rules
**Validates: Requirements 6.1**

**Property 14: High score management**
*For any* completed game, the final score should be correctly compared against stored high scores and trigger appropriate responses for new records
**Validates: Requirements 6.3, 6.4**

### Architecture Properties

**Property 15: Game logic independence**
*For any* game logic operation, the core engine should function correctly without dependencies on presentation layer components
**Validates: Requirements 8.1, 8.4**

**Property 16: State communication consistency**
*For any* game state change, updates should be communicated through the defined interface using the correct message format
**Validates: Requirements 8.2, 8.3**

## Error Handling

The system implements comprehensive error handling across all components:

### Input Validation
- Invalid player commands are ignored without affecting game state
- Malformed WebSocket messages are logged and discarded
- Out-of-bounds coordinates are clamped to valid ranges

### Game State Protection
- Collision detection failures default to no-collision to prevent unfair deaths
- AI prediction errors fall back to basic linear extrapolation
- Network disconnections pause the game and attempt reconnection

### Resource Management
- Bullet pools prevent memory leaks from excessive projectile creation
- Sprite loading failures use fallback placeholder graphics
- Audio playback errors continue silently without disrupting gameplay

### Recovery Mechanisms
- Game state corruption triggers automatic reset to last valid state
- WebSocket connection drops initiate automatic reconnection attempts
- Critical errors display user-friendly messages with restart options

## Testing Strategy

The testing approach combines unit testing for specific functionality with property-based testing for universal behaviors:

### Unit Testing Framework
- **Framework**: pytest for Python backend testing
- **Coverage**: Individual functions, classes, and integration points
- **Focus**: Specific examples, edge cases, and error conditions
- **Scope**: Component isolation and mocking of external dependencies

### Property-Based Testing Framework
- **Framework**: Hypothesis for Python property-based testing
- **Configuration**: Minimum 100 iterations per property test
- **Coverage**: Universal properties that should hold across all valid inputs
- **Integration**: Each property test tagged with corresponding design document property

### Testing Categories

**Unit Tests**:
- Game object initialization and state management
- Collision detection algorithms with known coordinates
- Score calculation with specific invader types
- WebSocket message parsing and formatting
- AI prediction algorithms with controlled inputs

**Property-Based Tests**:
- Movement boundaries with random starting positions and inputs
- Collision detection with randomly generated object pairs
- Fleet behavior with various formation configurations
- Bullet lifecycle management across different game states
- AI prediction accuracy with random bullet patterns

**Integration Tests**:
- Full game loop execution with simulated player input
- WebSocket communication between frontend and backend
- Complete wave progression from start to finish
- High score persistence and retrieval
- Error recovery scenarios

### Test Data Generation
- Random game states with valid object configurations
- Boundary condition generators for edge case testing
- Bullet pattern generators for AI prediction validation
- Input sequence generators for player behavior simulation
- Performance stress test scenarios with maximum object counts

The dual testing approach ensures both concrete functionality and general correctness properties are validated, providing comprehensive coverage for reliable gameplay experience.
