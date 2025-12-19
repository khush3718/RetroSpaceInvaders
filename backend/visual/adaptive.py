"""
Adaptive prediction visualization system that responds to threat levels.
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import time
import math
from backend.difficulty.config import VisualConfig
from backend.ai.prediction import BulletPrediction
from .renderer import PredictionVisual, Color, Vector2D, Rectangle, GradientRenderer, BlendingEngine, TransitionManager


@dataclass
class ThreatLevel:
    """Represents current threat assessment."""
    overall_threat: float  # 0.0 to 1.0
    immediate_danger: float  # 0.0 to 1.0
    prediction_count: int
    max_danger_position: Optional[Vector2D]
    threat_distribution: Dict[str, float]  # Areas of screen with threat levels


@dataclass
class AdaptiveVisualState:
    """State of adaptive visualization system."""
    current_threat_level: ThreatLevel
    visual_intensity_multiplier: float = 1.0
    last_threat_update: float = 0.0
    adaptation_progress: float = 0.0
    is_adapting: bool = False
    max_difficulty_active: bool = False


class ThreatAssessment:
    """Analyzes current game state to determine threat levels."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
    
    def assess_threat_level(self, predictions: List[BulletPrediction], 
                          player_position: Vector2D, screen_bounds: Rectangle) -> ThreatLevel:
        """Assess overall threat level from predictions."""
        if not predictions:
            return ThreatLevel(
                overall_threat=0.0,
                immediate_danger=0.0,
                prediction_count=0,
                max_danger_position=None,
                threat_distribution={}
            )
        
        # Calculate overall threat based on confidence and proximity
        total_threat = sum(pred.confidence for pred in predictions)
        avg_threat = total_threat / len(predictions)
        
        # Calculate immediate danger (threats near player)
        immediate_threats = []
        for pred in predictions:
            distance = self._calculate_distance(player_position, pred.current_position)
            if distance < 100:  # Within immediate danger zone
                immediate_threats.append(pred.confidence)
        
        immediate_danger = max(immediate_threats) if immediate_threats else 0.0
        
        # Find maximum threat position
        max_pred = max(predictions, key=lambda p: p.confidence)
        max_danger_pos = max_pred.current_position
        
        # Calculate threat distribution across screen quadrants
        threat_distribution = self._calculate_threat_distribution(predictions, screen_bounds)
        
        return ThreatLevel(
            overall_threat=min(1.0, avg_threat),
            immediate_danger=immediate_danger,
            prediction_count=len(predictions),
            max_danger_position=max_danger_pos,
            threat_distribution=threat_distribution
        )
    
    def _calculate_distance(self, pos1: Vector2D, pos2: Vector2D) -> float:
        """Calculate distance between two positions."""
        dx = pos1.x - pos2.x
        dy = pos1.y - pos2.y
        return math.sqrt(dx * dx + dy * dy)
    
    def _calculate_threat_distribution(self, predictions: List[BulletPrediction], 
                                     screen_bounds: Rectangle) -> Dict[str, float]:
        """Calculate threat distribution across screen areas."""
        quadrants = {
            "top_left": 0.0,
            "top_right": 0.0,
            "bottom_left": 0.0,
            "bottom_right": 0.0
        }
        
        mid_x = screen_bounds.width / 2
        mid_y = screen_bounds.height / 2
        
        for pred in predictions:
            # Determine quadrant
            if pred.current_position.x < mid_x and pred.current_position.y < mid_y:
                quadrants["top_left"] += pred.confidence
            elif pred.current_position.x >= mid_x and pred.current_position.y < mid_y:
                quadrants["top_right"] += pred.confidence
            elif pred.current_position.x < mid_x and pred.current_position.y >= mid_y:
                quadrants["bottom_left"] += pred.confidence
            else:
                quadrants["bottom_right"] += pred.confidence
        
        # Normalize by prediction count in each quadrant
        for quadrant in quadrants:
            count = sum(1 for pred in predictions 
                       if self._get_quadrant(pred.current_position, mid_x, mid_y) == quadrant)
            if count > 0:
                quadrants[quadrant] /= count
        
        return quadrants
    
    def _get_quadrant(self, position: Vector2D, mid_x: float, mid_y: float) -> str:
        """Get quadrant name for a position."""
        if position.x < mid_x and position.y < mid_y:
            return "top_left"
        elif position.x >= mid_x and position.y < mid_y:
            return "top_right"
        elif position.x < mid_x and position.y >= mid_y:
            return "bottom_left"
        else:
            return "bottom_right"


