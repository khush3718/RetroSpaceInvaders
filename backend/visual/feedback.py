"""
Visual feedback system for difficulty changes and notifications.
"""
from dataclasses import dataclass
from typing import List, Optional, Dict, Any
import time
from ..difficulty.config import VisualConfig
from .renderer import Color, Vector2D, Rectangle


@dataclass
class DifficultyIndicator:
    """Visual indicator for difficulty changes."""
    position: Vector2D
    level: int
    change_type: str  # "increase", "decrease", "threshold"
    intensity: float
    start_time: float
    duration: float
    fade_progress: float = 0.0
    is_active: bool = True


@dataclass
class ThresholdNotification:
    """Notification for score threshold achievements."""
    message: str
    position: Vector2D
    start_time: float
    duration: float
    color: Color
    fade_progress: float = 0.0
    is_active: bool = True


@dataclass
class HighlightEffect:
    """Non-disruptive highlight effect."""
    target_bounds: Rectangle
    highlight_color: Color
    intensity: float
    pulse_frequency: float
    start_time: float
    duration: float
    is_active: bool = True


class DifficultyChangeIndicator:
    """Creates and manages difficulty change indicators."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.active_indicators: List[DifficultyIndicator] = []
    
    def show_difficulty_increase(self, screen_center: Vector2D, new_level: int):
        """Show visual indicator for difficulty increase."""
        indicator = DifficultyIndicator(
            position=Vector2D(screen_center.x, screen_center.y - 50),
            level=new_level,
            change_type="increase",
            intensity=self.config.highlight_intensity,
            start_time=time.time(),
            duration=self.config.difficulty_indicator_duration
        )
        self.active_indicators.append(indicator)
    
    def show_threshold_reached(self, screen_center: Vector2D, threshold_score: int):
        """Show visual indicator for threshold achievement."""
        indicator = DifficultyIndicator(
            position=Vector2D(screen_center.x, screen_center.y - 30),
            level=0,  # Not level-specific
            change_type="threshold",
            intensity=self.config.highlight_intensity * 1.2,
            start_time=time.time(),
            duration=self.config.difficulty_indicator_duration * 0.8
        )
        self.active_indicators.append(indicator)
    
    def update(self, dt: float) -> List[Dict[str, Any]]:
        """Update all indicators and return render data."""
        current_time = time.time()
        active_indicators = []
        render_data = []
        
        for indicator in self.active_indicators:
            elapsed = current_time - indicator.start_time
            
            if elapsed >= indicator.duration:
                indicator.is_active = False
                continue
            
            # Calculate fade progress
            indicator.fade_progress = elapsed / indicator.duration
            
            # Create render data
            render_info = self._create_indicator_render_data(indicator)
            render_data.append(render_info)
            
            active_indicators.append(indicator)
        
        self.active_indicators = active_indicators
        return render_data
    
    def _create_indicator_render_data(self, indicator: DifficultyIndicator) -> Dict[str, Any]:
        """Create render data for an indicator."""
        # Calculate alpha based on fade progress (fade out at end)
        alpha = 1.0 - (indicator.fade_progress ** 2)
        
        # Calculate scale effect (slight grow then shrink)
        scale = 1.0 + (0.2 * (1.0 - abs(indicator.fade_progress - 0.5) * 2))
        
        return {
            "type": "difficulty_indicator",
            "position": {"x": indicator.position.x, "y": indicator.position.y},
            "level": indicator.level,
            "change_type": indicator.change_type,
            "alpha": alpha,
            "scale": scale,
            "intensity": indicator.intensity,
            "fade_progress": indicator.fade_progress
        }


class ThresholdNotificationSystem:
    """Manages threshold achievement notifications."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.active_notifications: List[ThresholdNotification] = []
    
    def show_threshold_notification(self, message: str, position: Vector2D):
        """Show a threshold achievement notification."""
        notification = ThresholdNotification(
            message=message,
            position=position,
            start_time=time.time(),
            duration=self.config.threshold_notification_duration,
            color=Color.from_hex(self.config.color_scheme["medium_danger"], 0.9)
        )
        self.active_notifications.append(notification)
    
    def show_score_milestone(self, score: int, screen_center: Vector2D):
        """Show notification for score milestone."""
        message = f"Score: {score}!"
        position = Vector2D(screen_center.x, screen_center.y + 40)
        self.show_threshold_notification(message, position)
    
    def show_difficulty_level_up(self, level: int, screen_center: Vector2D):
        """Show notification for difficulty level increase."""
        message = f"Difficulty Level {level}"
        position = Vector2D(screen_center.x, screen_center.y + 60)
        self.show_threshold_notification(message, position)
    
    def update(self, dt: float) -> List[Dict[str, Any]]:
        """Update all notifications and return render data."""
        current_time = time.time()
        active_notifications = []
        render_data = []
        
        for notification in self.active_notifications:
            elapsed = current_time - notification.start_time
            
            if elapsed >= notification.duration:
                notification.is_active = False
                continue
            
            # Calculate fade progress
            notification.fade_progress = elapsed / notification.duration
            
            # Create render data
            render_info = self._create_notification_render_data(notification)
            render_data.append(render_info)
            
            active_notifications.append(notification)
        
        self.active_notifications = active_notifications
        return render_data
    
    def _create_notification_render_data(self, notification: ThresholdNotification) -> Dict[str, Any]:
        """Create render data for a notification."""
        # Fade in quickly, then fade out slowly
        if notification.fade_progress < 0.2:
            alpha = notification.fade_progress / 0.2
        else:
            alpha = 1.0 - ((notification.fade_progress - 0.2) / 0.8) ** 2
        
        # Slight upward movement
        y_offset = -20 * notification.fade_progress
        
        return {
            "type": "threshold_notification",
            "message": notification.message,
            "position": {
                "x": notification.position.x,
                "y": notification.position.y + y_offset
            },
            "color": notification.color.to_rgba_string(),
            "alpha": alpha,
            "fade_progress": notification.fade_progress
        }


