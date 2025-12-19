# Space Invaders - Retro Win95 Edition

A retro-styled Space Invaders game with Win95 aesthetics and AI-powered danger prediction heatmap.

## Features

- **Classic Space Invaders Gameplay**: Move, shoot, and defend against waves of alien invaders
- **Win95 Retro Styling**: Authentic Windows 95 UI elements and color scheme
- **AI Danger Heatmap**: Real-time prediction overlay showing where enemy bullets are likely to be
- **Retro Sound Effects**: Procedurally generated 8-bit style audio
- **High Score System**: Track and save your best scores
- **Responsive Controls**: Keyboard and touch controls for mobile devices

## Architecture

- **Backend**: Python with WebSocket server for real-time communication
- **Frontend**: HTML5 Canvas with JavaScript for rendering and input
- **AI System**: Linear extrapolation for bullet trajectory prediction
- **Communication**: WebSocket protocol for low-latency updates

## Requirements

- Python 3.7+
- Modern web browser with WebSocket support
- Required Python packages (see requirements.txt)

## Installation

1. Clone or download the project files
2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Running the Game

1. Start the game server:
   ```bash
   python run_server.py
   ```

2. Open `frontend/index.html` in your web browser

3. Click "Start Game" to begin playing!

## Controls

- **Arrow Keys**: Move left/right
- **Spacebar**: Shoot
- **P**: Pause/Resume
- **Enter**: Start game (in menus)

## Game Features

### AI Danger Heatmap
The game features a unique AI-powered danger prediction system that:
- Analyzes enemy bullet trajectories in real-time
- Predicts where bullets will be in the next 0.5-1 seconds
- Displays a translucent overlay with color-coded danger levels:
  - Yellow: Low danger
  - Orange: Medium danger  
  - Red: High danger

### Win95 Styling
Authentic retro experience with:
- Classic Windows 95 color palette and UI elements
- Pixelated sprites and fonts
- Retro dialog boxes and buttons
- Nostalgic sound effects

### Scoring System
- Different invader types award different points
- High score tracking with name entry
- Persistent score storage

## Development

### Project Structure
```
├── backend/
│   ├── core/           # Game logic and objects
│   ├── ai/             # AI prediction system
│   ├── communication/  # WebSocket server
│   └── game_server.py  # Main server entry point
├── frontend/
│   ├── js/             # JavaScript game client
│   ├── styles.css      # Win95 styling
│   └── index.html      # Main game page
└── requirements.txt    # Python dependencies
```

### Key Components

**Backend:**
- `GameState`: Manages game logic and state
- `PhysicsEngine`: Handles collision detection
- `PredictionEngine`: AI trajectory analysis
- `WebSocketServer`: Real-time communication

**Frontend:**
- `GameClient`: Main client coordinator
- `SpriteRenderer`: Canvas-based rendering
- `InputHandler`: Keyboard/touch input
- `UIManager`: Interface management
- `AudioManager`: Retro sound effects

## Debugging

Open browser console and use these debug commands:
- `debugGame()`: Show current game statistics
- `testAudio()`: Test all sound effects
- `setAudioVolume(0.5)`: Adjust audio volume
- `getGameStats()`: Get detailed game state

## Browser Compatibility

Tested on:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## License

This project is for educational and demonstration purposes.

## Credits

Inspired by the classic Space Invaders arcade game with modern enhancements and retro Win95 styling.