# Frame-based jetpack movement with optional reversed gravity.
from settings import CEILING, FLOOR, clamp

class JetpackPhysics():

    def __init__(self, gravity=0.3, thrust=0.5, max_fall_speed=11, max_rise_speed=17):
        # Tuning parameters (pixels per frame, or per frame squared)
        self.gravity = gravity                # downward acceleration
        self.thrust = thrust                  # upward acceleration (while Space is held)
        self.max_fall_speed = max_fall_speed  # maximum falling speed
        self.max_rise_speed = max_rise_speed  # maximum rising speed

        # Internal state
        self.y = 0.0         # exact vertical position of the player's center
        self.velocity = 0.0  # vertical velocity (negative = upward)

    def reset(self, center_y):
        # Start at the requested height with no velocity from the previous run.
        # Preserve subpixel position while clearing any momentum from the previous run.
        self.y = float(center_y)
        self.velocity = 0.0

    def update(self, thrusting, sprite_height, inverted=False):
        # Advance one frame and return the rounded center coordinate for pygame.Rect.

        # Reverse both forces and their speed limits while the beer is active.
        direction = -1 if inverted else 1
        # Thrust accelerates upward; otherwise gravity accelerates downward.
        acceleration = -self.thrust if thrusting else self.gravity
        self.velocity += direction * acceleration
        # Swap the normal rise/fall limits when gravity is reversed.
        lower, upper = -self.max_rise_speed, self.max_fall_speed
        if inverted:
            lower, upper = -upper, -lower
        self.velocity = clamp(self.velocity, lower, upper)
        # Advance the exact (floating-point) position after clamping the velocity.
        self.y += self.velocity

        # Keep the player's center inside the playable bounds, accounting for sprite height.
        half = sprite_height / 2
        if self.y < CEILING + half:
            self.y = CEILING + half
            self.velocity = 0.0
        elif self.y > FLOOR - half:
            self.y = FLOOR - half
            self.velocity = 0.0

        # Return an integer coordinate for rendering and rectangle collisions.
        return round(self.y)
