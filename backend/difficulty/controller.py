"""
Difficulty controller for managing dynamic game difficulty scaling.
"""
from dataclasses import dataclass
from typing import List, Optional
import time
from .config import DifficultyConfig, ConfigurationLoader


@dataclass
class DifficultyState:
    """Current state of the difficulty system."""
    current_level: int = 0
    attack_frequency: float = 0.3
    speed_multiplier: float = 0.6
    last_threshold_score: int = 0
    next_threshold_score: int = 100
    progression_percentage: float = 0.0
    last_update_time: float = 0.0
    
    # Smooth transition tracking
    target_attack_frequency: float = 0.3
    target_speed_multiplier: float = 0.6
    transition_start_time: float = 0.0
    is_transitioning: bool = False


@dataclass
class PerformanceMetrics:
    """Tracks player performance for adaptive scaling."""
    recent_hits: List[float] = None  # Timestamps of recent hits
    recent_misses: List[float] = None  # Timestamps of recent misses
    consecutive_hits: int = 0
    hit_accuracy: float = 0.0
    average_reaction_time: float = 0.0
    
    def __post_init__(self):
        if self.recent_hits is None:
            self.recent_hits = []
        if self.recent_misses is None:
            self.recent_misses = []


class ScoreThresholdManager:
    """Manages score thresholds and milestone tracking."""
    
    def __init__(self, config: DifficultyConfig):
        self.config = config
        self.thresholds = config.score_thresholds.copy()
        self.current_threshold_index = 0
    
    def get_current_level(self, score: int) -> int:
        """Get the current difficulty level based on score."""
        return self.config.get_threshold_level(score)
    
    def get_next_threshold(self, score: int) -> Optional[int]:
        """Get the next score threshold to reach."""
        for threshold in self.thresholds:
            if score < threshold:
                return threshold
        return None
    
    def get_last_threshold(self, score: int) -> int:
        """Get the last threshold that was passed."""
        last_threshold = 0
        for threshold in self.thresholds:
            if score >= threshold:
                last_threshold = threshold
            else:
                break
        return last_threshold
    
    def calculate_progression_percentage(self, score: int) -> float:
        """Calculate progress towards next threshold as percentage."""
        last_threshold = self.get_last_threshold(score)
        next_threshold = self.get_next_threshold(score)
        
        if next_threshold is None:
            return 1.0  # Max level reached
        
        if next_threshold == last_threshold:
            return 0.0
        
        progress = (score - last_threshold) / (next_threshold - last_threshold)
        return min(1.0, max(0.0, progress))
    
    def check_threshold_crossed(self, old_score: int, new_score: int) -> bool:
        """Check if a threshold was crossed between score updates."""
        old_level = self.get_current_level(old_score)
        new_level = self.get_current_level(new_score)
        return new_level > old_level


class SpeedScalingEngine:
    """Manages smooth transitions between difficulty levels."""
    
    def __init__(self, config: DifficultyConfig):
        self.config = config
    
    def calculate_smooth_transition(self, current_value: float, target_value: float, 
                                  transition_progress: float) -> float:
        """Calculate smooth transition using easing function."""
        # Use ease-out cubic easing for smooth transitions
        eased_progress = 1 - (1 - transition_progress) ** 3
        return current_value + (target_value - current_value) * eased_progress
    
    def get_transition_progress(self, start_time: float, duration: float) -> float:
        """Get transition progress (0.0 to 1.0) based on elapsed time."""
        current_time = time.time()
        elapsed = current_time - start_time
        return min(1.0, elapsed / duration)
    
    def is_transition_complete(self, start_time: float, duration: float) -> bool:
        """Check if transition is complete."""
        return self.get_transition_progress(start_time, duration) >= 1.0


