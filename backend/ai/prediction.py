"""
AI prediction system for bullet trajectory analysis and danger heatmap generation.
"""
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import time
import math
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(__file__)))
from core.game_objects import Bullet, Vector2D, ObjectType


@dataclass
class PredictionResult:
    """Minimal prediction result structure expected by visual.adaptive.
    This aligns with AdaptivePredictionRenderer which references
    .position, .danger_level, and .radius.
    """
    position: Vector2D
    danger_level: float  # 0.0 to 1.0
    radius: float        # visualization radius in pixels


@dataclass
class BulletPrediction:
    """Prediction data for a single bullet."""
    bullet_id: str
    current_position: Vector2D
    predicted_positions: List[Vector2D]  # Next 1 second of positions
    confidence: float
    creation_time: float


@dataclass
class HeatmapCell:
    """Single cell in the danger heatmap grid."""
    grid_x: int
    grid_y: int
    danger_level: float  # 0.0 to 1.0
    contributing_bullets: List[str]
    last_update: float


class TrajectoryAnalyzer:
    """Analyzes bullet trajectories and predicts future positions."""
    
    def __init__(self, prediction_time: float = 1.0, time_step: float = 1/60):
        self.prediction_time = prediction_time  # How far ahead to predict (seconds)
        self.time_step = time_step  # Time step for predictions (60 FPS)
        self.bullet_histories: Dict[str, List[Tuple[Vector2D, float]]] = {}
        self.max_history_length = 10  # Keep last 10 positions for velocity calculation
    
    def analyze_bullet(self, bullet: Bullet) -> BulletPrediction:
        """Analyze a single bullet and predict its trajectory."""
        bullet_id = id(bullet)
        current_time = time.time()
        
        # Store bullet position history
        if bullet_id not in self.bullet_histories:
            self.bullet_histories[bullet_id] = []
        
        history = self.bullet_histories[bullet_id]
        history.append((bullet.position, current_time))
        
        # Keep only recent history
        if len(history) > self.max_history_length:
            history.pop(0)
        
        # Calculate velocity (use bullet's velocity if available, otherwise calculate from history)
        velocity = self.calculate_velocity(bullet, history)
        
        # Generate predictions
        predicted_positions = self.predict_positions(bullet.position, velocity)
        
        # Calculate confidence based on velocity consistency
        confidence = self.calculate_confidence(history, velocity)
        
        return BulletPrediction(
            bullet_id=str(bullet_id),
            current_position=bullet.position,
            predicted_positions=predicted_positions,
            confidence=confidence,
            creation_time=current_time
        )
    
    def calculate_velocity(self, bullet: Bullet, history: List[Tuple[Vector2D, float]]) -> Vector2D:
        """Calculate bullet velocity from history or use bullet's velocity."""
        # Use bullet's built-in velocity if available and reliable
        if bullet.velocity and bullet.velocity.magnitude() > 0:
            return bullet.velocity
        
        # Calculate from position history if we have enough data
        if len(history) >= 2:
            recent_pos, recent_time = history[-1]
            prev_pos, prev_time = history[-2]
            
            dt = recent_time - prev_time
            if dt > 0:
                dx = recent_pos.x - prev_pos.x
                dy = recent_pos.y - prev_pos.y
                return Vector2D(dx / dt, dy / dt)
        
        # Default fallback velocity
        return Vector2D(0, 150)  # Assume downward movement
    
    def predict_positions(self, start_pos: Vector2D, velocity: Vector2D) -> List[Vector2D]:
        """Predict future positions using linear extrapolation."""
        predictions = []
        current_pos = Vector2D(start_pos.x, start_pos.y)
        
        steps = int(self.prediction_time / self.time_step)
        
        for step in range(steps):
            # Linear prediction: position = start + velocity * time
            time_offset = step * self.time_step
            predicted_pos = Vector2D(
                start_pos.x + velocity.x * time_offset,
                start_pos.y + velocity.y * time_offset
            )
            predictions.append(predicted_pos)
        
        return predictions
    
    def calculate_confidence(self, history: List[Tuple[Vector2D, float]], 
                           current_velocity: Vector2D) -> float:
        """Calculate confidence in prediction based on velocity consistency."""
        if len(history) < 3:
            return 0.5  # Medium confidence for new bullets
        
        # Calculate velocity variations in recent history
        velocities = []
        for i in range(1, len(history)):
            prev_pos, prev_time = history[i-1]
            curr_pos, curr_time = history[i]
            
            dt = curr_time - prev_time
            if dt > 0:
                vel = Vector2D(
                    (curr_pos.x - prev_pos.x) / dt,
                    (curr_pos.y - prev_pos.y) / dt
                )
                velocities.append(vel)
        
        if not velocities:
            return 0.5
        
        # Calculate velocity consistency (lower variance = higher confidence)
        avg_velocity = Vector2D(
            sum(v.x for v in velocities) / len(velocities),
            sum(v.y for v in velocities) / len(velocities)
        )
        
        variance = sum((v.x - avg_velocity.x)**2 + (v.y - avg_velocity.y)**2 
                      for v in velocities) / len(velocities)
        
        # Convert variance to confidence (0.0 to 1.0)
        # Lower variance = higher confidence
        max_variance = 10000  # Adjust based on expected velocity variations
        confidence = max(0.0, min(1.0, 1.0 - (variance / max_variance)))
        
        return confidence
    
    def cleanup_old_histories(self, active_bullet_ids: List[str]):
        """Remove histories for bullets that are no longer active."""
        current_ids = set(str(bid) for bid in active_bullet_ids)
        stored_ids = set(self.bullet_histories.keys())
        
        for old_id in stored_ids - current_ids:
            del self.bullet_histories[old_id]


