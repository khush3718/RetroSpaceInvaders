/**
 * Sprite rendering system for retro Space Invaders game
 */

class SpriteRenderer {
    constructor(canvas, heatmapCanvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.heatmapCanvas = heatmapCanvas;
        this.heatmapCtx = heatmapCanvas.getContext('2d');
        
        // Disable image smoothing for pixelated look
        this.ctx.imageSmoothingEnabled = false;
        this.heatmapCtx.imageSmoothingEnabled = false;
        
        // Sprite definitions using pixel art patterns
        this.sprites = {};
        this.animationFrame = 0;
        this.lastAnimationTime = 0;
        
        this.initializeSprites();
    }
    
    initializeSprites() {
        // Create pixel art sprites
        this.createPlayerSprite();
        this.createInvaderSprites();
        this.createBulletSprite();
        this.createExplosionSprites();
    }
    
    createPlayerSprite() {
        const canvas = document.createElement('canvas');
        canvas.width = 32;
        canvas.height = 24;
        const ctx = canvas.getContext('2d');
        ctx.imageSmoothingEnabled = false;
        
        // Player ship pixel pattern (classic Space Invaders style)
        const pattern = [
            '                                ',
            '                                ',
            '                                ',
            '                                ',
            '                                ',
            '                                ',
            '                                ',
            '                                ',
            '               ##               ',
            '              ####              ',
            '              ####              ',
            '             ######             ',
            '            ########            ',
            '           ##########           ',
            '          ############          ',
            '          ##############        ',
            '         ################       ',
            '        ##################      ',
            '       ####################     ',
            '      ######################    ',
            '     ########################   ',
            '    ##########################  ',
            '   ############################',
            '  ##############################'
        ];
        
        this.drawPixelPattern(ctx, pattern, '#00FF00', 1);
        this.sprites.player = canvas;
    }
    
    createInvaderSprites() {
        // Small invader (30 points)
        this.sprites.small = this.createInvaderSprite([
            '      ####      ',
            '    ########    ',
            '   ##########   ',
            '  ############  ',
            '  ##  ####  ##  ',
            '  ############  ',
            '    ##  ##      ',
            '   ##    ##     '
        ], '#FF00FF', 16, 8);
        
        // Medium invader (20 points)
        this.sprites.medium = this.createInvaderSprite([
            '    ########    ',
            '  ############  ',
            ' ############## ',
            '################',
            '##  ########  ##',
            '################',
            '  ##        ##  ',
            ' ##          ## '
        ], '#00FFFF', 16, 8);
        
        // Large invader (10 points)
        this.sprites.large = this.createInvaderSprite([
            '  ############  ',
            ' ############## ',
            '################',
            '################',
            '################',
            '  ############  ',
            '    ########    ',
            '   ##      ##   '
        ], '#FFFF00', 16, 8);
    }
    
    createInvaderSprite(pattern, color, width, height) {
        const canvas = document.createElement('canvas');
        canvas.width = width;
        canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.imageSmoothingEnabled = false;
        
        this.drawPixelPattern(ctx, pattern, color, 1);
        return canvas;
    }
    
    createBulletSprite() {
        const canvas = document.createElement('canvas');
        canvas.width = 4;
        canvas.height = 8;
        const ctx = canvas.getContext('2d');
        ctx.imageSmoothingEnabled = false;
        
        const pattern = [
            '####',
            '####',
            '####',
            '####',
            '####',
            '####',
            '####',
            '####'
        ];
        
        this.drawPixelPattern(ctx, pattern, '#FFFFFF', 1);
        this.sprites.bullet = canvas;
    }
    
    createExplosionSprites() {
        // Create multiple explosion frames for animation
        this.sprites.explosion = [];
        
        const explosionPatterns = [
            // Frame 1
            [
                '    ##    ',
                '   ####   ',
                '  ######  ',
                ' ######## ',
                '##########',
                ' ######## ',
                '  ######  ',
                '   ####   ',
                '    ##    '
            ],
            // Frame 2
            [
                '  #    #  ',
                ' ### ### ',
                '## #### ##',
                '# ###### #',
                '##########',
                '# ###### #',
                '## #### ##',
                ' ### ### ',
                '  #    #  '
            ],
            // Frame 3
            [
                ' #  ##  # ',
                '  #    #  ',
                '# #    # #',
                '  ######  ',
                '##  ##  ##',
                '  ######  ',
                '# #    # #',
                '  #    #  ',
                ' #  ##  # '
            ]
        ];
        
        explosionPatterns.forEach(pattern => {
            const canvas = document.createElement('canvas');
            canvas.width = 10;
            canvas.height = 9;
            const ctx = canvas.getContext('2d');
            ctx.imageSmoothingEnabled = false;
            
            this.drawPixelPattern(ctx, pattern, '#FF4444', 1);
            this.sprites.explosion.push(canvas);
        });
    }
    