class AttackFrequencyModulator:
    """Controls enemy shooting patterns based on difficulty."""
    
    def __init__(self, config: DifficultyConfig):
        self.config = config
        self.performance_metrics = PerformanceMetrics()
    
    def update_performance_metrics(self, hit: bool, reaction_time: float = 0.0):
        """Update performance tracking for adaptive scaling."""
        current_time = time.time()
        window_size = self.config.performance_window_size
        
        # Clean old entries (keep only recent window)
        cutoff_time = current_time - 30.0  # 30 second window
        self.performance_metrics.recent_hits = [
            t for t in self.performance_metrics.recent_hits if t > cutoff_time
        ]
        self.performance_metrics.recent_misses = [
            t for t in self.performance_metrics.recent_misses if t > cutoff_time
        ]
        
        # Record new event
        if hit:
            self.performance_metrics.recent_hits.append(current_time)
            self.performance_metrics.consecutive_hits += 1
        else:
            self.performance_metrics.recent_misses.append(current_time)
            self.performance_metrics.consecutive_hits = 0
        
        # Keep only recent entries
        if len(self.performance_metrics.recent_hits) > window_size:
            self.performance_metrics.recent_hits = self.performance_metrics.recent_hits[-window_size:]
        if len(self.performance_metrics.recent_misses) > window_size:
            self.performance_metrics.recent_misses = self.performance_metrics.recent_misses[-window_size:]
        
        # Update accuracy
        total_shots = len(self.performance_metrics.recent_hits) + len(self.performance_metrics.recent_misses)
        if total_shots > 0:
            self.performance_metrics.hit_accuracy = len(self.performance_metrics.recent_hits) / total_shots
    
    def get_adaptive_multiplier(self) -> float:
        """Get adaptive difficulty multiplier based on performance."""
        # Check for skill demonstration
        if self.performance_metrics.consecutive_hits >= self.config.consecutive_hits_threshold:
            return self.config.adaptive_scaling_factor
        
        # Check overall accuracy for additional scaling
        if self.performance_metrics.hit_accuracy > 0.8 and len(self.performance_metrics.recent_hits) >= 5:
            return 1.05  # Small boost for high accuracy
        
        return 1.0  # No adaptive scaling
    
    def calculate_final_attack_frequency(self, base_frequency: float) -> float:
        """Calculate final attack frequency with adaptive scaling."""
        adaptive_multiplier = self.get_adaptive_multiplier()
        final_frequency = base_frequency * adaptive_multiplier
        return min(final_frequency, self.config.max_attack_frequency)


