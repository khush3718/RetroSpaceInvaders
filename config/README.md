# Game Balance Configuration

This directory contains configuration files for the enhanced Space Invaders game balance system.

## Configuration Files

### Difficulty Configurations

- **`difficulty.json`** - Default balanced difficulty settings
- **`difficulty_easy.json`** - Easier settings for new players
- **`difficulty_hard.json`** - Challenging settings for experienced players  
- **`difficulty_adaptive.json`** - Highly adaptive settings that respond to player skill

### Visual Configurations

- **`visual.json`** - Default visual enhancement settings
- **`visual_minimal.json`** - Minimal visual effects for performance
- **`visual_intense.json`** - Maximum visual effects for immersion

## Difficulty Parameters

### Attack Frequency
- `initial_attack_frequency`: Starting attack rate (attacks per second)
- `max_attack_frequency`: Maximum attack rate
- `attack_frequency_increment`: Increase per difficulty level

### Speed Scaling  
- `initial_speed_multiplier`: Starting speed (fraction of base speed)
- `max_speed_multiplier`: Maximum speed multiplier
- `speed_increment`: Speed increase per difficulty level

### Progression
- `score_thresholds`: Score points that trigger difficulty increases
- `scaling_curve`: "linear", "exponential", or "logarithmic" progression
- `smooth_transition_duration`: Seconds for smooth difficulty transitions

### Adaptive Scaling
- `consecutive_hits_threshold`: Hits needed to trigger skill-based scaling
- `adaptive_scaling_factor`: Multiplier for adaptive difficulty increases
- `performance_window_size`: Number of recent actions to consider

## Visual Parameters

### Gradients and Transparency
- `gradient_smoothness`: Smoothness of color transitions (0.0-1.0)
- `max_opacity`: Maximum overlay transparency
- `fade_duration`: Transition time for visual effects

### Color Schemes
- `color_scheme`: Mapping of danger levels to colors
- `danger_level_thresholds`: Breakpoints for color changes

### Visual Feedback
- `difficulty_indicator_duration`: How long difficulty changes are shown
- `threshold_notification_duration`: Duration for milestone notifications
- `highlight_intensity`: Intensity of highlight effects

## Usage

To use a different configuration, modify the game server to load the desired file:

```python
# Load easy difficulty
config_loader = ConfigurationLoader("config")
difficulty_config = config_loader.load_difficulty_config("difficulty_easy.json")

# Load intense visuals  
visual_config = config_loader.load_visual_config("visual_intense.json")
```

## Runtime Modification

Parameters can be modified during gameplay:

```python
# Increase attack frequency
config_loader.update_difficulty_parameter("initial_attack_frequency", 0.5)

# Change visual opacity
config_loader.update_visual_parameter("max_opacity", 0.6)
```

## Creating Custom Configurations

1. Copy an existing configuration file
2. Modify parameters as desired
3. Ensure all values pass validation (see config.py for ranges)
4. Test the configuration in-game
5. Save with a descriptive filename

## Validation

All configuration files are validated when loaded:
- Numeric parameters must be within acceptable ranges
- Score thresholds must be in ascending order
- Color schemes must use valid hex colors
- Invalid configurations fall back to safe defaults