    drawPixelPattern(ctx, pattern, color, scale = 1) {
        ctx.fillStyle = color;
        
        for (let y = 0; y < pattern.length; y++) {
            for (let x = 0; x < pattern[y].length; x++) {
                if (pattern[y][x] === '#') {
                    ctx.fillRect(x * scale, y * scale, scale, scale);
                }
            }
        }
    }
    
    clear() {
        // Clear main canvas
        this.ctx.fillStyle = '#000000';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Clear heatmap canvas
        this.heatmapCtx.clearRect(0, 0, this.heatmapCanvas.width, this.heatmapCanvas.height);
    }
    
    renderGameState(gameState) {
        this.clear();
        
        if (!gameState) return;
        
        // Render enhanced prediction overlays first (behind game objects)
        if (gameState.adaptive_prediction) {
            this.renderAdaptivePredictions(gameState.adaptive_prediction);
        }
        
        // Render visual feedback effects (behind game objects)
        if (gameState.visual_feedback) {
            this.renderVisualFeedback(gameState.visual_feedback);
        }
        
        // Render player
        if (gameState.player && gameState.player.active) {
            this.renderPlayer(gameState.player);
        }
        
        // Render invaders
        if (gameState.invaders) {
            gameState.invaders.forEach(invader => {
                if (invader.active) {
                    this.renderInvader(invader);
                }
            });
        }
        
        // Render bullets
        if (gameState.bullets) {
            gameState.bullets.forEach(bullet => {
                if (bullet.active) {
                    this.renderBullet(bullet);
                }
            });
        }
        
        // Render difficulty indicators and notifications (on top)
        if (gameState.visual_feedback) {
            this.renderDifficultyIndicators(gameState.visual_feedback);
        }
        
        // Update animation frame
        this.updateAnimation();
    }
    
    renderPlayer(player) {
        if (this.sprites.player) {
            this.ctx.drawImage(
                this.sprites.player,
                Math.floor(player.position.x),
                Math.floor(player.position.y)
            );
        }
    }
    
    renderInvader(invader) {
        let sprite = null;
        
        switch (invader.invader_type) {
            case 'small':
                sprite = this.sprites.small;
                break;
            case 'medium':
                sprite = this.sprites.medium;
                break;
            case 'large':
                sprite = this.sprites.large;
                break;
        }
        
        if (sprite) {
            // Add slight animation by offsetting based on animation frame
            const animOffset = Math.floor(this.animationFrame / 30) % 2;
            this.ctx.drawImage(
                sprite,
                Math.floor(invader.position.x) + animOffset,
                Math.floor(invader.position.y)
            );
        }
    }
    
    renderBullet(bullet) {
        if (this.sprites.bullet) {
            // Different colors for player vs enemy bullets
            if (bullet.owner === 'player') {
                this.ctx.fillStyle = '#00FF00';  // Green for player bullets
            } else {
                this.ctx.fillStyle = '#FF0000';  // Red for enemy bullets
            }
            
            this.ctx.fillRect(
                Math.floor(bullet.position.x),
                Math.floor(bullet.position.y),
                4,
                8
            );
        }
    }
    
    renderHeatmap(heatmapData) {
        if (!heatmapData || !heatmapData.heatmap) return;
        
        // Clear heatmap canvas
        this.heatmapCtx.clearRect(0, 0, this.heatmapCanvas.width, this.heatmapCanvas.height);
        
        // Render each heatmap cell
        heatmapData.heatmap.forEach(cell => {
            const alpha = Math.min(cell.danger * 0.6, 0.6); // Max 60% opacity
            
            // Color gradient from yellow (low danger) to red (high danger)
            let color;
            if (cell.danger < 0.3) {
                color = `rgba(255, 255, 0, ${alpha})`;  // Yellow
            } else if (cell.danger < 0.6) {
                color = `rgba(255, 165, 0, ${alpha})`;  // Orange
            } else {
                color = `rgba(255, 0, 0, ${alpha})`;    // Red
            }
            
            this.heatmapCtx.fillStyle = color;
            this.heatmapCtx.fillRect(
                Math.floor(cell.x - cell.size / 2),
                Math.floor(cell.y - cell.size / 2),
                cell.size,
                cell.size
            );
        });
    }
    
