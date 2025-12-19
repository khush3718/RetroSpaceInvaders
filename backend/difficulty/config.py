"""
Configuration data models for difficulty scaling and visual enhancements.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum
import json
import os


class ScalingCurve(Enum):
    """Types of difficulty scaling curves."""
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    LOGARITHMIC = "logarithmic"


class BlendMode(Enum):
    """Visual blending modes for overlapping prediction areas."""
    ADDITIVE = "additive"
    MULTIPLY = "multiply"
    MAXIMUM = "maximum"
    AVERAGE = "average"


@dataclass
class DifficultyConfig:
    """Configuration for difficulty progression parameters."""
    
    # Attack frequency settings
    initial_attack_frequency: float = 0.3  # Attacks per second at start
    max_attack_frequency: float = 2.0      # Maximum attacks per second
    attack_frequency_increment: float = 0.1  # Increase per threshold
    
    # Speed scaling settings
    initial_speed_multiplier: float = 0.6  # Starting speed (60% of original)
    max_speed_multiplier: float = 1.5      # Maximum speed (150% of original)
    speed_increment: float = 0.05          # Speed increase per threshold
    
    # Score thresholds for difficulty increases
    score_thresholds: List[int] = field(default_factory=lambda: [100, 300, 600, 1000, 1500, 2200, 3000])
    
    # Scaling behavior
    scaling_curve: ScalingCurve = ScalingCurve.LINEAR
    smooth_transition_duration: float = 2.0  # Seconds for smooth transitions
    max_change_rate_per_second: float = 0.2  # Maximum parameter change rate
    
    # Performance-based adaptive scaling
    consecutive_hits_threshold: int = 5      # Hits needed for skill detection
    adaptive_scaling_factor: float = 1.1     # Multiplier for adaptive increases
    performance_window_size: int = 10        # Number of recent actions to consider
    
    def validate(self) -> bool:
        """Validate configuration parameters are within acceptable ranges."""
        if not (0.1 <= self.initial_attack_frequency <= 5.0):
            return False
        if not (0.1 <= self.max_attack_frequency <= 10.0):
            return False
        if self.initial_attack_frequency >= self.max_attack_frequency:
            return False
        if not (0.1 <= self.initial_speed_multiplier <= 3.0):
            return False
        if not (0.1 <= self.max_speed_multiplier <= 5.0):
            return False
        if self.initial_speed_multiplier >= self.max_speed_multiplier:
            return False
        if not all(threshold > 0 for threshold in self.score_thresholds):
            return False
        if self.score_thresholds != sorted(self.score_thresholds):
            return False
        if not (0.1 <= self.smooth_transition_duration <= 10.0):
            return False
        if not (0.01 <= self.max_change_rate_per_second <= 2.0):
            return False
        return True
    
    def get_threshold_level(self, score: int) -> int:
        """Get the current difficulty level based on score."""
        level = 0
        for threshold in self.score_thresholds:
            if score >= threshold:
                level += 1
            else:
                break
        return level
    
    def calculate_attack_frequency(self, score: int) -> float:
        """Calculate current attack frequency based on score and scaling curve."""
        level = self.get_threshold_level(score)
        if level == 0:
            return self.initial_attack_frequency
        
        if self.scaling_curve == ScalingCurve.LINEAR:
            frequency = self.initial_attack_frequency + (level * self.attack_frequency_increment)
        elif self.scaling_curve == ScalingCurve.EXPONENTIAL:
            frequency = self.initial_attack_frequency * (1.3 ** level)
        else:  # LOGARITHMIC
            import math
            frequency = self.initial_attack_frequency + (math.log(level + 1) * self.attack_frequency_increment * 2)
        
        return min(frequency, self.max_attack_frequency)
    
    def calculate_speed_multiplier(self, score: int) -> float:
        """Calculate current speed multiplier based on score and scaling curve."""
        level = self.get_threshold_level(score)
        if level == 0:
            return self.initial_speed_multiplier
        
        if self.scaling_curve == ScalingCurve.LINEAR:
            multiplier = self.initial_speed_multiplier + (level * self.speed_increment)
        elif self.scaling_curve == ScalingCurve.EXPONENTIAL:
            multiplier = self.initial_speed_multiplier * (1.15 ** level)
        else:  # LOGARITHMIC
            import math
            multiplier = self.initial_speed_multiplier + (math.log(level + 1) * self.speed_increment * 2)
        
        return min(multiplier, self.max_speed_multiplier)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary for serialization."""
        return {
            "initial_attack_frequency": self.initial_attack_frequency,
            "max_attack_frequency": self.max_attack_frequency,
            "attack_frequency_increment": self.attack_frequency_increment,
            "initial_speed_multiplier": self.initial_speed_multiplier,
            "max_speed_multiplier": self.max_speed_multiplier,
            "speed_increment": self.speed_increment,
            "score_thresholds": self.score_thresholds,
            "scaling_curve": self.scaling_curve.value,
            "smooth_transition_duration": self.smooth_transition_duration,
            "max_change_rate_per_second": self.max_change_rate_per_second,
            "consecutive_hits_threshold": self.consecutive_hits_threshold,
            "adaptive_scaling_factor": self.adaptive_scaling_factor,
            "performance_window_size": self.performance_window_size
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DifficultyConfig':
        """Create configuration from dictionary."""
        # Convert scaling_curve string back to enum
        if 'scaling_curve' in data:
            data['scaling_curve'] = ScalingCurve(data['scaling_curve'])
        return cls(**data)


@dataclass
class VisualConfig:
    """Configuration for visual enhancement parameters."""
    
    # Gradient and transparency settings
    gradient_smoothness: float = 0.8       # Smoothness of color transitions (0.0-1.0)
    max_opacity: float = 0.4               # Maximum overlay transparency (0.0-1.0)
    min_opacity: float = 0.1               # Minimum overlay transparency (0.0-1.0)
    
    # Transition and animation settings
    fade_duration: float = 0.3             # Transition time in seconds
    transition_easing: str = "ease_out"    # Easing function for transitions
    
    # Color scheme for danger levels
    color_scheme: Dict[str, str] = field(default_factory=lambda: {
        "low_danger": "#00FF00",      # Green for low danger
        "medium_danger": "#FFFF00",   # Yellow for medium danger
        "high_danger": "#FF8000",     # Orange for high danger
        "critical_danger": "#FF0000", # Red for critical danger
        "background": "#000000"       # Black background
    })
    
    # Blending and overlay settings
    blend_mode: BlendMode = BlendMode.ADDITIVE
    danger_level_thresholds: List[float] = field(default_factory=lambda: [0.25, 0.5, 0.75, 1.0])
    
    # Visual feedback settings
    difficulty_indicator_duration: float = 2.0  # How long to show difficulty changes
    threshold_notification_duration: float = 1.5  # Duration for threshold notifications
    highlight_intensity: float = 0.6              # Intensity of highlight effects
    
    # Adaptive visualization settings
    threat_response_multiplier: float = 1.2       # How much visuals adapt to threat level
    max_visual_intensity: float = 0.8             # Maximum visual effect intensity
    
    def validate(self) -> bool:
        """Validate visual configuration parameters."""
        if not (0.0 <= self.gradient_smoothness <= 1.0):
            return False
        if not (0.0 <= self.max_opacity <= 1.0):
            return False
        if not (0.0 <= self.min_opacity <= 1.0):
            return False
        if self.min_opacity >= self.max_opacity:
            return False
        if not (0.1 <= self.fade_duration <= 5.0):
            return False
        if not all(0.0 <= threshold <= 1.0 for threshold in self.danger_level_thresholds):
            return False
        if self.danger_level_thresholds != sorted(self.danger_level_thresholds):
            return False
        if not (0.1 <= self.difficulty_indicator_duration <= 10.0):
            return False
        if not (0.1 <= self.threshold_notification_duration <= 10.0):
            return False
        if not (0.0 <= self.highlight_intensity <= 1.0):
            return False
        if not (0.5 <= self.threat_response_multiplier <= 3.0):
            return False
        if not (0.0 <= self.max_visual_intensity <= 1.0):
            return False
        return True
    
    def get_danger_color(self, danger_level: float) -> str:
        """Get appropriate color for a given danger level (0.0-1.0)."""
        danger_level = max(0.0, min(1.0, danger_level))  # Clamp to valid range
        
        if danger_level <= self.danger_level_thresholds[0]:
            return self.color_scheme["low_danger"]
        elif danger_level <= self.danger_level_thresholds[1]:
            return self.color_scheme["medium_danger"]
        elif danger_level <= self.danger_level_thresholds[2]:
            return self.color_scheme["high_danger"]
        else:
            return self.color_scheme["critical_danger"]
    
    def calculate_opacity(self, danger_level: float) -> float:
        """Calculate opacity based on danger level."""
        danger_level = max(0.0, min(1.0, danger_level))
        opacity_range = self.max_opacity - self.min_opacity
        return self.min_opacity + (danger_level * opacity_range)
    
    def adapt_to_threat_level(self, base_intensity: float, threat_multiplier: float) -> float:
        """Adapt visual intensity based on current threat level."""
        adapted_intensity = base_intensity * threat_multiplier * self.threat_response_multiplier
        return min(adapted_intensity, self.max_visual_intensity)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert configuration to dictionary for serialization."""
        return {
            "gradient_smoothness": self.gradient_smoothness,
            "max_opacity": self.max_opacity,
            "min_opacity": self.min_opacity,
            "fade_duration": self.fade_duration,
            "transition_easing": self.transition_easing,
            "color_scheme": self.color_scheme,
            "blend_mode": self.blend_mode.value,
            "danger_level_thresholds": self.danger_level_thresholds,
            "difficulty_indicator_duration": self.difficulty_indicator_duration,
            "threshold_notification_duration": self.threshold_notification_duration,
            "highlight_intensity": self.highlight_intensity,
            "threat_response_multiplier": self.threat_response_multiplier,
            "max_visual_intensity": self.max_visual_intensity
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'VisualConfig':
        """Create configuration from dictionary."""
        # Convert blend_mode string back to enum
        if 'blend_mode' in data:
            data['blend_mode'] = BlendMode(data['blend_mode'])
        return cls(**data)


class ConfigurationLoader:
    """Loads and manages difficulty and visual configurations."""
    
    def __init__(self, config_dir: str = "config"):
        self.config_dir = config_dir
        self.difficulty_config: Optional[DifficultyConfig] = None
        self.visual_config: Optional[VisualConfig] = None
        
        # Ensure config directory exists
        os.makedirs(config_dir, exist_ok=True)
    
    def load_difficulty_config(self, filename: str = "difficulty.json") -> DifficultyConfig:
        """Load difficulty configuration from file or create default."""
        filepath = os.path.join(self.config_dir, filename)
        
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    data = json.load(f)
                config = DifficultyConfig.from_dict(data)
                
                if config.validate():
                    self.difficulty_config = config
                    return config
                else:
                    print(f"Invalid difficulty configuration in {filepath}, using defaults")
            
        except Exception as e:
            print(f"Error loading difficulty configuration: {e}, using defaults")
        
        # Create and save default configuration
        self.difficulty_config = DifficultyConfig()
        self.save_difficulty_config(filename)
        return self.difficulty_config
    
    def load_visual_config(self, filename: str = "visual.json") -> VisualConfig:
        """Load visual configuration from file or create default."""
        filepath = os.path.join(self.config_dir, filename)
        
        try:
            if os.path.exists(filepath):
                with open(filepath, 'r') as f:
                    data = json.load(f)
                config = VisualConfig.from_dict(data)
                
                if config.validate():
                    self.visual_config = config
                    return config
                else:
                    print(f"Invalid visual configuration in {filepath}, using defaults")
            
        except Exception as e:
            print(f"Error loading visual configuration: {e}, using defaults")
        
        # Create and save default configuration
        self.visual_config = VisualConfig()
        self.save_visual_config(filename)
        return self.visual_config
    
    def save_difficulty_config(self, filename: str = "difficulty.json") -> bool:
        """Save current difficulty configuration to file."""
        if not self.difficulty_config:
            return False
        
        filepath = os.path.join(self.config_dir, filename)
        
        try:
            with open(filepath, 'w') as f:
                json.dump(self.difficulty_config.to_dict(), f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving difficulty configuration: {e}")
            return False
    
    def save_visual_config(self, filename: str = "visual.json") -> bool:
        """Save current visual configuration to file."""
        if not self.visual_config:
            return False
        
        filepath = os.path.join(self.config_dir, filename)
        
        try:
            with open(filepath, 'w') as f:
                json.dump(self.visual_config.to_dict(), f, indent=2)
            return True
        except Exception as e:
            print(f"Error saving visual configuration: {e}")
            return False
    
    def reload_configurations(self) -> tuple[DifficultyConfig, VisualConfig]:
        """Reload both configurations from files."""
        difficulty_config = self.load_difficulty_config()
        visual_config = self.load_visual_config()
        return difficulty_config, visual_config
    
    def update_difficulty_parameter(self, parameter: str, value: Any) -> bool:
        """Update a single difficulty parameter at runtime."""
        if not self.difficulty_config:
            return False
        
        try:
            if hasattr(self.difficulty_config, parameter):
                setattr(self.difficulty_config, parameter, value)
                return self.difficulty_config.validate()
        except Exception as e:
            print(f"Error updating difficulty parameter {parameter}: {e}")
        
        return False
    
    def update_visual_parameter(self, parameter: str, value: Any) -> bool:
        """Update a single visual parameter at runtime."""
        if not self.visual_config:
            return False
        
        try:
            if hasattr(self.visual_config, parameter):
                setattr(self.visual_config, parameter, value)
                return self.visual_config.validate()
        except Exception as e:
            print(f"Error updating visual parameter {parameter}: {e}")
        
        return False