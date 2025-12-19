/**
 * Input handler for Space Invaders game
 */

class InputHandler {
    constructor(webSocketClient) {
        this.client = webSocketClient;
        this.keys = {};
        this.keyBindings = {
            'ArrowLeft': 'move_left',
            'ArrowRight': 'move_right',
            'Space': 'shoot',
            ' ': 'shoot',  // Alternative space key
            'KeyP': 'pause',
            'Escape': 'pause',
            'Enter': 'start_game',
            'KeyR': 'restart'
        };
        
        // Track key states to prevent spam
        this.keyStates = {};
        this.lastKeyTime = {};
        this.keyRepeatDelay = 50; // Minimum time between key repeats (ms)
        this.shootCooldown = 200; // Minimum time between shots (ms)
        
        // Movement state
        this.isMovingLeft = false;
        this.isMovingRight = false;
        this.movementInterval = null;
        this.movementRate = 1000 / 60; // 60 FPS movement updates
        
        this.setupEventListeners();
    }
    
    setupEventListeners() {
        // Keyboard events
        document.addEventListener('keydown', (event) => this.handleKeyDown(event));
        document.addEventListener('keyup', (event) => this.handleKeyUp(event));
        
        // Prevent default behavior for game keys
        document.addEventListener('keydown', (event) => {
            if (this.keyBindings[event.code] || this.keyBindings[event.key]) {
                event.preventDefault();
            }
        });
        
        // Focus management
        window.addEventListener('focus', () => {
            // Clear all key states when window regains focus
            this.clearAllKeys();
        });
        
        window.addEventListener('blur', () => {
            // Clear all key states when window loses focus
            this.clearAllKeys();
        });
        
        // Touch/mobile support (basic)
        this.setupTouchControls();
    }
    
    handleKeyDown(event) {
        const command = this.keyBindings[event.code] || this.keyBindings[event.key];
        if (!command) return;
        
        const currentTime = Date.now();
        const keyId = event.code || event.key;
        
        // Prevent key repeat spam
        if (this.keyStates[keyId] && 
            currentTime - this.lastKeyTime[keyId] < this.keyRepeatDelay) {
            return;
        }
        
        this.keyStates[keyId] = true;
        this.lastKeyTime[keyId] = currentTime;
        
        // Handle different types of commands
        switch (command) {
            case 'move_left':
                this.startMovement('left');
                break;
                
            case 'move_right':
                this.startMovement('right');
                break;
                
            case 'shoot':
                this.handleShoot(currentTime);
                break;
                
            case 'pause':
            case 'start_game':
            case 'restart':
                this.sendCommand(command);
                break;
        }
    }
    
    handleKeyUp(event) {
        const command = this.keyBindings[event.code] || this.keyBindings[event.key];
        if (!command) return;
        
        const keyId = event.code || event.key;
        this.keyStates[keyId] = false;
        
        // Handle movement stop
        switch (command) {
            case 'move_left':
                this.stopMovement('left');
                break;
                
            case 'move_right':
                this.stopMovement('right');
                break;
        }
    }
    
    startMovement(direction) {
        if (direction === 'left') {
            this.isMovingLeft = true;
            this.isMovingRight = false; // Stop opposite movement
        } else if (direction === 'right') {
            this.isMovingRight = true;
            this.isMovingLeft = false; // Stop opposite movement
        }
        
        // Start continuous movement if not already running
        if (!this.movementInterval) {
            this.movementInterval = setInterval(() => {
                this.updateMovement();
            }, this.movementRate);
        }
    }
    
    stopMovement(direction) {
        if (direction === 'left') {
            this.isMovingLeft = false;
        } else if (direction === 'right') {
            this.isMovingRight = false;
        }
        
        // Stop movement interval if no movement is active
        if (!this.isMovingLeft && !this.isMovingRight && this.movementInterval) {
            clearInterval(this.movementInterval);
            this.movementInterval = null;
        }
    }
    
    updateMovement() {
        if (this.isMovingLeft) {
            this.sendCommand('move_left');
        } else if (this.isMovingRight) {
            this.sendCommand('move_right');
        }
    }
    
    handleShoot(currentTime) {
        // Implement shooting cooldown
        if (this.lastShootTime && currentTime - this.lastShootTime < this.shootCooldown) {
            return;
        }
        
        this.lastShootTime = currentTime;
        this.sendCommand('shoot');
    }
    
