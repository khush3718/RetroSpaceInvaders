/**
 * UI Manager for Space Invaders game interface
 */

class UIManager {
    constructor() {
        this.elements = {
            // Status bar elements
            scoreDisplay: document.getElementById('score-display'),
            livesDisplay: document.getElementById('lives-display'),
            levelDisplay: document.getElementById('level-display'),
            fpsDisplay: document.getElementById('fps-display'),

            // Connection status
            connectionStatus: document.getElementById('connection-status'),

            // Game messages
            gameMessages: document.getElementById('game-messages'),

            // Dialogs
            gameOverDialog: document.getElementById('game-over-dialog'),
            highScoresDialog: document.getElementById('high-scores-dialog'),
            startMenuDialog: document.getElementById('start-menu-dialog'),
            loadingScreen: document.getElementById('loading-screen'),

            // Dialog content
            finalScore: document.getElementById('final-score'),
            highScoreMessage: document.getElementById('high-score-message'),
            nameInputSection: document.getElementById('name-input-section'),
            playerNameInput: document.getElementById('player-name'),
            highScoresContent: document.getElementById('high-scores-content'),

            // Buttons
            playAgainBtn: document.getElementById('play-again-btn'),
            highScoresBtn: document.getElementById('high-scores-btn'),
            startGameBtn: document.getElementById('start-game-btn'),
            viewHighScoresBtn: document.getElementById('view-high-scores-btn'),
            closeHighScoresBtn: document.getElementById('close-high-scores-btn'),
            closeHighScores: document.getElementById('close-high-scores'),
        };

        this.currentGameState = null;
        this.isHighScore = false;
        this.messageTimeout = null;

        this.setupEventListeners();
        this.showStartMenu();
    }