class DifficultyController:
    """Central coordinator for all difficulty-related parameters."""
    
    def __init__(self, config_loader: ConfigurationLoader):
        self.config_loader = config_loader
        self.config = config_loader.load_difficulty_config()
        self.state = DifficultyState()
        self.threshold_manager = ScoreThresholdManager(self.config)
        self.scaling_engine = SpeedScalingEngine(self.config)
        self.attack_modulator = AttackFrequencyModulator(self.config)
        
        # Initialize state
        self.state.attack_frequency = self.config.initial_attack_frequency
        self.state.speed_multiplier = self.config.initial_speed_multiplier
        self.state.target_attack_frequency = self.config.initial_attack_frequency
        self.state.target_speed_multiplier = self.config.initial_speed_multiplier
        self.state.next_threshold_score = self.config.score_thresholds[0] if self.config.score_thresholds else 100
        self.state.last_update_time = time.time()
    
    def update(self, current_score: int, dt: float):
        """Update difficulty system based on current game state."""
        current_time = time.time()
        old_level = self.state.current_level
        
        # Update difficulty level and thresholds
        self.state.current_level = self.threshold_manager.get_current_level(current_score)
        self.state.last_threshold_score = self.threshold_manager.get_last_threshold(current_score)
        next_threshold = self.threshold_manager.get_next_threshold(current_score)
        self.state.next_threshold_score = next_threshold if next_threshold else current_score
        self.state.progression_percentage = self.threshold_manager.calculate_progression_percentage(current_score)
        
        # Check if we need to start a new transition
        if self.state.current_level > old_level:
            self._start_difficulty_transition(current_score)
        
        # Update smooth transitions
        self._update_smooth_transitions()
        
        self.state.last_update_time = current_time
    
    def _start_difficulty_transition(self, score: int):
        """Start a smooth transition to new difficulty parameters."""
        # Calculate new target values
        self.state.target_attack_frequency = self.config.calculate_attack_frequency(score)
        self.state.target_speed_multiplier = self.config.calculate_speed_multiplier(score)
        
        # Start transition
        self.state.transition_start_time = time.time()
        self.state.is_transitioning = True
    
    def _update_smooth_transitions(self):
        """Update smooth transitions between difficulty levels."""
        if not self.state.is_transitioning:
            return
        
        # Calculate transition progress
        progress = self.scaling_engine.get_transition_progress(
            self.state.transition_start_time,
            self.config.smooth_transition_duration
        )
        
        # Apply smooth transitions
        if progress < 1.0:
            # Calculate current values with easing
            self.state.attack_frequency = self.scaling_engine.calculate_smooth_transition(
                self.state.attack_frequency,
                self.state.target_attack_frequency,
                progress
            )
            self.state.speed_multiplier = self.scaling_engine.calculate_smooth_transition(
                self.state.speed_multiplier,
                self.state.target_speed_multiplier,
                progress
            )
        else:
            # Transition complete
            self.state.attack_frequency = self.state.target_attack_frequency
            self.state.speed_multiplier = self.state.target_speed_multiplier
            self.state.is_transitioning = False
    
    def get_current_attack_frequency(self) -> float:
        """Get current attack frequency with adaptive scaling."""
        base_frequency = self.state.attack_frequency
        return self.attack_modulator.calculate_final_attack_frequency(base_frequency)
    
    def get_current_speed_multiplier(self) -> float:
        """Get current speed multiplier."""
        return self.state.speed_multiplier
    
    def record_player_action(self, hit: bool, reaction_time: float = 0.0):
        """Record player action for performance tracking."""
        self.attack_modulator.update_performance_metrics(hit, reaction_time)
    
    def get_difficulty_info(self) -> dict:
        """Get current difficulty information for UI display."""
        return {
            "level": self.state.current_level,
            "attack_frequency": self.get_current_attack_frequency(),
            "speed_multiplier": self.get_current_speed_multiplier(),
            "next_threshold": self.state.next_threshold_score,
            "progression": self.state.progression_percentage,
            "is_transitioning": self.state.is_transitioning,
            "consecutive_hits": self.attack_modulator.performance_metrics.consecutive_hits,
            "hit_accuracy": self.attack_modulator.performance_metrics.hit_accuracy
        }
    
    def reset_for_new_game(self):
        """Reset difficulty state for a new game."""
        self.state = DifficultyState()
        self.state.attack_frequency = self.config.initial_attack_frequency
        self.state.speed_multiplier = self.config.initial_speed_multiplier
        self.state.target_attack_frequency = self.config.initial_attack_frequency
        self.state.target_speed_multiplier = self.config.initial_speed_multiplier
        self.state.next_threshold_score = self.config.score_thresholds[0] if self.config.score_thresholds else 100
        self.state.last_update_time = time.time()
        
        # Reset performance tracking
        self.attack_modulator.performance_metrics = PerformanceMetrics()
    
    def maintain_difficulty_across_waves(self):
        """Maintain current difficulty when transitioning to new wave."""
        # This method ensures difficulty persists across waves
        # The current state is maintained, no reset occurs
        pass
    
    def reload_configuration(self):
        """Reload configuration from files."""
        self.config = self.config_loader.load_difficulty_config()
        self.threshold_manager = ScoreThresholdManager(self.config)
        self.scaling_engine = SpeedScalingEngine(self.config)
        self.attack_modulator = AttackFrequencyModulator(self.config)