class AdaptivePredictionRenderer:
    """Renders prediction overlays that adapt to threat levels."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.gradient_renderer = GradientRenderer(config)
        self.blending_engine = BlendingEngine(config)
        self.transition_manager = TransitionManager(config)
        self.threat_assessor = ThreatAssessment(config)
        self.state = AdaptiveVisualState(
            current_threat_level=ThreatLevel(0.0, 0.0, 0, None, {})
        )
    
    def update_threat_level(self, predictions: List[BulletPrediction], 
                          player_position: Vector2D, screen_bounds: Rectangle,
                          difficulty_multiplier: float = 1.0):
        """Update threat assessment and adapt visuals accordingly."""
        # Assess current threat
        new_threat = self.threat_assessor.assess_threat_level(predictions, player_position, screen_bounds)
        
        # Check if we need to adapt visuals
        threat_change = abs(new_threat.overall_threat - self.state.current_threat_level.overall_threat)
        if threat_change > 0.1:  # Significant threat change
            self.state.is_adapting = True
            self.state.adaptation_progress = 0.0
        
        self.state.current_threat_level = new_threat
        self.state.last_threat_update = time.time()
        
        # Calculate adaptive intensity multiplier
        base_intensity = self.config.threat_response_multiplier
        threat_factor = new_threat.overall_threat * difficulty_multiplier
        self.state.visual_intensity_multiplier = self.config.adapt_to_threat_level(
            base_intensity, threat_factor
        )
        
        # Check for maximum difficulty
        self.state.max_difficulty_active = difficulty_multiplier >= 1.4  # Near max difficulty
    
    def create_adaptive_visuals(self, predictions: List[BulletPrediction]) -> List[PredictionVisual]:
        """Create prediction visuals adapted to current threat level."""
        if not predictions:
            return []
        
        adaptive_visuals = []
        
        for pred in predictions:
            # Adapt visual parameters based on threat level
            adapted_visual = self._create_adapted_visual(pred)
            adaptive_visuals.append(adapted_visual)
        
        # Apply blending for overlapping areas
        blended_visuals = self.blending_engine.process_overlapping_visuals(adaptive_visuals)
        
        # Apply transitions
        final_visuals = self.transition_manager.update_fade_transitions(blended_visuals)
        
        return final_visuals
    
    def _create_adapted_visual(self, prediction: BulletPrediction) -> PredictionVisual:
        """Create an adapted visual for a single prediction."""
        # Base danger level from prediction confidence
        base_danger = prediction.confidence
        
        # Adapt danger level based on current threat
        threat_multiplier = 1.0 + (self.state.current_threat_level.overall_threat * 0.5)
        adapted_danger = min(1.0, base_danger * threat_multiplier)
        
        # Adapt visual intensity
        visual_intensity = self.state.visual_intensity_multiplier
        
        # Calculate adapted opacity
        base_opacity = self.config.calculate_opacity(adapted_danger)
        adapted_opacity = min(self.config.max_opacity, base_opacity * visual_intensity)
        
        # Get adapted color
        color = Color.from_hex(self.config.get_danger_color(adapted_danger))
        
        # Apply maximum difficulty visual distinction
        if self.state.max_difficulty_active:
            adapted_opacity *= 1.2  # Increase visibility at max difficulty
            # Add slight color shift for max difficulty
            color = self._apply_max_difficulty_color_shift(color)
        
        # Create bounds for the visual (use a default radius since BulletPrediction doesn't have one)
        radius = 20  # Default radius for prediction visual
        bounds = Rectangle(
            prediction.current_position.x - radius,
            prediction.current_position.y - radius,
            radius * 2,
            radius * 2
        )
        
        return PredictionVisual(
            position=prediction.current_position,
            bounds=bounds,
            danger_level=adapted_danger,
            color=color,
            opacity=adapted_opacity,
            last_update_time=time.time()
        )
    
    def _apply_max_difficulty_color_shift(self, color: Color) -> Color:
        """Apply color shift for maximum difficulty visual distinction."""
        # Increase red component and reduce others slightly for more intense look
        new_r = min(255, int(color.r * 1.1))
        new_g = int(color.g * 0.9)
        new_b = int(color.b * 0.9)
        return Color(new_r, new_g, new_b, color.a)
    
    def render_adaptive_overlays(self, visuals: List[PredictionVisual]) -> List[Dict[str, Any]]:
        """Render adaptive prediction overlays."""
        render_data = []
        
        for visual in visuals:
            # Create gradient for this visual
            gradient_data = self.gradient_renderer.render_prediction_visual(visual)
            
            # Add adaptive information
            gradient_data.update({
                "threat_level": self.state.current_threat_level.overall_threat,
                "visual_intensity": self.state.visual_intensity_multiplier,
                "max_difficulty_active": self.state.max_difficulty_active,
                "is_adapting": self.state.is_adapting
            })
            
            render_data.append(gradient_data)
        
        return render_data
    
    def get_threat_visualization_data(self) -> Dict[str, Any]:
        """Get data for threat level visualization."""
        return {
            "overall_threat": self.state.current_threat_level.overall_threat,
            "immediate_danger": self.state.current_threat_level.immediate_danger,
            "prediction_count": self.state.current_threat_level.prediction_count,
            "threat_distribution": self.state.current_threat_level.threat_distribution,
            "visual_intensity": self.state.visual_intensity_multiplier,
            "max_difficulty_active": self.state.max_difficulty_active
        }
    
    def update_adaptation_progress(self, dt: float):
        """Update adaptation animation progress."""
        if self.state.is_adapting:
            self.state.adaptation_progress += dt / 0.5  # 0.5 second adaptation
            if self.state.adaptation_progress >= 1.0:
                self.state.adaptation_progress = 1.0
                self.state.is_adapting = False


class MaxDifficultyVisualEffects:
    """Special visual effects for maximum difficulty level."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.pulse_phase = 0.0
        self.intensity_boost = 1.3
    
    def update(self, dt: float):
        """Update maximum difficulty effects."""
        self.pulse_phase += dt * 2.0  # 2 Hz pulse
        if self.pulse_phase > 2 * math.pi:
            self.pulse_phase -= 2 * math.pi
    
    def apply_max_difficulty_effects(self, visuals: List[PredictionVisual]) -> List[PredictionVisual]:
        """Apply special effects for maximum difficulty."""
        enhanced_visuals = []
        
        for visual in visuals:
            enhanced_visual = PredictionVisual(
                position=visual.position,
                bounds=visual.bounds,
                danger_level=visual.danger_level,
                color=visual.color,
                opacity=visual.opacity,
                fade_state=visual.fade_state,
                last_update_time=visual.last_update_time
            )
            
            # Apply pulsing effect
            pulse_factor = 1.0 + 0.2 * math.sin(self.pulse_phase)
            enhanced_visual.opacity *= pulse_factor
            
            # Enhance color intensity
            enhanced_visual.color = Color(
                min(255, int(visual.color.r * self.intensity_boost)),
                int(visual.color.g * 0.95),
                int(visual.color.b * 0.95),
                visual.color.a
            )
            
            enhanced_visuals.append(enhanced_visual)
        
        return enhanced_visuals
    
    def get_screen_overlay_effect(self) -> Dict[str, Any]:
        """Get subtle screen overlay effect for maximum difficulty."""
        pulse_alpha = 0.05 + 0.02 * math.sin(self.pulse_phase * 0.5)
        
        return {
            "type": "screen_overlay",
            "color": "rgba(255, 0, 0, {})".format(pulse_alpha),
            "blend_mode": "multiply"
        }