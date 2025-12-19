"""
Enhanced visual rendering system for prediction overlays.
"""
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
import time
import math
from ..difficulty.config import VisualConfig, BlendMode
from ..core.game_objects import Vector2D, Rectangle


@dataclass
class Color:
    """RGBA color representation."""
    r: int  # 0-255
    g: int  # 0-255
    b: int  # 0-255
    a: float = 1.0  # 0.0-1.0
    
    @classmethod
    def from_hex(cls, hex_color: str, alpha: float = 1.0) -> 'Color':
        """Create color from hex string."""
        hex_color = hex_color.lstrip('#')
        return cls(
            r=int(hex_color[0:2], 16),
            g=int(hex_color[2:4], 16),
            b=int(hex_color[4:6], 16),
            a=alpha
        )
    
    def to_hex(self) -> str:
        """Convert to hex string."""
        return f"#{self.r:02x}{self.g:02x}{self.b:02x}"
    
    def to_rgba_string(self) -> str:
        """Convert to CSS rgba string."""
        return f"rgba({self.r}, {self.g}, {self.b}, {self.a})"
    
    def interpolate(self, other: 'Color', factor: float) -> 'Color':
        """Interpolate between this color and another."""
        factor = max(0.0, min(1.0, factor))
        return Color(
            r=int(self.r + (other.r - self.r) * factor),
            g=int(self.g + (other.g - self.g) * factor),
            b=int(self.b + (other.b - self.b) * factor),
            a=self.a + (other.a - self.a) * factor
        )


@dataclass
class PredictionVisual:
    """Visual representation of a prediction overlay."""
    position: Vector2D
    bounds: Rectangle
    danger_level: float  # 0.0 to 1.0
    color: Color
    opacity: float
    fade_state: float = 1.0  # 0.0 to 1.0 for transitions
    last_update_time: float = 0.0
    is_fading_out: bool = False
    fade_start_time: float = 0.0


class ColorSchemeManager:
    """Manages color schemes and danger level mapping."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self._color_cache: Dict[float, Color] = {}
    
    def get_danger_color(self, danger_level: float) -> Color:
        """Get color for danger level with caching."""
        # Round to reduce cache size
        cache_key = round(danger_level, 2)
        
        if cache_key not in self._color_cache:
            hex_color = self.config.get_danger_color(danger_level)
            self._color_cache[cache_key] = Color.from_hex(hex_color)
        
        return self._color_cache[cache_key]
    
    def create_gradient_colors(self, danger_level: float, smoothness: float) -> List[Color]:
        """Create gradient colors for smooth transitions."""
        base_color = self.get_danger_color(danger_level)
        
        # Create gradient with multiple stops for smoothness
        gradient_colors = []
        steps = max(3, int(smoothness * 10))
        
        for i in range(steps):
            factor = i / (steps - 1)
            # Create fade from transparent to full color
            alpha = factor * base_color.a
            gradient_color = Color(base_color.r, base_color.g, base_color.b, alpha)
            gradient_colors.append(gradient_color)
        
        return gradient_colors
    
    def clear_cache(self):
        """Clear color cache (useful when config changes)."""
        self._color_cache.clear()


class GradientRenderer:
    """Creates smooth gradient generation for danger zones."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.color_manager = ColorSchemeManager(config)
    
    def create_radial_gradient(self, center: Vector2D, radius: float, 
                             danger_level: float) -> Dict:
        """Create radial gradient data for danger zone."""
        base_color = self.color_manager.get_danger_color(danger_level)
        opacity = self.config.calculate_opacity(danger_level)
        
        # Create gradient stops
        gradient_stops = []
        steps = max(3, int(self.config.gradient_smoothness * 8))
        
        for i in range(steps):
            stop_position = i / (steps - 1)
            # Fade from full opacity at center to transparent at edge
            stop_opacity = opacity * (1.0 - stop_position)
            stop_color = Color(base_color.r, base_color.g, base_color.b, stop_opacity)
            
            gradient_stops.append({
                "position": stop_position,
                "color": stop_color.to_rgba_string()
            })
        
        return {
            "type": "radial",
            "center": {"x": center.x, "y": center.y},
            "radius": radius,
            "stops": gradient_stops
        }
    
    def create_linear_gradient(self, start: Vector2D, end: Vector2D, 
                             danger_level: float) -> Dict:
        """Create linear gradient for directional danger zones."""
        base_color = self.color_manager.get_danger_color(danger_level)
        opacity = self.config.calculate_opacity(danger_level)
        
        # Create gradient stops
        gradient_stops = []
        steps = max(3, int(self.config.gradient_smoothness * 6))
        
        for i in range(steps):
            stop_position = i / (steps - 1)
            # Create smooth transition
            stop_opacity = opacity * math.sin(stop_position * math.pi)
            stop_color = Color(base_color.r, base_color.g, base_color.b, stop_opacity)
            
            gradient_stops.append({
                "position": stop_position,
                "color": stop_color.to_rgba_string()
            })
        
        return {
            "type": "linear",
            "start": {"x": start.x, "y": start.y},
            "end": {"x": end.x, "y": end.y},
            "stops": gradient_stops
        }
    
    def render_prediction_visual(self, visual: PredictionVisual) -> Dict:
        """Render a prediction visual with gradient effects."""
        # Apply fade state to opacity
        effective_opacity = visual.opacity * visual.fade_state
        
        # Create radial gradient for the prediction area
        center = Vector2D(
            visual.bounds.x + visual.bounds.width / 2,
            visual.bounds.y + visual.bounds.height / 2
        )
        radius = max(visual.bounds.width, visual.bounds.height) / 2
        
        gradient = self.create_radial_gradient(center, radius, visual.danger_level)
        
        # Apply fade state to all gradient stops
        for stop in gradient["stops"]:
            color = Color.from_hex(stop["color"].split("(")[1].split(")")[0] if "rgba" in stop["color"] else stop["color"])
            color.a *= visual.fade_state
            stop["color"] = color.to_rgba_string()
        
        return {
            "bounds": {
                "x": visual.bounds.x,
                "y": visual.bounds.y,
                "width": visual.bounds.width,
                "height": visual.bounds.height
            },
            "gradient": gradient,
            "danger_level": visual.danger_level,
            "fade_state": visual.fade_state
        }