    renderExplosion(x, y, frame = 0) {
        const explosionSprites = this.sprites.explosion;
        if (explosionSprites && explosionSprites.length > 0) {
            const spriteIndex = Math.min(frame, explosionSprites.length - 1);
            this.ctx.drawImage(
                explosionSprites[spriteIndex],
                Math.floor(x - 5),  // Center the explosion
                Math.floor(y - 4)
            );
        }
    }
    
    renderUI(score, lives, level) {
        // UI is handled by HTML/CSS, but we can add canvas-based UI elements here if needed
        
        // Render lives as small player sprites in the corner
        for (let i = 0; i < lives; i++) {
            if (this.sprites.player) {
                this.ctx.save();
                this.ctx.scale(0.5, 0.5);  // Make them smaller
                this.ctx.drawImage(
                    this.sprites.player,
                    10 + i * 20,
                    10
                );
                this.ctx.restore();
            }
        }
    }
    
    updateAnimation() {
        this.animationFrame++;
        if (this.animationFrame > 3600) {  // Reset to prevent overflow
            this.animationFrame = 0;
        }
    }
    
    // Utility method to create text sprites for retro look
    renderPixelText(text, x, y, color = '#FFFFFF', scale = 1) {
        this.ctx.fillStyle = color;
        this.ctx.font = `${8 * scale}px monospace`;
        this.ctx.fillText(text, x, y);
    }
    
    // Method to render game over screen
    renderGameOver(finalScore) {
        // Semi-transparent overlay
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.8)';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Game Over text
        this.ctx.fillStyle = '#FF0000';
        this.ctx.font = '32px monospace';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('GAME OVER', this.canvas.width / 2, this.canvas.height / 2 - 40);
        
        // Final score
        this.ctx.fillStyle = '#FFFFFF';
        this.ctx.font = '16px monospace';
        this.ctx.fillText(`Final Score: ${finalScore}`, this.canvas.width / 2, this.canvas.height / 2);
        
