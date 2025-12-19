"""
Physics engine for collision detection and response in Space Invaders.
Enhanced with difficulty scaling integration.
"""
from typing import List, Tuple, Optional
from .game_objects import GameObject, Player, Invader, Bullet, ObjectType


class CollisionResult:
    """Result of a collision detection."""
    
    def __init__(self, obj1: GameObject, obj2: GameObject, collision_point: Optional[Tuple[float, float]] = None):
        self.obj1 = obj1
        self.obj2 = obj2
        self.collision_point = collision_point
        self.timestamp = __import__('time').time()


class PhysicsEngine:
    """Handles physics calculations and collision detection with difficulty scaling."""
    
    def __init__(self, screen_width: int = 800, screen_height: int = 600):
        self.screen_width = screen_width
        self.screen_height = screen_height
        self.collision_results: List[CollisionResult] = []
        
        # Difficulty scaling parameters
        self.speed_multiplier = 1.0
        self.attack_frequency_multiplier = 1.0
        self.difficulty_controller = None  # Will be set by game state
    
    def update(self, dt: float, game_objects: List[GameObject]):
        """Update physics for all game objects with difficulty scaling."""
        self.collision_results.clear()
        
        # Apply difficulty scaling to dt for speed effects
        scaled_dt = dt * self.speed_multiplier
        
        # Update positions
        for obj in game_objects:
            if obj.active:
                # Apply different scaling based on object type
                if isinstance(obj, Invader):
                    # Scale invader movement and shooting
                    obj.update(scaled_dt)
                    self._update_invader_difficulty_scaling(obj)
                elif isinstance(obj, Bullet):
                    # Scale bullet speed based on owner
                    bullet_dt = scaled_dt if obj.owner == ObjectType.INVADER else dt
                    obj.update(bullet_dt)
                else:
                    # Player movement not affected by difficulty
                    obj.update(dt)
                
                self.enforce_boundaries(obj)
        
        # Check collisions
        self.detect_collisions(game_objects)
    
    def enforce_boundaries(self, obj: GameObject):
        """Enforce screen boundaries for game objects."""
        # Only enforce boundaries for bullets (they get destroyed)
        # Players and invaders handle their own boundary logic
        if isinstance(obj, Bullet):
            if (obj.position.y < -10 or obj.position.y > self.screen_height + 10 or
                obj.position.x < -10 or obj.position.x > self.screen_width + 10):
                obj.destroy()
    
    def detect_collisions(self, game_objects: List[GameObject]):
        """Detect collisions between all active game objects."""
        active_objects = [obj for obj in game_objects if obj.active]
        
        for i in range(len(active_objects)):
            for j in range(i + 1, len(active_objects)):
                obj1, obj2 = active_objects[i], active_objects[j]
                
                if self.should_check_collision(obj1, obj2):
                    if self.check_collision(obj1, obj2):
                        collision_point = self.get_collision_point(obj1, obj2)
                        result = CollisionResult(obj1, obj2, collision_point)
                        self.collision_results.append(result)
    
    def should_check_collision(self, obj1: GameObject, obj2: GameObject) -> bool:
        """Determine if two objects should be checked for collision."""
        # Don't check collision between objects of the same type (except special cases)
        if obj1.object_type == obj2.object_type:
            return False
        
        # Don't check collision between bullets from the same owner
        if (isinstance(obj1, Bullet) and isinstance(obj2, Bullet) and 
            obj1.owner == obj2.owner):
            return False
        
        # Check specific collision pairs
        valid_pairs = [
            (ObjectType.PLAYER, ObjectType.INVADER),
            (ObjectType.PLAYER, ObjectType.BULLET),
            (ObjectType.INVADER, ObjectType.BULLET),
        ]
        
        pair1 = (obj1.object_type, obj2.object_type)
        pair2 = (obj2.object_type, obj1.object_type)
        
        return pair1 in valid_pairs or pair2 in valid_pairs
    
    def check_collision(self, obj1: GameObject, obj2: GameObject) -> bool:
        """Check if two objects are colliding using AABB collision detection."""
        return obj1.get_bounds().intersects(obj2.get_bounds())
    
    def get_collision_point(self, obj1: GameObject, obj2: GameObject) -> Tuple[float, float]:
        """Calculate the collision point between two objects."""
        bounds1 = obj1.get_bounds()
        bounds2 = obj2.get_bounds()
        
        # Calculate center points
        center1_x = bounds1.x + bounds1.width / 2
        center1_y = bounds1.y + bounds1.height / 2
        center2_x = bounds2.x + bounds2.width / 2
        center2_y = bounds2.y + bounds2.height / 2
        
        # Return midpoint between centers
        collision_x = (center1_x + center2_x) / 2
        collision_y = (center1_y + center2_y) / 2
        
        return (collision_x, collision_y)
    
    def process_collision_responses(self, game_state):
        """Process responses to detected collisions."""
        for collision in self.collision_results:
            self.handle_collision(collision, game_state)
    
    def handle_collision(self, collision: CollisionResult, game_state):
        """Handle a specific collision and apply appropriate responses."""
        obj1, obj2 = collision.obj1, collision.obj2
        
        # Player vs Invader
        if self.is_collision_type(obj1, obj2, ObjectType.PLAYER, ObjectType.INVADER):
            player = obj1 if obj1.object_type == ObjectType.PLAYER else obj2
            invader = obj2 if obj1.object_type == ObjectType.PLAYER else obj1
            
            player.take_damage()
            invader.destroy()
            # Award points for collision
            if hasattr(game_state, 'score'):
                game_state.score += invader.get_points()
        
        # Player vs Enemy Bullet
        elif self.is_player_bullet_collision(obj1, obj2, ObjectType.INVADER):
            player = obj1 if obj1.object_type == ObjectType.PLAYER else obj2
            bullet = obj2 if obj1.object_type == ObjectType.PLAYER else obj1
            
            if bullet.owner == ObjectType.INVADER:
                player.take_damage()
                bullet.destroy()
        
        # Invader vs Player Bullet
        elif self.is_invader_bullet_collision(obj1, obj2, ObjectType.PLAYER):
            invader = obj1 if obj1.object_type == ObjectType.INVADER else obj2
            bullet = obj2 if obj1.object_type == ObjectType.INVADER else obj1
            
            if bullet.owner == ObjectType.PLAYER:
                # Award points for destroying invader
                if hasattr(game_state, 'score'):
                    game_state.score += invader.get_points()
                invader.destroy()
                bullet.destroy()
    
    def is_collision_type(self, obj1: GameObject, obj2: GameObject, 
                         type1: ObjectType, type2: ObjectType) -> bool:
        """Check if collision is between specific object types."""
        return ((obj1.object_type == type1 and obj2.object_type == type2) or
                (obj1.object_type == type2 and obj2.object_type == type1))
    
    def is_player_bullet_collision(self, obj1: GameObject, obj2: GameObject, 
                                  bullet_owner: ObjectType) -> bool:
        """Check if collision is between player and bullet from specific owner."""
        player = None
        bullet = None
        
        if obj1.object_type == ObjectType.PLAYER and obj2.object_type == ObjectType.BULLET:
            player, bullet = obj1, obj2
        elif obj2.object_type == ObjectType.PLAYER and obj1.object_type == ObjectType.BULLET:
            player, bullet = obj2, obj1
        
        return player is not None and bullet is not None and bullet.owner == bullet_owner
    
    def is_invader_bullet_collision(self, obj1: GameObject, obj2: GameObject, 
                                   bullet_owner: ObjectType) -> bool:
        """Check if collision is between invader and bullet from specific owner."""
        invader = None
        bullet = None
        
        if obj1.object_type == ObjectType.INVADER and obj2.object_type == ObjectType.BULLET:
            invader, bullet = obj1, obj2
        elif obj2.object_type == ObjectType.INVADER and obj1.object_type == ObjectType.BULLET:
            invader, bullet = obj2, obj1
        
        return invader is not None and bullet is not None and bullet.owner == bullet_owner
    
    def get_collision_results(self) -> List[CollisionResult]:
        """Get the results of the last collision detection."""
        return self.collision_results.copy()
    
    def clear_collision_results(self):
        """Clear stored collision results."""
        self.collision_results.clear()
    
    def set_difficulty_controller(self, difficulty_controller):
        """Set the difficulty controller for dynamic scaling."""
        self.difficulty_controller = difficulty_controller
    
    def update_difficulty_scaling(self):
        """Update physics scaling based on current difficulty."""
        if self.difficulty_controller:
            self.speed_multiplier = self.difficulty_controller.get_current_speed_multiplier()
            # Attack frequency is handled by individual invaders
    
    def _update_invader_difficulty_scaling(self, invader: Invader):
        """Update invader-specific difficulty scaling."""
        if self.difficulty_controller:
            # Get current attack frequency from difficulty controller
            current_attack_freq = self.difficulty_controller.get_current_attack_frequency()
            
            # Scale invader shooting probability based on difficulty
            base_probability = 0.001  # Base shooting probability
            invader.shoot_probability = base_probability * current_attack_freq * 10
            
            # Ensure it doesn't exceed reasonable limits
            invader.shoot_probability = min(invader.shoot_probability, 0.01)
    
    def get_difficulty_info(self) -> dict:
        """Get current difficulty scaling information."""
        return {
            "speed_multiplier": self.speed_multiplier,
            "attack_frequency_multiplier": self.attack_frequency_multiplier,
            "has_difficulty_controller": self.difficulty_controller is not None
        }