class HeatmapGenerator:
    """Generates danger heatmap from bullet predictions."""
    
    def __init__(self, screen_width: int = 800, screen_height: int = 600, 
                 grid_size: int = 20):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.grid_size = grid_size  # Size of each grid cell in pixels
        self.grid_width = (screen_width + grid_size - 1) // grid_size
        self.grid_height = (screen_height + grid_size - 1) // grid_size
        self.heatmap: Dict[Tuple[int, int], HeatmapCell] = {}
        self.decay_rate = 0.95  # How quickly danger levels decay
    
    def generate_heatmap(self, predictions: List[BulletPrediction]) -> Dict[Tuple[int, int], HeatmapCell]:
        """Generate danger heatmap from bullet predictions."""
        current_time = time.time()
        
        # Decay existing danger levels
        self.decay_heatmap()
        
        # Process each bullet prediction
        for prediction in predictions:
            self.add_bullet_to_heatmap(prediction, current_time)
        
        return self.heatmap.copy()
    
    def add_bullet_to_heatmap(self, prediction: BulletPrediction, current_time: float):
        """Add a bullet's predicted path to the heatmap."""
        for i, pos in enumerate(prediction.predicted_positions):
            grid_x, grid_y = self.world_to_grid(pos)
            
            # Skip positions outside the grid
            if not self.is_valid_grid_position(grid_x, grid_y):
                continue
            
            # Calculate danger level based on time and confidence
            time_factor = 1.0 - (i / len(prediction.predicted_positions))  # Closer in time = more dangerous
            danger_contribution = prediction.confidence * time_factor * 0.3  # Max 0.3 per bullet
            
            grid_key = (grid_x, grid_y)
            
            if grid_key not in self.heatmap:
                self.heatmap[grid_key] = HeatmapCell(
                    grid_x=grid_x,
                    grid_y=grid_y,
                    danger_level=0.0,
                    contributing_bullets=[],
                    last_update=current_time
                )
            
            cell = self.heatmap[grid_key]
            
            # Add danger level (cap at 1.0)
            cell.danger_level = min(1.0, cell.danger_level + danger_contribution)
            
            # Track contributing bullets
            if prediction.bullet_id not in cell.contributing_bullets:
                cell.contributing_bullets.append(prediction.bullet_id)
            
            cell.last_update = current_time
    
    def world_to_grid(self, position: Vector2D) -> Tuple[int, int]:
        """Convert world coordinates to grid coordinates."""
        grid_x = int(position.x // self.grid_size)
        grid_y = int(position.y // self.grid_size)
        return grid_x, grid_y
    
    def grid_to_world(self, grid_x: int, grid_y: int) -> Vector2D:
        """Convert grid coordinates to world coordinates (center of cell)."""
        world_x = grid_x * self.grid_size + self.grid_size // 2
        world_y = grid_y * self.grid_size + self.grid_size // 2
        return Vector2D(world_x, world_y)
    
    def is_valid_grid_position(self, grid_x: int, grid_y: int) -> bool:
        """Check if grid position is within bounds."""
        return 0 <= grid_x < self.grid_width and 0 <= grid_y < self.grid_height
    
    def decay_heatmap(self):
        """Decay danger levels over time."""
        current_time = time.time()
        cells_to_remove = []
        
        for grid_key, cell in self.heatmap.items():
            # Apply decay
            cell.danger_level *= self.decay_rate
            
            # Remove cells with very low danger levels
            if cell.danger_level < 0.01:
                cells_to_remove.append(grid_key)
        
        # Remove low-danger cells
        for key in cells_to_remove:
            del self.heatmap[key]
    
    def get_heatmap_data(self) -> List[Dict]:
        """Get heatmap data in a format suitable for frontend rendering."""
        heatmap_data = []
        
        for cell in self.heatmap.values():
            if cell.danger_level > 0.01:  # Only include visible danger levels
                world_pos = self.grid_to_world(cell.grid_x, cell.grid_y)
                heatmap_data.append({
                    "x": world_pos.x,
                    "y": world_pos.y,
                    "danger": cell.danger_level,
                    "size": self.grid_size
                })
        
        return heatmap_data


class PredictionEngine:
    """Main prediction engine that coordinates trajectory analysis and heatmap generation."""
    
    def __init__(self, screen_width: int = 800, screen_height: int = 600):
        self.trajectory_analyzer = TrajectoryAnalyzer()
        self.heatmap_generator = HeatmapGenerator(screen_width, screen_height)
        self.last_update_time = 0.0
        self.update_interval = 1/30  # Update predictions at 30 FPS
    
    def update(self, bullets: List[Bullet]) -> Optional[Dict]:
        """Update predictions and generate heatmap data."""
        current_time = time.time()
        
        # Throttle updates to avoid excessive computation
        if current_time - self.last_update_time < self.update_interval:
            return None
        
        self.last_update_time = current_time
        
        # Filter for enemy bullets only (player bullets are predictable)
        enemy_bullets = [b for b in bullets if b.active and b.owner == ObjectType.INVADER]
        
        if not enemy_bullets:
            # Return empty heatmap if no enemy bullets
            return {"heatmap": [], "predictions": []}
        
        # Generate predictions for each bullet
        predictions = []
        for bullet in enemy_bullets:
            prediction = self.trajectory_analyzer.analyze_bullet(bullet)
            predictions.append(prediction)
        
        # Generate heatmap
        heatmap_cells = self.heatmap_generator.generate_heatmap(predictions)
        heatmap_data = self.heatmap_generator.get_heatmap_data()
        
        # Cleanup old bullet histories
        active_bullet_ids = [str(id(b)) for b in enemy_bullets]
        self.trajectory_analyzer.cleanup_old_histories(active_bullet_ids)
        
        return {
            "heatmap": heatmap_data,
            "predictions": len(predictions),
            "timestamp": current_time
        }