class NonDisruptiveHighlight:
    """Creates non-disruptive highlight effects."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.active_highlights: List[HighlightEffect] = []
    
    def highlight_game_object(self, bounds: Rectangle, highlight_type: str = "default"):
        """Add highlight effect to a game object."""
        color_map = {
            "default": self.config.color_scheme["medium_danger"],
            "danger": self.config.color_scheme["high_danger"],
            "success": self.config.color_scheme["low_danger"]
        }
        
        color_hex = color_map.get(highlight_type, color_map["default"])
        highlight_color = Color.from_hex(color_hex, self.config.highlight_intensity)
        
        highlight = HighlightEffect(
            target_bounds=bounds,
            highlight_color=highlight_color,
            intensity=self.config.highlight_intensity,
            pulse_frequency=2.0,  # 2 Hz pulse
            start_time=time.time(),
            duration=1.0  # 1 second highlight
        )
        self.active_highlights.append(highlight)
    
    def highlight_ui_element(self, bounds: Rectangle, duration: float = 0.5):
        """Highlight UI element without disrupting gameplay."""
        highlight_color = Color.from_hex(
            self.config.color_scheme["low_danger"], 
            self.config.highlight_intensity * 0.7
        )
        
        highlight = HighlightEffect(
            target_bounds=bounds,
            highlight_color=highlight_color,
            intensity=self.config.highlight_intensity * 0.7,
            pulse_frequency=3.0,  # Faster pulse for UI
            start_time=time.time(),
            duration=duration
        )
        self.active_highlights.append(highlight)
    
    def update(self, dt: float) -> List[Dict[str, Any]]:
        """Update all highlights and return render data."""
        current_time = time.time()
        active_highlights = []
        render_data = []
        
        for highlight in self.active_highlights:
            elapsed = current_time - highlight.start_time
            
            if elapsed >= highlight.duration:
                highlight.is_active = False
                continue
            
            # Create render data with pulsing effect
            render_info = self._create_highlight_render_data(highlight, elapsed)
            render_data.append(render_info)
            
            active_highlights.append(highlight)
        
        self.active_highlights = active_highlights
        return render_data
    
    def _create_highlight_render_data(self, highlight: HighlightEffect, elapsed: float) -> Dict[str, Any]:
        """Create render data for a highlight effect."""
        # Calculate pulsing alpha
        pulse_phase = elapsed * highlight.pulse_frequency * 2 * 3.14159
        pulse_factor = (1.0 + math.sin(pulse_phase)) / 2.0
        alpha = highlight.highlight_color.a * pulse_factor
        
        # Fade out towards end
        fade_factor = 1.0 - (elapsed / highlight.duration) ** 2
        alpha *= fade_factor
        
        return {
            "type": "highlight_effect",
            "bounds": {
                "x": highlight.target_bounds.x,
                "y": highlight.target_bounds.y,
                "width": highlight.target_bounds.width,
                "height": highlight.target_bounds.height
            },
            "color": Color(
                highlight.highlight_color.r,
                highlight.highlight_color.g,
                highlight.highlight_color.b,
                alpha
            ).to_rgba_string(),
            "intensity": highlight.intensity,
            "pulse_factor": pulse_factor
        }


class VisualFeedbackSystem:
    """Coordinates all visual feedback components."""
    
    def __init__(self, config: VisualConfig):
        self.config = config
        self.difficulty_indicator = DifficultyChangeIndicator(config)
        self.notification_system = ThresholdNotificationSystem(config)
        self.highlight_system = NonDisruptiveHighlight(config)
    
    def on_difficulty_increase(self, new_level: int, screen_center: Vector2D):
        """Handle difficulty increase event."""
        self.difficulty_indicator.show_difficulty_increase(screen_center, new_level)
        self.notification_system.show_difficulty_level_up(new_level, screen_center)
    
    def on_threshold_reached(self, score: int, screen_center: Vector2D):
        """Handle score threshold reached event."""
        self.difficulty_indicator.show_threshold_reached(screen_center, score)
        self.notification_system.show_score_milestone(score, screen_center)
    
    def highlight_object(self, bounds: Rectangle, highlight_type: str = "default"):
        """Add highlight to game object."""
        self.highlight_system.highlight_game_object(bounds, highlight_type)
    
    def update(self, dt: float) -> Dict[str, List[Dict[str, Any]]]:
        """Update all feedback systems and return render data."""
        return {
            "difficulty_indicators": self.difficulty_indicator.update(dt),
            "notifications": self.notification_system.update(dt),
            "highlights": self.highlight_system.update(dt)
        }
    
    def clear_all_effects(self):
        """Clear all active visual effects."""
        self.difficulty_indicator.active_indicators.clear()
        self.notification_system.active_notifications.clear()
        self.highlight_system.active_highlights.clear()


import math  # Add missing import