/**
 * Main game client that coordinates all frontend systems
 */

class GameClient {
    constructor() {
        // Initialize components
        this.webSocketClient = null;
        this.renderer = null;
        this.inputHandler = null;
        this.uiManager = null;
        this.audioManager = null;
        
        // Game state
        this.gameState = null;
        this.heatmapData = null;
        this.isConnected = false;
        
        // Performance tracking
        this.lastFrameTime = 0;
        this.frameCount = 0;
        this.fps = 60;
        this.fpsUpdateInterval = null;
        
        this.initialize();
    }
    
    async initialize() {
        try {
            // Initialize UI manager first
            this.uiManager = new UIManager();
            this.uiManager.showLoading('Initializing game...');
            
            // Get canvas elements
            const gameCanvas = document.getElementById('game-canvas');
            const heatmapCanvas = document.getElementById('heatmap-canvas');
            
            if (!gameCanvas || !heatmapCanvas) {
                throw new Error('Canvas elements not found');
            }
            
            // Initialize audio manager
            this.audioManager = new AudioManager();
            
            // Initialize renderer
            this.renderer = new SpriteRenderer(gameCanvas, heatmapCanvas);
            
            // Initialize WebSocket client
            this.webSocketClient = new WebSocketClient();
            this.setupWebSocketHandlers();
            
            // Initialize input handler
            this.inputHandler = new InputHandler(this.webSocketClient);
            
            // Setup UI event handlers
            this.setupUIEventHandlers();
            
            // Start render loop
            this.startRenderLoop();
            
            // Start FPS counter
            this.startFPSCounter();
            
            console.log('Game client initialized successfully');
            
        } catch (error) {
            console.error('Failed to initialize game client:', error);
            this.uiManager?.showNotification('Failed to initialize game', 'error');
        }
    }
    
    setupWebSocketHandlers() {
        // Connection events
        this.webSocketClient.onConnect = () => {
            console.log('Connected to game server');
            this.isConnected = true;
            this.uiManager.updateConnectionStatus('connected');
            this.webSocketClient.sendConnect();
        };
        
        this.webSocketClient.onDisconnect = () => {
            console.log('Disconnected from game server');
            this.isConnected = false;
            this.uiManager.updateConnectionStatus('disconnected');
            this.uiManager.showNotification('Connection lost. Attempting to reconnect...', 'warning');
        };
        
        this.webSocketClient.onError = (error) => {
            console.error('WebSocket error:', error);
            this.uiManager.updateConnectionStatus('disconnected');
            this.uiManager.showNotification('Connection error', 'error');
        };
        
        // Game state updates
        this.webSocketClient.onGameState = (gameState) => {
            this.handleGameStateUpdate(gameState);
        };
        
        // Heatmap updates
        this.webSocketClient.onHeatmapUpdate = (heatmapData) => {
            this.heatmapData = heatmapData;
        };
        
        // Game events
        this.webSocketClient.onGameEvent = (eventData) => {
            this.uiManager.onGameEvent(eventData);
            this.handleGameEvent(eventData);
        };
    }
    
    handleGameStateUpdate(gameState) {
        const previousState = this.gameState;
        this.gameState = gameState;
        
        // Detect state changes for audio cues
        if (previousState && this.audioManager) {
            // Detect bullet creation (shooting sounds)
            if (gameState.bullets && previousState.bullets) {
                const newBullets = gameState.bullets.filter(bullet => 
                    !previousState.bullets.some(prevBullet => 
                        prevBullet.position.x === bullet.position.x && 
                        prevBullet.position.y === bullet.position.y
                    )
                );
                
                newBullets.forEach(bullet => {
                    if (bullet.owner === 'player') {
                        this.audioManager.playerShoot();
                    } else {
                        this.audioManager.enemyShoot();
                    }
                });
            }
            
            // Detect invader destruction (score increase)
            if (gameState.score > previousState.score) {
                this.audioManager.invaderHit();
            }
            
            // Detect player hit (lives decrease)
            if (gameState.player && previousState.player && 
                gameState.player.lives < previousState.player.lives) {
                this.audioManager.playerHit();
            }
        }
        
        this.uiManager.updateGameState(gameState);
        this.inputHandler.onGameStateChange(gameState);
    }
    
    setupUIEventHandlers() {
        // Start game event
        document.addEventListener('startGame', () => {
            if (this.isConnected) {
                this.webSocketClient.sendInput('start_game');
            } else {
                this.uiManager.showNotification('Not connected to server', 'error');
            }
        });
        
        // Play again event
        document.addEventListener('playAgain', () => {
            if (this.isConnected) {
                this.webSocketClient.sendInput('restart');
            } else {
                this.uiManager.showNotification('Not connected to server', 'error');
            }
        });
        
        // High score submission
        document.addEventListener('submitHighScore', (event) => {
            if (this.isConnected) {
                this.webSocketClient.sendInput('submit_high_score', {
                    name: event.detail.name,
                    score: event.detail.score
                });
            }
        });
        
        // Window events
        window.addEventListener('resize', () => {
            this.onWindowResize();
        });
        
        window.addEventListener('beforeunload', () => {
            this.cleanup();
        });
        
        // Visibility change (pause when tab is not visible)
        document.addEventListener('visibilitychange', () => {
            if (document.hidden) {
                // Tab is hidden, could pause the game
                if (this.gameState && this.gameState.game_status === 'playing') {
                    this.webSocketClient.sendInput('pause');
                }
            }
        });
    }
    
