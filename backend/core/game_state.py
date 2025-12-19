"""
Game state management for Space Invaders.
Enhanced with difficulty scaling and visual feedback systems.
"""
from typing import List, Optional
from .game_objects import Player, Invader, Bullet, HighScore, GameStatus, Vector2D, InvaderType, Rectangle
from .physics import PhysicsEngine
from backend.difficulty.config import ConfigurationLoader
from backend.difficulty.controller import DifficultyController
from backend.visual.feedback import VisualFeedbackSystem
from backend.visual.adaptive import AdaptivePredictionRenderer
import json
import os
from datetime import datetime


class GameState:
    """Manages the overall game state."""
    
    def __init__(self, screen_width: int = 800, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.player: Optional[Player] = None
        self.invaders: List[Invader] = []
        self.bullets: List[Bullet] = []
        self.score = 0
        self.level = 1
        self.game_status = GameStatus.MENU
        self.high_scores: List[HighScore] = []
        self.invader_direction = 1  # 1 for right, -1 for left
        self.invader_drop_distance = 20
        
        # Enhanced systems
        self.physics_engine = PhysicsEngine(screen_width, screen_height)
        self.config_loader = ConfigurationLoader()
        self.difficulty_controller = DifficultyController(self.config_loader)
        self.visual_feedback = VisualFeedbackSystem(self.config_loader.load_visual_config())
        self.adaptive_renderer = AdaptivePredictionRenderer(self.config_loader.load_visual_config())
        
        # Connect systems
        self.physics_engine.set_difficulty_controller(self.difficulty_controller)
        
        # Track previous score for threshold detection
        self.previous_score = 0
        
        self.load_high_scores()
        
    def initialize_game(self):
        """Initialize a new game with difficulty scaling."""
        self.player = Player(Vector2D(self.screen_width // 2 - 16, self.screen_height - 50))
        self.bullets = []
        self.score = 0
        self.previous_score = 0
        self.level = 1
        self.game_status = GameStatus.PLAYING
        
        # Reset difficulty system for new game
        self.difficulty_controller.reset_for_new_game()
        self.visual_feedback.clear_all_effects()
        
        self.create_invader_formation()
    
    def create_invader_formation(self):
        """Create the initial invader formation."""
        self.invaders = []
        start_x = 100
        start_y = 100
        spacing_x = 40
        spacing_y = 35
        
        # Create 5 rows of invaders
        invader_types = [InvaderType.SMALL, InvaderType.SMALL, 
                        InvaderType.MEDIUM, InvaderType.MEDIUM, InvaderType.LARGE]
        
        for row in range(5):
            for col in range(11):  # 11 invaders per row
                x = start_x + col * spacing_x
                y = start_y + row * spacing_y
                invader = Invader(
                    Vector2D(x, y),
                    invader_types[row],
                    row,
                    col
                )
                self.invaders.append(invader)
    
    def update(self, dt: float):
        """Update all game objects with enhanced difficulty scaling."""
        if self.game_status != GameStatus.PLAYING:
            return
        
        # Update difficulty system
        self.difficulty_controller.update(self.score, dt)
        self.physics_engine.update_difficulty_scaling()
        
        # Check for threshold crossings
        if self.score != self.previous_score:
            self._check_difficulty_thresholds()
            self.previous_score = self.score
        
        # Update invaders with formation movement logic
        self.update_invaders(dt)
        
        # Update all game objects through physics engine
        all_objects = []
        if self.player and self.player.active:
            all_objects.append(self.player)
        all_objects.extend([inv for inv in self.invaders if inv.active])
        all_objects.extend([bullet for bullet in self.bullets if bullet.active])
        
        self.physics_engine.update(dt, all_objects)
        
        # Process physics collision results
        self.physics_engine.process_collision_responses(self)
        
        # Update visual feedback systems
        screen_center = Vector2D(self.screen_width // 2, self.screen_height // 2)
        self.visual_feedback.update(dt)
        
        # Update adaptive prediction renderer if we have predictions
        # (This would be connected to the AI prediction system)
        if self.player:
            player_pos = self.player.position
            screen_bounds = Rectangle(0, 0, self.screen_width, self.screen_height)
            difficulty_multiplier = self.difficulty_controller.get_current_speed_multiplier()
            # Note: predictions would come from AI system - placeholder for now
            self.adaptive_renderer.update_threat_level([], player_pos, screen_bounds, difficulty_multiplier)
        
        # Filter out inactive objects
        self.bullets = [bullet for bullet in self.bullets if bullet.active]
        for bullet in self.bullets:
            bullet.update(dt)
        
        # Process collisions
        self.check_collisions()
        
        # Check for game over conditions
        self.check_game_over()
        
        # Check for wave completion
        if not any(invader.active for invader in self.invaders):
            self.next_wave()
    
    def update_invaders(self, dt: float):
        """Update invader movement and shooting."""
        active_invaders = [inv for inv in self.invaders if inv.active]
        if not active_invaders:
            return
        
        # Set invader velocities for formation movement
        for invader in active_invaders:
            invader.velocity.x = 50 * self.invader_direction
        
        # Check if any invader hits screen edge (check future position)
        should_drop = False
        for invader in active_invaders:
            future_x = invader.position.x + invader.velocity.x * dt
            if (future_x <= 0 and self.invader_direction == -1) or \
               (future_x >= self.screen_width - invader.bounds.width and self.invader_direction == 1):
                should_drop = True
                break
        
        # Drop down and reverse direction if needed
        if should_drop:
            self.invader_direction *= -1
            for invader in active_invaders:
                invader.position.y += self.invader_drop_distance
                invader.bounds.y = invader.position.y
                invader.velocity.x = 50 * self.invader_direction
        
        # Random invader shooting
        for invader in active_invaders:
            bullet = invader.shoot()
            if bullet:
                self.bullets.append(bullet)
    
    def process_input(self, command: str):
        """Process player input commands."""
        # Handle menu commands
        if command == "start_game":
            if self.game_status == GameStatus.MENU:
                self.initialize_game()
            return
        elif command == "restart":
            self.initialize_game()
            return
        elif command == "pause":
            if self.game_status == GameStatus.PLAYING:
                self.game_status = GameStatus.PAUSED
            elif self.game_status == GameStatus.PAUSED:
                self.game_status = GameStatus.PLAYING
            return
        
        # Handle gameplay commands only when playing
        if self.game_status != GameStatus.PLAYING or not self.player or not self.player.active:
            return
            
        dt = 1/60  # Assume 60 FPS for input processing
        
        if command == "move_left":
            self.player.move_left(dt, self.screen_width)
        elif command == "move_right":
            self.player.move_right(dt, self.screen_width)
        elif command == "shoot":
            # Check if player already has a bullet active
            player_bullets = [b for b in self.bullets if b.owner.value == "player" and b.active]
            if len(player_bullets) == 0:  # Only allow one bullet at a time
                bullet = self.player.shoot()
                if bullet:
                    self.bullets.append(bullet)
    
    def check_collisions(self):
        """Check for collisions between game objects."""
        if not self.player or not self.player.active:
            return
            
        active_bullets = [b for b in self.bullets if b.active]
        active_invaders = [i for i in self.invaders if i.active]
        
        # Player bullets vs invaders
        for bullet in active_bullets:
            if bullet.owner.value == "player":
                hit_target = False
                for invader in active_invaders:
                    if bullet.bounds.intersects(invader.bounds):
                        # Collision detected
                        self.score += invader.get_points()
                        bullet.destroy()
                        invader.destroy()
                        hit_target = True
                        # Record successful hit for difficulty adaptation
                        self.record_player_hit(True)
                        break
                
                # If bullet goes off screen without hitting, record miss
                if not hit_target and (bullet.position.y < 0 or not bullet.active):
                    self.record_player_hit(False)
        
        # Enemy bullets vs player
        for bullet in active_bullets:
            if bullet.owner.value == "invader":
                if bullet.bounds.intersects(self.player.bounds):
                    bullet.destroy()
                    self.player.take_damage()
                    if self.player.lives <= 0:
                        self.game_status = GameStatus.GAME_OVER
                    break
        
        # Invaders vs player (direct collision)
        for invader in active_invaders:
            if invader.bounds.intersects(self.player.bounds):
                self.player.take_damage()
                invader.destroy()
                if self.player.lives <= 0:
                    self.game_status = GameStatus.GAME_OVER
                break
    
    def check_game_over(self):
        """Check for game over conditions."""
        if not self.player or self.player.lives <= 0:
            self.game_status = GameStatus.GAME_OVER
            return
        
        # Check if invaders reached the bottom
        active_invaders = [i for i in self.invaders if i.active]
        for invader in active_invaders:
            if invader.position.y + invader.bounds.height >= self.screen_height - 100:
                self.game_status = GameStatus.GAME_OVER
                return
    
    def next_wave(self):
        """Start the next wave maintaining current difficulty level."""
        self.level += 1
        self.create_invader_formation()
        
        # Maintain difficulty across waves (don't reset)
        self.difficulty_controller.maintain_difficulty_across_waves()
        
        # Apply current difficulty settings to new invaders
        current_speed = self.difficulty_controller.get_current_speed_multiplier()
        current_attack_freq = self.difficulty_controller.get_current_attack_frequency()
        
        for invader in self.invaders:
            # Apply current difficulty scaling instead of fixed increases
            invader.velocity.x *= current_speed
            invader.shoot_probability = 0.001 * current_attack_freq * 10
    
    def add_high_score(self, name: str) -> bool:
        """Add a new high score if it qualifies."""
        new_score = HighScore(name, self.score, datetime.now().strftime("%Y-%m-%d"))
        
        # Check if it's a high score
        if len(self.high_scores) < 10 or self.score > min(hs.score for hs in self.high_scores):
            self.high_scores.append(new_score)
            self.high_scores.sort(key=lambda x: x.score, reverse=True)
            self.high_scores = self.high_scores[:10]  # Keep top 10
            self.save_high_scores()
            return True
        return False
    
    def is_high_score(self) -> bool:
        """Check if current score qualifies as a high score."""
        return len(self.high_scores) < 10 or self.score > min(hs.score for hs in self.high_scores)
    
    def load_high_scores(self):
        """Load high scores from file."""
        try:
            if os.path.exists("high_scores.json"):
                with open("high_scores.json", "r") as f:
                    data = json.load(f)
                    self.high_scores = [HighScore(**score) for score in data]
        except Exception as e:
            print(f"Error loading high scores: {e}")
            self.high_scores = []
    
    def save_high_scores(self):
        """Save high scores to file."""
        try:
            with open("high_scores.json", "w") as f:
                json.dump([score.to_dict() for score in self.high_scores], f, indent=2)
        except Exception as e:
            print(f"Error saving high scores: {e}")
    
    def _check_difficulty_thresholds(self):
        """Check if difficulty thresholds were crossed and trigger visual feedback."""
        screen_center = Vector2D(self.screen_width // 2, self.screen_height // 2)
        
        # Check if we crossed a score threshold
        old_level = self.difficulty_controller.threshold_manager.get_current_level(self.previous_score)
        new_level = self.difficulty_controller.threshold_manager.get_current_level(self.score)
        
        if new_level > old_level:
            # Difficulty increased
            self.visual_feedback.on_difficulty_increase(new_level, screen_center)
            
        # Check for specific score milestones
        milestones = [100, 500, 1000, 2000, 5000]
        for milestone in milestones:
            if self.previous_score < milestone <= self.score:
                self.visual_feedback.on_threshold_reached(milestone, screen_center)
    
    def record_player_hit(self, hit_target: bool):
        """Record player action for difficulty adaptation."""
        self.difficulty_controller.record_player_action(hit_target)
    
    def get_difficulty_info(self) -> dict:
        """Get current difficulty information for UI display."""
        return self.difficulty_controller.get_difficulty_info()
    
    def get_visual_feedback_data(self) -> dict:
        """Get visual feedback render data."""
        return self.visual_feedback.update(1/60)  # Assume 60 FPS
    
    def get_adaptive_prediction_data(self) -> dict:
        """Get adaptive prediction visualization data."""
        return self.adaptive_renderer.get_threat_visualization_data()
    
    def to_dict(self) -> dict:
        """Convert game state to dictionary for serialization."""
        return {
            "player": self.player.to_dict() if self.player else None,
            "invaders": [inv.to_dict() for inv in self.invaders if inv.active],
            "bullets": [bullet.to_dict() for bullet in self.bullets if bullet.active],
            "score": self.score,
            "level": self.level,
            "game_status": self.game_status.value,
            "high_scores": [score.to_dict() for score in self.high_scores],
            "difficulty_info": self.get_difficulty_info(),
            "visual_feedback": self.get_visual_feedback_data(),
            "adaptive_prediction": self.get_adaptive_prediction_data()
        }