        // Reset text alignment
        this.ctx.textAlign = 'left';
    }
    
    // Method to render pause screen
    renderPaused() {
        // Semi-transparent overlay
        this.ctx.fillStyle = 'rgba(0, 0, 0, 0.6)';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
        
        // Paused text
        this.ctx.fillStyle = '#FFFF00';
        this.ctx.font = '24px monospace';
        this.ctx.textAlign = 'center';
        this.ctx.fillText('PAUSED', this.canvas.width / 2, this.canvas.height / 2);
        
        // Reset text alignment
        this.ctx.textAlign = 'left';
    }
    
    // Enhanced visual rendering methods
    renderAdaptivePredictions(predictionData) {
        if (!predictionData || predictionData.prediction_count === 0) return;
        
        // Create gradient overlay based on threat level
        const threatLevel = predictionData.overall_threat || 0;
        const visualIntensity = predictionData.visual_intensity || 1.0;
        
        if (threatLevel > 0.1) {
            // Create subtle screen overlay for high threat
            const alpha = Math.min(0.1, threatLevel * visualIntensity * 0.05);
            this.heatmapCtx.fillStyle = `rgba(255, 0, 0, ${alpha})`;
            this.heatmapCtx.fillRect(0, 0, this.heatmapCanvas.width, this.heatmapCanvas.height);
        }
        
        // Render threat distribution visualization
        if (predictionData.threat_distribution) {
            this.renderThreatDistribution(predictionData.threat_distribution);
        }
        
        // Add pulsing effect for maximum difficulty
        if (predictionData.max_difficulty_active) {
            this.renderMaxDifficultyEffect();
        }
    }
    
    renderThreatDistribution(distribution) {
        const quadrantWidth = this.heatmapCanvas.width / 2;
        const quadrantHeight = this.heatmapCanvas.height / 2;
        
        // Render subtle threat indicators in each quadrant
        const quadrants = [
            { name: 'top_left', x: 0, y: 0 },
            { name: 'top_right', x: quadrantWidth, y: 0 },
            { name: 'bottom_left', x: 0, y: quadrantHeight },
            { name: 'bottom_right', x: quadrantWidth, y: quadrantHeight }
        ];
        
        quadrants.forEach(quad => {
            const threat = distribution[quad.name] || 0;
            if (threat > 0.2) {
                const alpha = Math.min(0.15, threat * 0.1);
                this.heatmapCtx.fillStyle = `rgba(255, 165, 0, ${alpha})`;
                this.heatmapCtx.fillRect(quad.x, quad.y, quadrantWidth, quadrantHeight);
            }
        });
    }
    
    renderMaxDifficultyEffect() {
        const time = Date.now() * 0.002;
        const pulse = (Math.sin(time) + 1) * 0.5;
        const alpha = 0.02 + pulse * 0.03;
        
        this.heatmapCtx.fillStyle = `rgba(255, 0, 0, ${alpha})`;
        this.heatmapCtx.fillRect(0, 0, this.heatmapCanvas.width, this.heatmapCanvas.height);
    }
    
    renderVisualFeedback(feedbackData) {
        // Render highlight effects
        if (feedbackData.highlights) {
            feedbackData.highlights.forEach(highlight => {
                this.renderHighlightEffect(highlight);
            });
        }
    }
    
    renderHighlightEffect(highlight) {
        if (!highlight.bounds) return;
        
        const { x, y, width, height } = highlight.bounds;
        
        // Parse color from rgba string
        const colorMatch = highlight.color.match(/rgba?\(([^)]+)\)/);
        if (colorMatch) {
            this.heatmapCtx.strokeStyle = highlight.color;
            this.heatmapCtx.lineWidth = 2;
            this.heatmapCtx.strokeRect(x, y, width, height);
            
            // Add subtle fill
            const fillColor = highlight.color.replace(/[\d.]+\)$/, '0.1)');
            this.heatmapCtx.fillStyle = fillColor;
            this.heatmapCtx.fillRect(x, y, width, height);
        }
    }
    
    renderDifficultyIndicators(feedbackData) {
        // Render difficulty level indicators
        if (feedbackData.difficulty_indicators) {
            feedbackData.difficulty_indicators.forEach(indicator => {
                this.renderDifficultyIndicator(indicator);
            });
        }
        
        // Render threshold notifications
        if (feedbackData.notifications) {
            feedbackData.notifications.forEach(notification => {
                this.renderThresholdNotification(notification);
            });
        }
    }
    
    renderDifficultyIndicator(indicator) {
        if (!indicator.position) return;
        
        const { x, y } = indicator.position;
        const alpha = indicator.alpha || 1.0;
        const scale = indicator.scale || 1.0;
        
        this.ctx.save();
        this.ctx.globalAlpha = alpha;
        this.ctx.translate(x, y);
        this.ctx.scale(scale, scale);
        
        // Render based on indicator type
        if (indicator.change_type === 'increase') {
            this.ctx.fillStyle = '#FFD700';
            this.ctx.font = '16px monospace';
            this.ctx.textAlign = 'center';
            this.ctx.fillText(`LEVEL ${indicator.level}`, 0, 0);
            
            // Add upward arrow
            this.ctx.fillStyle = '#00FF00';
            this.ctx.beginPath();
            this.ctx.moveTo(-8, 10);
            this.ctx.lineTo(0, 2);
            this.ctx.lineTo(8, 10);
            this.ctx.fill();
        } else if (indicator.change_type === 'threshold') {
            this.ctx.fillStyle = '#FF6600';
            this.ctx.font = '14px monospace';
            this.ctx.textAlign = 'center';
            this.ctx.fillText('THRESHOLD!', 0, 0);
        }
        
        this.ctx.restore();
    }
    
    renderThresholdNotification(notification) {
        if (!notification.position || !notification.message) return;
        
        const { x, y } = notification.position;
        const alpha = notification.alpha || 1.0;
        
        this.ctx.save();
        this.ctx.globalAlpha = alpha;
        this.ctx.fillStyle = notification.color || '#FFFF00';
        this.ctx.font = '18px monospace';
        this.ctx.textAlign = 'center';
        this.ctx.fillText(notification.message, x, y);
        this.ctx.restore();
    }
    
    // Enhanced prediction overlay rendering with smooth gradients
    renderPredictionOverlay(predictions) {
        if (!predictions || predictions.length === 0) return;
        
        predictions.forEach(pred => {
            this.renderSmoothPredictionGradient(pred);
        });
    }
    
    renderSmoothPredictionGradient(prediction) {
        if (!prediction.gradient || !prediction.bounds) return;
        
        const { x, y, width, height } = prediction.bounds;
        const gradient = prediction.gradient;
        
        if (gradient.type === 'radial') {
            const centerX = gradient.center.x;
            const centerY = gradient.center.y;
            const radius = gradient.radius;
            
            const radialGradient = this.heatmapCtx.createRadialGradient(
                centerX, centerY, 0,
                centerX, centerY, radius
            );
            
            gradient.stops.forEach(stop => {
                radialGradient.addColorStop(stop.position, stop.color);
            });
            
            this.heatmapCtx.fillStyle = radialGradient;
            this.heatmapCtx.fillRect(x, y, width, height);
        }
    }
}