    handleGameEvent(eventData) {
        switch (eventData.event) {
            case 'connected':
                this.uiManager.hideLoading();
                break;
                
            case 'game_over':
                if (this.audioManager) {
                    this.audioManager.gameOver();
                }
                break;
                
            case 'level_complete':
                if (this.audioManager) {
                    this.audioManager.levelComplete();
                }
                break;
        }
    }
    
    startRenderLoop() {
        const render = (timestamp) => {
            // Calculate delta time
            const deltaTime = timestamp - this.lastFrameTime;
            this.lastFrameTime = timestamp;
            
            // Update frame count for FPS calculation
            this.frameCount++;
            
            // Render game
            this.render();
            
            // Continue render loop
            requestAnimationFrame(render);
        };
        
        requestAnimationFrame(render);
    }
    
    render() {
        if (!this.renderer) return;
        
        // Render game state
        this.renderer.renderGameState(this.gameState);
        
        // Render heatmap overlay
        if (this.heatmapData) {
            this.renderer.renderHeatmap(this.heatmapData);
        }
        
        // Render UI elements on canvas if needed
        if (this.gameState) {
            this.renderer.renderUI(
                this.gameState.score || 0,
                this.gameState.player ? this.gameState.player.lives : 0,
                this.gameState.level || 1
            );
        }
        
        // Handle special render states
        if (this.gameState) {
            switch (this.gameState.game_status) {
                case 'game_over':
                    this.renderer.renderGameOver(this.gameState.score || 0);
                    break;
                    
                case 'paused':
                    this.renderer.renderPaused();
                    break;
            }
        }
    }
    
    startFPSCounter() {
        let lastTime = performance.now();
        let frameCount = 0;
        
        this.fpsUpdateInterval = setInterval(() => {
            const currentTime = performance.now();
            const deltaTime = currentTime - lastTime;
            
            this.fps = (frameCount * 1000) / deltaTime;
            this.uiManager.updateFPS(this.fps);
            
            frameCount = 0;
            lastTime = currentTime;
        }, 1000);
        
        // Count frames
        const countFrame = () => {
            frameCount++;
            requestAnimationFrame(countFrame);
        };
        requestAnimationFrame(countFrame);
    }
    
    onWindowResize() {
        // Handle window resize
        if (this.uiManager) {
            this.uiManager.onResize();
        }
        
        // Could adjust canvas size here if needed
        // Currently handled by CSS
    }
    
    // Method to get current game statistics
    getGameStats() {
        return {
            connected: this.isConnected,
            fps: this.fps,
            gameState: this.gameState ? {
                status: this.gameState.game_status,
                score: this.gameState.score,
                level: this.gameState.level,
                lives: this.gameState.player ? this.gameState.player.lives : 0
            } : null,
            heatmapActive: !!(this.heatmapData && this.heatmapData.heatmap && this.heatmapData.heatmap.length > 0),
            audioEnabled: this.audioManager ? this.audioManager.isEnabled() : false
        };
    }
    
    // Method to toggle debug information
    toggleDebugInfo() {
        const stats = this.getGameStats();
        console.log('Game Statistics:', stats);
        
        if (this.inputHandler) {
            console.log('Input State:', this.inputHandler.getInputState());
        }
        
        return stats;
    }
    
    // Audio control methods
    setAudioEnabled(enabled) {
        if (this.audioManager) {
            this.audioManager.setEnabled(enabled);
        }
    }
    
    setAudioVolume(volume) {
        if (this.audioManager) {
            this.audioManager.setVolume(volume);
        }
    }
    
    testAudio() {
        if (this.audioManager) {
            this.audioManager.testAllSounds();
        }
    }
    
    // Cleanup method
    cleanup() {
        if (this.fpsUpdateInterval) {
            clearInterval(this.fpsUpdateInterval);
        }
        
        if (this.webSocketClient) {
            this.webSocketClient.disconnect();
        }
        
        if (this.inputHandler) {
            this.inputHandler.destroy();
        }
        
        if (this.uiManager) {
            this.uiManager.destroy();
        }
        
        if (this.audioManager) {
            this.audioManager.destroy();
        }
    }
}

// Initialize game when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    console.log('Initializing Space Invaders game client...');
    
    // Create global game client instance
    window.gameClient = new GameClient();
    
    // Add debug methods to window for development
    window.debugGame = () => window.gameClient.toggleDebugInfo();
    window.getGameStats = () => window.gameClient.getGameStats();
    window.testAudio = () => window.gameClient.testAudio();
    window.setAudioVolume = (volume) => window.gameClient.setAudioVolume(volume);
    window.setAudioEnabled = (enabled) => window.gameClient.setAudioEnabled(enabled);
});

// Handle page unload
window.addEventListener('beforeunload', () => {
    if (window.gameClient) {
        window.gameClient.cleanup();
    }
});