    setupEventListeners() {
        // Game Over dialog buttons
        if (this.elements.playAgainBtn) {
            this.elements.playAgainBtn.addEventListener('click', () => {
                this.onPlayAgain();
            });
        }

        if (this.elements.highScoresBtn) {
            this.elements.highScoresBtn.addEventListener('click', () => {
                this.showHighScores();
            });
        }

        // Start menu buttons
        if (this.elements.startGameBtn) {
            this.elements.startGameBtn.addEventListener('click', () => {
                this.onStartGame();
            });
        }

        if (this.elements.viewHighScoresBtn) {
            this.elements.viewHighScoresBtn.addEventListener('click', () => {
                this.showHighScores();
            });
        }

        // High scores dialog buttons
        if (this.elements.closeHighScoresBtn) {
            this.elements.closeHighScoresBtn.addEventListener('click', () => {
                this.hideHighScores();
            });
        }

        if (this.elements.closeHighScores) {
            this.elements.closeHighScores.addEventListener('click', () => {
                this.hideHighScores();
            });
        }

        // Player name input
        if (this.elements.playerNameInput) {
            this.elements.playerNameInput.addEventListener('keypress', (e) => {
                if (e.key === 'Enter') {
                    this.submitHighScore();
                }
            });
        }

        // Dialog overlay clicks (close dialogs)
        document.addEventListener('click', (e) => {
            if (e.target.classList && e.target.classList.contains('dialog-overlay')) {
                this.hideAllDialogs();
            }
        });

        // Escape key to close dialogs
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                this.hideAllDialogs();
            }
        });
    }

    updateGameState(gameState) {
        this.currentGameState = gameState;

        if (!gameState) return;

        // Update status bar
        this.updateStatusBar(gameState);

        // Handle game state changes
        switch (gameState.game_status) {
            case 'playing':
                this.hideAllDialogs();
                break;
            case 'game_over':
                this.showGameOver(gameState);
                break;
            case 'paused':
                this.showMessage('PAUSED', 'Press P to continue');
                break;
            case 'menu':
                this.showStartMenu();
                break;
        }
    }

    updateStatusBar(gameState) {
        // Update score
        if (this.elements.scoreDisplay && gameState.score !== undefined) {
            this.elements.scoreDisplay.textContent = gameState.score.toLocaleString();
        }

        // Update lives
        if (this.elements.livesDisplay && gameState.player) {
            this.elements.livesDisplay.textContent = gameState.player.lives || 0;
        }

        // Update level
        if (this.elements.levelDisplay && gameState.level !== undefined) {
            this.elements.levelDisplay.textContent = gameState.level;
        }
    }

    updateConnectionStatus(status) {
        if (!this.elements.connectionStatus) return;

        const statusText = this.elements.connectionStatus.querySelector('.status-text');

        // Remove all status classes
        this.elements.connectionStatus.classList.remove('connected', 'connecting', 'disconnected');

        // Add current status class
        this.elements.connectionStatus.classList.add(status);

        // Update text
        if (statusText) {
            switch (status) {
                case 'connected':
                    statusText.textContent = 'Connected';
                    break;
                case 'connecting':
                    statusText.textContent = 'Connecting...';
                    break;
                case 'disconnected':
                    statusText.textContent = 'Disconnected';
                    break;
                default:
                    statusText.textContent = 'Unknown';
            }
        }
    }

    updateFPS(fps) {
        if (this.elements.fpsDisplay) {
            this.elements.fpsDisplay.textContent = Math.round(fps);
        }
    }

    showMessage(title, subtitle = '', duration = 3000) {
        if (!this.elements.gameMessages) return;

        this.elements.gameMessages.innerHTML = `
            <div class="message-title">${title}</div>
            ${subtitle ? `<div class="message-subtitle">${subtitle}</div>` : ''}
        `;

        this.elements.gameMessages.style.display = 'block';

        // Clear previous timeout
        if (this.messageTimeout) {
            clearTimeout(this.messageTimeout);
        }

        // Auto-hide message after duration
        if (duration > 0) {
            this.messageTimeout = setTimeout(() => {
                this.hideMessage();
            }, duration);
        }
    }

    hideMessage() {
        if (this.elements.gameMessages) {
            this.elements.gameMessages.style.display = 'none';
        }

        if (this.messageTimeout) {
            clearTimeout(this.messageTimeout);
            this.messageTimeout = null;
        }
    }

    showStartMenu() {
        this.hideAllDialogs();
        if (this.elements.startMenuDialog) {
            this.elements.startMenuDialog.classList.remove('hidden');
        }
    }

    showGameOver(gameState) {
        if (!this.elements.gameOverDialog) return;

        // Update final score
        if (this.elements.finalScore && gameState.score !== undefined) {
            this.elements.finalScore.textContent = gameState.score.toLocaleString();
        }

        // Check if it's a high score
        this.isHighScore = gameState.is_high_score || false;

        if (this.isHighScore) {
            // Show high score message and name input
            if (this.elements.highScoreMessage) {
                this.elements.highScoreMessage.classList.remove('hidden');
            }
            if (this.elements.nameInputSection) {
                this.elements.nameInputSection.classList.remove('hidden');
                // Focus the input
                if (this.elements.playerNameInput) {
                    setTimeout(() => {
                        this.elements.playerNameInput.focus();
                    }, 100);
                }
            }
        } else {
            // Hide high score elements
            if (this.elements.highScoreMessage) {
                this.elements.highScoreMessage.classList.add('hidden');
            }
            if (this.elements.nameInputSection) {
                this.elements.nameInputSection.classList.add('hidden');
            }
        }

        this.elements.gameOverDialog.classList.remove('hidden');
    }

    showHighScores(highScores = null) {
        if (!this.elements.highScoresDialog) return;

        // Use provided high scores or get from current game state
        const scores = highScores || (this.currentGameState && this.currentGameState.high_scores) || [];

        this.populateHighScores(scores);
        this.elements.highScoresDialog.classList.remove('hidden');
    }

    populateHighScores(scores) {
        if (!this.elements.highScoresContent) return;

        if (scores.length === 0) {
            this.elements.highScoresContent.innerHTML = `
                <div class="no-scores">No high scores yet!</div>
            `;
            return;
        }

        let html = '';
        scores.forEach((score, index) => {
            html += `
                <div class="high-score-entry">
                    <span class="rank-col">${index + 1}</span>
                    <span class="name-col">${score.name || 'Anonymous'}</span>
                    <span class="score-col">${score.score.toLocaleString()}</span>
                    <span class="date-col">${score.date || 'Unknown'}</span>
                </div>
            `;
        });

        this.elements.highScoresContent.innerHTML = html;
    }

    hideHighScores() {
        if (this.elements.highScoresDialog) {
            this.elements.highScoresDialog.classList.add('hidden');
        }
    }

    hideAllDialogs() {
        const dialogs = [
            this.elements.gameOverDialog,
            this.elements.highScoresDialog,
            this.elements.startMenuDialog,
            this.elements.loadingScreen,
        ];

        dialogs.forEach((dialog) => {
            if (dialog) {
                dialog.classList.add('hidden');
            }
        });

        this.hideMessage();
    }

    showLoading(message = 'Loading...') {
        if (this.elements.loadingScreen) {
            const loadingText = this.elements.loadingScreen.querySelector('.loading-text');
            if (loadingText) {
                loadingText.textContent = message;
            }
            this.elements.loadingScreen.classList.remove('hidden');
        }
    }

    hideLoading() {
        if (this.elements.loadingScreen) {
            this.elements.loadingScreen.classList.add('hidden');
        }
    }

    submitHighScore() {
        if (!this.isHighScore || !this.elements.playerNameInput) return;

        const playerName = this.elements.playerNameInput.value.trim() || 'Anonymous';

        // Emit event for high score submission
        const event = new CustomEvent('submitHighScore', {
            detail: {
                name: playerName,
                score: this.currentGameState ? this.currentGameState.score : 0,
            },
        });

        document.dispatchEvent(event);

        // Hide the name input section
        if (this.elements.nameInputSection) {
            this.elements.nameInputSection.classList.add('hidden');
        }
        if (this.elements.highScoreMessage) {
            this.elements.highScoreMessage.textContent = 'High score submitted!';
        }
    }

    onStartGame() {
        const event = new CustomEvent('startGame');
        document.dispatchEvent(event);
        this.hideAllDialogs();
        this.showLoading('Starting game...');
    }

    onPlayAgain() {
        const event = new CustomEvent('playAgain');
        document.dispatchEvent(event);
        this.hideAllDialogs();
        this.showLoading('Restarting game...');
    }

    // Handle game events from server
    onGameEvent(eventData) {
        switch (eventData.event) {
            case 'level_complete':
                this.showMessage(
                    `LEVEL ${eventData.level} COMPLETE!`,
                    `Score: ${eventData.score.toLocaleString()}`,
                    2000
                );
                break;
            case 'player_hit':
                this.showMessage('HIT!', '', 1000);
                break;
            case 'invader_destroyed':
                // Could add score popup or other effects
                break;
            case 'game_over':
                // Handled by updateGameState
                break;
            case 'connected':
                this.hideLoading();
                break;
        }
    }

    // Utility method to show temporary notifications
    showNotification(message, type = 'info', duration = 3000) {
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;
        notification.style.cssText = `
            position: fixed;
            top: 20px;
            right: 20px;
            background: var(--win95-gray);
            border: 2px outset var(--win95-gray);
            padding: 8px 12px;
            font-size: 11px;
            z-index: 2000;
            max-width: 300px;
        `;

        document.body.appendChild(notification);

        setTimeout(() => {
            if (notification.parentNode) {
                notification.parentNode.removeChild(notification);
            }
        }, duration);
    }

    // Method to handle window resize
    onResize() {
        // Could adjust UI layout for different screen sizes
        // Currently handled by CSS media queries
    }

    // Cleanup method
    destroy() {
        if (this.messageTimeout) {
            clearTimeout(this.messageTimeout);
        }
        // Remove event listeners if needed
        // (Most are on elements that will be removed with the page)
    }
}