class BlendingEngine:
    """Intelligently combines overlapping prediction areas."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
    
    def calculate_overlap_area(self, rect1: Rectangle, rect2: Rectangle) -> Optional[Rectangle]:
        """Calculate overlapping area between two rectangles."""
        left = max(rect1.x, rect2.x)
        top = max(rect1.y, rect2.y)
        right = min(rect1.x + rect1.width, rect2.x + rect2.width)
        bottom = min(rect1.y + rect1.height, rect2.y + rect2.height)
        
        if left < right and top < bottom:
            return Rectangle(left, top, right - left, bottom - top)
        return None
    
    def blend_danger_levels(self, level1: float, level2: float) -> float:
        """Blend two danger levels based on configured blend mode."""
        if self.config.blend_mode == BlendMode.ADDITIVE:
            return min(1.0, level1 + level2)
        elif self.config.blend_mode == BlendMode.MULTIPLY:
            return level1 * level2
        elif self.config.blend_mode == BlendMode.MAXIMUM:
            return max(level1, level2)
        elif self.config.blend_mode == BlendMode.AVERAGE:
            return (level1 + level2) / 2.0
        else:
            return max(level1, level2)  # Default to maximum
    
    def blend_colors(self, color1: Color, color2: Color, blend_factor: float = 0.5) -> Color:
        """Blend two colors together."""
        return color1.interpolate(color2, blend_factor)
    
    def process_overlapping_visuals(self, visuals: List[PredictionVisual]) -> List[PredictionVisual]:
        """Process overlapping visuals and create blended results."""
        if len(visuals) <= 1:
            return visuals
        
        # Find overlapping pairs
        processed_visuals = []
        processed_indices = set()
        
        for i, visual1 in enumerate(visuals):
            if i in processed_indices:
                continue
            
            overlapping_visuals = [visual1]
            overlapping_indices = {i}
            
            # Find all visuals that overlap with this one
            for j, visual2 in enumerate(visuals):
                if j <= i or j in processed_indices:
                    continue
                
                if visual1.bounds.intersects(visual2.bounds):
                    overlapping_visuals.append(visual2)
                    overlapping_indices.add(j)
            
            # If we have overlaps, create blended visual
            if len(overlapping_visuals) > 1:
                blended_visual = self._create_blended_visual(overlapping_visuals)
                processed_visuals.append(blended_visual)
                processed_indices.update(overlapping_indices)
            else:
                processed_visuals.append(visual1)
                processed_indices.add(i)
        
        return processed_visuals
    
    def _create_blended_visual(self, visuals: List[PredictionVisual]) -> PredictionVisual:
        """Create a single blended visual from multiple overlapping visuals."""
        # Calculate combined bounds
        min_x = min(v.bounds.x for v in visuals)
        min_y = min(v.bounds.y for v in visuals)
        max_x = max(v.bounds.x + v.bounds.width for v in visuals)
        max_y = max(v.bounds.y + v.bounds.height for v in visuals)
        
        combined_bounds = Rectangle(min_x, min_y, max_x - min_x, max_y - min_y)
        
        # Blend danger levels
        combined_danger = visuals[0].danger_level
        for visual in visuals[1:]:
            combined_danger = self.blend_danger_levels(combined_danger, visual.danger_level)
        
        # Calculate average position
        avg_x = sum(v.position.x for v in visuals) / len(visuals)
        avg_y = sum(v.position.y for v in visuals) / len(visuals)
        
        # Blend colors
        combined_color = visuals[0].color
        for visual in visuals[1:]:
            combined_color = self.blend_colors(combined_color, visual.color)
        
        # Calculate combined opacity
        combined_opacity = min(1.0, sum(v.opacity for v in visuals))
        
        return PredictionVisual(
            position=Vector2D(avg_x, avg_y),
            bounds=combined_bounds,
            danger_level=combined_danger,
            color=combined_color,
            opacity=combined_opacity,
            fade_state=min(v.fade_state for v in visuals),
            last_update_time=max(v.last_update_time for v in visuals)
        )


class TransitionManager:
    """Handles smooth fade-in/fade-out effects."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
    
    def start_fade_out(self, visual: PredictionVisual):
        """Start fade out transition for a visual."""
        visual.is_fading_out = True
        visual.fade_start_time = time.time()
    
    def update_fade_transitions(self, visuals: List[PredictionVisual]) -> List[PredictionVisual]:
        """Update fade transitions for all visuals."""
        current_time = time.time()
        active_visuals = []
        
        for visual in visuals:
            if visual.is_fading_out:
                # Calculate fade progress
                elapsed = current_time - visual.fade_start_time
                fade_progress = elapsed / self.config.fade_duration
                
                if fade_progress >= 1.0:
                    # Fade complete, remove visual
                    continue
                else:
                    # Update fade state with easing
                    visual.fade_state = self._apply_fade_easing(1.0 - fade_progress)
            else:
                # Fade in if needed
                if visual.fade_state < 1.0:
                    elapsed = current_time - visual.last_update_time
                    fade_in_progress = elapsed / (self.config.fade_duration * 0.5)  # Faster fade in
                    visual.fade_state = min(1.0, fade_in_progress)
            
            active_visuals.append(visual)
        
        return active_visuals
    
    def _apply_fade_easing(self, progress: float) -> float:
        """Apply easing function to fade transitions."""
        if self.config.transition_easing == "ease_out":
            return 1 - (1 - progress) ** 3
        elif self.config.transition_easing == "ease_in":
            return progress ** 3
        elif self.config.transition_easing == "ease_in_out":
            if progress < 0.5:
                return 2 * progress ** 3
            else:
                return 1 - 2 * (1 - progress) ** 3
        else:
            return progress  # Linear
    
    def create_smooth_transition(self, old_visual: PredictionVisual, 
                               new_visual: PredictionVisual, progress: float) -> PredictionVisual:
        """Create smooth transition between two visual states."""
        # Interpolate position
        new_pos = Vector2D(
            old_visual.position.x + (new_visual.position.x - old_visual.position.x) * progress,
            old_visual.position.y + (new_visual.position.y - old_visual.position.y) * progress
        )
        
        # Interpolate bounds
        new_bounds = Rectangle(
            old_visual.bounds.x + (new_visual.bounds.x - old_visual.bounds.x) * progress,
            old_visual.bounds.y + (new_visual.bounds.y - old_visual.bounds.y) * progress,
            old_visual.bounds.width + (new_visual.bounds.width - old_visual.bounds.width) * progress,
            old_visual.bounds.height + (new_visual.bounds.height - old_visual.bounds.height) * progress
        )
        
        # Interpolate danger level
        new_danger = old_visual.danger_level + (new_visual.danger_level - old_visual.danger_level) * progress
        
        # Interpolate color
        new_color = old_visual.color.interpolate(new_visual.color, progress)
        
        # Interpolate opacity
        new_opacity = old_visual.opacity + (new_visual.opacity - old_visual.opacity) * progress
        
        return PredictionVisual(
            position=new_pos,
            bounds=new_bounds,
            danger_level=new_danger,
            color=new_color,
            opacity=new_opacity,
            fade_state=new_visual.fade_state,
            last_update_time=time.time()
        )