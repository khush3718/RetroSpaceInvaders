"""
Core game objects and base classes for the Space Invaders game.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import List, Optional
import time


@dataclass
class Vector2D:
    """2D vector for position and velocity calculations."""
    x: float
    y: float
    
    def __add__(self, other: 'Vector2D') -> 'Vector2D':
        return Vector2D(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other: 'Vector2D') -> 'Vector2D':
        return Vector2D(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar: float) -> 'Vector2D':
        return Vector2D(self.x * scalar, self.y * scalar)
    
    def magnitude(self) -> float:
        return (self.x ** 2 + self.y ** 2) ** 0.5
    
    def normalize(self) -> 'Vector2D':
        mag = self.magnitude()
        if mag == 0:
            return Vector2D(0, 0)
        return Vector2D(self.x / mag, self.y / mag)


@dataclass
class Rectangle:
    """Rectangle for collision boundaries."""
    x: float
    y: float
    width: float
    height: float
    
    def intersects(self, other: 'Rectangle') -> bool:
        """Check if this rectangle intersects with another."""
        return (self.x < other.x + other.width and
                self.x + self.width > other.x and
                self.y < other.y + other.height and
                self.y + self.height > other.y)
    
    def contains_point(self, point: Vector2D) -> bool:
        """Check if a point is inside this rectangle."""
        return (self.x <= point.x <= self.x + self.width and
                self.y <= point.y <= self.y + self.height)


class ObjectType(Enum):
    """Types of game objects."""
    PLAYER = "player"
    INVADER = "invader"
    BULLET = "bullet"


class InvaderType(Enum):
    """Types of invaders with different point values."""
    SMALL = ("small", 30)
    MEDIUM = ("medium", 20)
    LARGE = ("large", 10)
    
    def __init__(self, sprite_id: str, points: int):
        self.sprite_id = sprite_id
        self.points = points


class GameStatus(Enum):
    """Game state status."""
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"
    MENU = "menu"


class GameObject(ABC):
    """Base class for all game entities."""
    
    def __init__(self, position: Vector2D, velocity: Vector2D = None, 
                 width: float = 32, height: float = 32, sprite_id: str = ""):
        self.position = position
        self.velocity = velocity or Vector2D(0, 0)
        self.bounds = Rectangle(position.x, position.y, width, height)
        self.active = True
        self.sprite_id = sprite_id
        self.object_type = ObjectType.PLAYER  # Override in subclasses
    
    def update(self, dt: float):
        """Update object state."""
        if self.active:
            # Update position based on velocity
            self.position = self.position + (self.velocity * dt)
            # Update bounds
            self.bounds.x = self.position.x
            self.bounds.y = self.position.y
    
    def get_bounds(self) -> Rectangle:
        """Get collision boundaries."""
        return self.bounds
    
    def destroy(self):
        """Mark object as inactive."""
        self.active = False
    
    @abstractmethod
    def to_dict(self) -> dict:
        """Convert object to dictionary for serialization."""
        pass


class Player(GameObject):
    """Player spaceship class."""
    
    def __init__(self, position: Vector2D, lives: int = 3):
        super().__init__(position, Vector2D(0, 0), 32, 24, "player")
        self.object_type = ObjectType.PLAYER
        self.lives = lives
        self.can_shoot = True
        self.last_shot_time = 0.0
        self.shoot_cooldown = 0.3  # 300ms cooldown
        self.speed = 200.0  # pixels per second
    
    def move_left(self, dt: float, screen_width: int):
        """Move player left within screen boundaries."""
        new_x = max(0, self.position.x - self.speed * dt)
        self.position.x = new_x
        self.bounds.x = new_x
    
    def move_right(self, dt: float, screen_width: int):
        """Move player right within screen boundaries."""
        new_x = min(screen_width - self.bounds.width, self.position.x + self.speed * dt)
        self.position.x = new_x
        self.bounds.x = new_x
    
    def can_shoot_now(self) -> bool:
        """Check if player can shoot based on cooldown."""
        current_time = time.time()
        return self.can_shoot and (current_time - self.last_shot_time) >= self.shoot_cooldown
    
    def shoot(self) -> Optional['Bullet']:
        """Create a bullet if shooting is allowed."""
        if self.can_shoot_now():
            self.last_shot_time = time.time()
            bullet_pos = Vector2D(
                self.position.x + self.bounds.width / 2 - 2,  # Center bullet
                self.position.y - 10  # Above player
            )
            return Bullet(bullet_pos, Vector2D(0, -300), ObjectType.PLAYER)
        return None
    
    def take_damage(self):
        """Reduce player lives."""
        self.lives -= 1
        if self.lives <= 0:
            self.destroy()
    
    def to_dict(self) -> dict:
        return {
            "type": "player",
            "position": {"x": self.position.x, "y": self.position.y},
            "lives": self.lives,
            "active": self.active
        }


class Invader(GameObject):
    """Invader enemy class."""
    
    def __init__(self, position: Vector2D, invader_type: InvaderType, row: int, column: int):
        super().__init__(position, Vector2D(50, 0), 24, 16, invader_type.sprite_id)
        self.object_type = ObjectType.INVADER
        self.invader_type = invader_type
        self.row = row
        self.column = column
        self.last_shot_time = 0.0
        self.shoot_probability = 0.001  # Low probability per frame
    
    def can_shoot(self) -> bool:
        """Randomly determine if invader should shoot."""
        import random
        current_time = time.time()
        # Prevent shooting too frequently
        if current_time - self.last_shot_time < 2.0:
            return False
        return random.random() < self.shoot_probability
    
    def shoot(self) -> Optional['Bullet']:
        """Create a bullet shooting downward."""
        if self.can_shoot():
            self.last_shot_time = time.time()
            bullet_pos = Vector2D(
                self.position.x + self.bounds.width / 2 - 2,
                self.position.y + self.bounds.height
            )
            return Bullet(bullet_pos, Vector2D(0, 150), ObjectType.INVADER)
        return None
    
    def get_points(self) -> int:
        """Get point value for destroying this invader."""
        return self.invader_type.points
    
    def to_dict(self) -> dict:
        return {
            "type": "invader",
            "position": {"x": self.position.x, "y": self.position.y},
            "invader_type": self.invader_type.name.lower(),
            "row": self.row,
            "column": self.column,
            "active": self.active
        }


class Bullet(GameObject):
    """Bullet projectile class."""
    
    def __init__(self, position: Vector2D, velocity: Vector2D, owner: ObjectType):
        super().__init__(position, velocity, 4, 8, "bullet")
        self.object_type = ObjectType.BULLET
        self.owner = owner
        self.damage = 1
    
    def update(self, dt: float):
        """Update bullet position and check boundaries."""
        super().update(dt)
        # Bullets are destroyed when they go off screen
        if self.position.y < -10 or self.position.y > 600:  # Screen height + buffer
            self.destroy()
    
    def to_dict(self) -> dict:
        return {
            "type": "bullet",
            "position": {"x": self.position.x, "y": self.position.y},
            "owner": self.owner.value,
            "active": self.active
        }


@dataclass
class HighScore:
    """High score entry."""
    name: str
    score: int
    date: str
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "score": self.score,
            "date": self.date
        }