    sendCommand(command, params = {}) {
        if (this.client && this.client.isConnected()) {
            this.client.sendInput(command, params);
        } else {
            console.log(`Command queued (not connected): ${command}`);
        }
    }
    
    clearAllKeys() {
        this.keyStates = {};
        this.isMovingLeft = false;
        this.isMovingRight = false;
        
        if (this.movementInterval) {
            clearInterval(this.movementInterval);
            this.movementInterval = null;
        }
    }
    
    setupTouchControls() {
        // Create virtual controls for mobile devices
        const isMobile = /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
        
        if (isMobile) {
            this.createVirtualControls();
        }
    }
    
    createVirtualControls() {
        // Create a simple virtual control overlay
        const controlsDiv = document.createElement('div');
        controlsDiv.className = 'virtual-controls';
        controlsDiv.style.cssText = `
            position: fixed;
            bottom: 20px;
            left: 50%;
            transform: translateX(-50%);
            display: flex;
            gap: 10px;
            z-index: 1000;
            pointer-events: auto;
        `;
        
        // Left button
        const leftBtn = this.createVirtualButton('←', () => {
            this.startMovement('left');
        }, () => {
            this.stopMovement('left');
        });
        
        // Right button
        const rightBtn = this.createVirtualButton('→', () => {
            this.startMovement('right');
        }, () => {
            this.stopMovement('right');
        });
        
        // Shoot button
        const shootBtn = this.createVirtualButton('🚀', () => {
            this.handleShoot(Date.now());
        });
        
        controlsDiv.appendChild(leftBtn);
        controlsDiv.appendChild(rightBtn);
        controlsDiv.appendChild(shootBtn);
        
        document.body.appendChild(controlsDiv);
    }
    
    createVirtualButton(text, onStart, onEnd = null) {
        const button = document.createElement('button');
        button.textContent = text;
        button.style.cssText = `
            width: 60px;
            height: 60px;
            font-size: 24px;
            background: var(--win95-gray);
            border: 2px outset var(--win95-gray);
            color: var(--win95-black);
            cursor: pointer;
            user-select: none;
            touch-action: manipulation;
        `;
        
        // Touch events
        button.addEventListener('touchstart', (e) => {
            e.preventDefault();
            button.style.border = '2px inset var(--win95-gray)';
            onStart();
        });
        
        button.addEventListener('touchend', (e) => {
            e.preventDefault();
            button.style.border = '2px outset var(--win95-gray)';
            if (onEnd) onEnd();
        });
        
        // Mouse events for desktop testing
        button.addEventListener('mousedown', (e) => {
            e.preventDefault();
            button.style.border = '2px inset var(--win95-gray)';
            onStart();
        });
        
        button.addEventListener('mouseup', (e) => {
            e.preventDefault();
            button.style.border = '2px outset var(--win95-gray)';
            if (onEnd) onEnd();
        });
        
        // Prevent context menu
        button.addEventListener('contextmenu', (e) => e.preventDefault());
        
        return button;
    }
    
    // Method to handle game state changes that might affect input
    onGameStateChange(gameState) {
        // Disable input during game over or menu states
        if (gameState && (gameState.game_status === 'game_over' || gameState.game_status === 'menu')) {
            this.clearAllKeys();
        }
    }
    
    // Method to get current input state (for debugging)
    getInputState() {
        return {
            keyStates: { ...this.keyStates },
            isMovingLeft: this.isMovingLeft,
            isMovingRight: this.isMovingRight,
            movementActive: !!this.movementInterval,
            lastShootTime: this.lastShootTime
        };
    }
    
    // Method to enable/disable input
    setEnabled(enabled) {
        if (!enabled) {
            this.clearAllKeys();
        }
        this.enabled = enabled;
    }
    
    // Cleanup method
    destroy() {
        this.clearAllKeys();
        
        // Remove event listeners
        document.removeEventListener('keydown', this.handleKeyDown);
        document.removeEventListener('keyup', this.handleKeyUp);
        
        // Remove virtual controls if they exist
        const virtualControls = document.querySelector('.virtual-controls');
        if (virtualControls) {
            virtualControls.remove();
        }
    }
}