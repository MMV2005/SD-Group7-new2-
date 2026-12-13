# Visuals loads player animation frames when Visuals() is created.
import pygame, math, random
from settings import *
from support.character_settings import *
from ui.transitions import draw_fog
from support.sprite_assets import load_frames, load_image

from support.shop_settings import SKINS, skin_folder

# Multipliers applied after scaling relative to the classic skin.
# Tune flight and walking sizes independently for each mystery skin.
SKIN_SCALE = {'jensen': {'fly': 0.82, 'walk': 0.82}, 'mcgregor': {'fly': 0.82, 'walk': 0.80}, 'el_professor': {'fly': 0.82, 'walk': 0.82},}

#--- backgrounds (one per world) ---
BACKGROUND_FOLDER = ASSETS / 'world'
BACKGROUND_SCROLL_FACTOR = 0.20  # Fraction of player movement applied to the scenery.
# Ground-line y-coordinate in each source image (pixels).
PANORAMAS = {'meadow': ('meadow_panorama.png', 800), 'pub': ('pub_panorama.png', 830), 'cave': ('cave_panorama.png', 805), 'gold': ('gold_city_panorama.png', 755),}
GOOSE_FRAMES_FOLDER = ASSETS / 'goose'
# Animation rates are configured in character_settings.py.

# --- portal ---
PORTAL_FILE = ASSETS / 'transition' / 'portal.png'
PORTAL_SIZE = (210, 425)              # On-screen portal size.

class Visuals:
    def __init__(self, skin=PLAYER_SKIN):
        # Load the selected player skin before initializing shared world assets.
        self.skin = None
        self.set_skin(skin)

        # Load each world background once.
        self.backgrounds = {name: self.load_background(name) for name in PANORAMAS}
        self.reset_backgrounds()

        # Load the portal image once.
        portal = load_image(str(PORTAL_FILE)).convert_alpha()
        portal = portal.subsurface(portal.get_bounding_rect(min_alpha=20))   # Crop transparent margins.
        self.portal_image = pygame.transform.scale(portal, PORTAL_SIZE)

        self.goose_frames = [load_image(str(GOOSE_FRAMES_FOLDER / f'goose_{i}.png')).convert_alpha() for i in range(2)]
        # Use one fixed mask because wing animation does not change the hitbox.
        self.goose_mask = pygame.mask.from_surface(self.goose_frames[0])

        self.coins = []               # Jet particles currently on screen.
        self.jet_accumulator = 0.0    # Keep fractional particles because JET_RATE / FPS is not an integer.
        self.load_obstacles()

    def set_skin(self, skin):
        if skin == self.skin:
            return
        # Build aligned flight and walking frames for the requested skin.
        folder = skin_folder(skin)
        frame_start = SKINS[skin].get('frame_start', 0)
        paths = [folder / f'fly_{i}.png' for i in range(frame_start, frame_start + 3)]
        if skin in SKIN_SCALE:
            scales = SKIN_SCALE[skin]
            classic = skin_folder('classic')
            classic_fly = [load_image(classic / f'fly_{i}.png').convert_alpha() for i in range(3)]
            self.fly_frames = self.load_matched_frames(paths, classic_fly, scale=scales['fly'])
            walk_paths = [folder / f'walk_{i}.png' for i in range(frame_start, frame_start + 3)]
            self.walk_frames = self.load_matched_frames(walk_paths, self.load_walk_frames(classic), walking=True, scale=scales['walk'])
        else:
            self.fly_frames = [load_image(path).convert_alpha() for path in paths]
            if len({frame.get_size() for frame in self.fly_frames}) != 1:
                raise ValueError('All three flight frames must have the same dimensions.')
            self.walk_frames = self.load_walk_frames(folder, frame_start)

        # Rebuild masks whenever the skin changes so collisions match its visible frames.
        self.fly_masks = [pygame.mask.from_surface(frame) for frame in self.fly_frames]
        self.walk_masks = [pygame.mask.from_surface(frame) for frame in self.walk_frames]

        self.mode = None
        self.frames = []
        self.masks = []
        self.image = None
        self.mask = None
        self.pose_started_at = pygame.time.get_ticks()
        self.set_player_mode('fly')

        self.skin = skin

    @staticmethod
    def load_matched_frames(paths, reference, walking=False, scale=1.0):
        # Resize each source PNG once to its final size.
        # Measure visible sprite pixels to match the reference skin's overall silhouette.
        sources = []
        pixels = 0
        for path in paths:
            image = load_image(path).convert_alpha()
            bounds = image.get_bounding_rect(min_alpha=20)
            if not bounds.width or not bounds.height:
                raise ValueError(f"Sprite pose is empty: {path}")
            sprite = image.subsurface(bounds)
            sources.append(sprite)
            pixels += pygame.mask.from_surface(sprite).count()

        target = sum(pygame.mask.from_surface(frame).count() for frame in reference)
        if not pixels or not target:
            raise ValueError("Cannot calculate a scale from an empty sprite silhouette.")
        ratio = math.sqrt(target / pixels) * scale
        # Apply one shared ratio before centering each pose on a common canvas.
        scaled = []
        for sprite in sources:
            size = (max(1, round(sprite.get_width() * ratio)), max(1, round(sprite.get_height() * ratio)))
            scaled.append(pygame.transform.smoothscale(sprite, size))

        width = max(frame.get_width() for frame in scaled)
        height = max(frame.get_height() for frame in scaled)
        frames = []
        for frame in scaled:
            canvas = pygame.Surface((width, height), pygame.SRCALPHA)
            position = frame.get_rect(center=canvas.get_rect().center)
            if walking:
                position.bottom = height
            canvas.blit(frame, position)
            frames.append(canvas)
        return frames

    @staticmethod
    def load_walk_frames(folder, start_index=0):
        # Crop visible pixels, scale all poses uniformly, and align their feet
        # with the canvas bottom to keep animation hitboxes consistent.
        originals = []
        bounds = []
        for index in range(3):
            path = folder / f'walk_{start_index + index}.png'
            if not path.is_file():
                raise FileNotFoundError(f"Walking sprite not found: {path}. " "Add walk_0.png, walk_1.png, and walk_2.png " "to the selected skin folder.")
            image = load_image(path).convert_alpha()
            rect = image.get_bounding_rect(min_alpha=128)
            if not rect.width or not rect.height:
                raise ValueError(f"Walking sprite is empty: {path}")
            originals.append(image)
            bounds.append(rect)

        # Use the largest visible pose to determine one scale for the entire walk cycle.
        largest_w = max(rect.width for rect in bounds)
        largest_h = max(rect.height for rect in bounds)
        ratio = min(WALK_MAX_SIZE[0] / largest_w, WALK_MAX_SIZE[1] / largest_h)

        canvas_w = max(1, round(largest_w * ratio))
        canvas_h = max(1, round(largest_h * ratio))
        canvases = []
        for image, rect in zip(originals, bounds):
            cropped = image.subsurface(rect).copy()
            scaled_w = max(1, round(rect.width * ratio))
            scaled_h = max(1, round(rect.height * ratio))
            # Use scale instead of smoothscale to preserve the pixel-art style.
            scaled = pygame.transform.scale(cropped, (scaled_w, scaled_h))
            canvas = pygame.Surface((canvas_w, canvas_h), pygame.SRCALPHA)
            canvas.blit(scaled, scaled.get_rect(midbottom=(canvas_w // 2, canvas_h)))
            canvases.append(canvas)
        return canvases

    def get_rect(self):
        # Return the rectangle matching the current player image.
        return self.image.get_rect()

    def set_player_mode(self, mode, old_rect=None):
        # Switch movement poses while preserving the player's feet when a rect is supplied.
        # Return a rect sized for the new pose, or None during initialization.
        # Reject unsupported modes before switching the active frames and mask.
        if mode not in ('fly', 'walk'):
            raise ValueError(f"Unknown player movement mode: {mode}")
        if mode == self.mode:
            # A call without a rectangle resets the current pose for a new run.
            if old_rect is None:
                self.image = self.frames[0]
                self.mask = self.masks[0]
                self.pose_started_at = pygame.time.get_ticks()
            return old_rect

        self.mode = mode
        self.frames = self.fly_frames if mode == 'fly' else self.walk_frames
        self.masks = self.fly_masks if mode == 'fly' else self.walk_masks
        self.image = self.frames[0]
        self.mask = self.masks[0]
        self.pose_started_at = pygame.time.get_ticks()

        if old_rect is None:
            return None
        return self.image.get_rect(midbottom=old_rect.midbottom)

    def update_pose(self):
        # Select the animation frame and its matching collision mask.
        # Derive the frame index from elapsed time so animation is consistent across poses.
        elapsed = (pygame.time.get_ticks() - self.pose_started_at) / 1000
        if self.mode == 'walk':
            index = WALK_FRAME_SEQUENCE[int(elapsed * WALK_ANIMATION_FPS) % len(WALK_FRAME_SEQUENCE)]
        else:
            index = FRAME_SEQUENCE[int(elapsed * ANIMATION_FPS) % len(FRAME_SEQUENCE)]
        self.image = self.frames[index]
        self.mask = self.masks[index]

    @staticmethod
    def load_background(world):
        # Load the image once, then align its ground line with FLOOR.
        filename, horizon = PANORAMAS[world]
        source = load_image(BACKGROUND_FOLDER / filename).convert()
        w, h = source.get_size()
        width = 6 * WINDOWWIDTH  # Each panorama contains six scenes.

        # Cut the source in two at the horizon: landscape above, soil below.
        top = source.subsurface((0, 0, w, horizon))
        bottom = source.subsurface((0, horizon, w, h - horizon))

        # Stretch each part so the horizon lands exactly on FLOOR.
        background = pygame.Surface((width, WINDOWHEIGHT), 0, 24)
        background.blit(pygame.transform.smoothscale(top, (width, FLOOR)), (0, 0))
        background.blit(pygame.transform.smoothscale(bottom, (width, WINDOWHEIGHT - FLOOR)), (0, FLOOR))
        return background.convert()

    def draw_background(self, screen, world='meadow'):
        # Draw the world background before any other scene elements each frame.
        background = self.backgrounds[world]
        # Use one integer offset so the two background sections meet without a gap.
        x = int(self.background_offsets[world])
        width = screen.get_width()
        first = min(width, background.get_width() - x)
        screen.blit(background, (0, 0), (x, 0, first, background.get_height()))
        if first < width:
            screen.blit(background, (first, 0), (0, 0, width - first, background.get_height()))

    def reset_backgrounds(self):
        # Return every world panorama to its starting scroll position.
        self.background_offsets = dict.fromkeys(PANORAMAS, 0.0)

    def scroll_background(self, world, movement):
        # Advance one world's panorama and wrap when it reaches the end.
        width = self.backgrounds[world].get_width()
        offset = self.background_offsets[world] + movement * BACKGROUND_SCROLL_FACTOR
        self.background_offsets[world] = offset % width

    # visuals.5: Draw portals only in ordinary worlds.
    def draw_portal(self, screen, portal_x):
        # Draw the portal over its fog curtain.
        draw_fog(screen, portal_x - 20)
        screen.blit(self.portal_image, self.portal_image.get_rect(center=(round(portal_x + 26), 282)))

    def reset_jet(self):
        # Clear jet particles at the start of each run.
        self.coins = []
        self.jet_accumulator = 0.0

    def update_jet(self, player_rect, thrusting):
        # Create and advance jet particles once per frame.
        dt = 1 / FPS    # Fixed time step from settings.

        # Emit JET_RATE particles per second, up to JET_MAX.
        if thrusting:
            self.jet_accumulator += JET_RATE * dt
            while self.jet_accumulator >= 1 and len(self.coins) < JET_MAX:
                self.jet_accumulator -= 1
                life = random.uniform(*JET_LIFE)
                # Emit particles backward with varied spread and rotation; retain lifetime for shrinking.
                self.coins.append({'x': player_rect.left + JET_OFFSET_X, 'y': player_rect.centery + player_rect.height * JET_OFFSET_Y, 'vx': -random.uniform(*JET_SPEED), 'vy': random.uniform(*JET_SPREAD), 'life': life, 'initial': life, 'angle': random.uniform(0, math.tau)})
            if len(self.coins) >= JET_MAX:
                self.jet_accumulator = 0.0                # Prevent accumulation at the particle cap.

        # Integrate particle motion with Euler's method in seconds.
        for c in self.coins:
            c['vy'] += JET_GRAVITY * dt
            c['x'] += c['vx'] * dt
            c['y'] += c['vy'] * dt
            c['angle'] += 24 * dt     # About 0.4 radians per frame at 60 FPS.
            c['life'] -= dt

        # Remove expired particles and those that reach the floor.
        self.coins = [c for c in self.coins if c['life'] > 0 and c['y'] <= FLOOR]

    def draw_jet(self, screen):
        # Draw the jet particles.
        for c in self.coins:
            # Shrink particles in proportion to their remaining lifetime.
            h = max(3, round(10 * c['life'] / c['initial']))
            # Use |cos(angle)| to make each particle appear to spin.
            w = max(2, round(h * abs(math.cos(c['angle']))))
            rect = (round(c['x']), round(c['y']), w, h)
            pygame.draw.ellipse(screen, COIN_FILL, rect)
            pygame.draw.ellipse(screen, COIN_EDGE, rect, 1)

    def draw_bonus_aura(self, screen, rect, shield, beer, magnet=0.0):
        # Draw active bonus auras and effects behind any player skin.
        if not (shield or beer or magnet):
            return
        # Draw all effects on a temporary transparent layer behind the player.
        radius = max(rect.width, rect.height) // 2 + 6
        size = 2 * radius + 12
        centre = size // 2
        layer = pygame.Surface((size, size), pygame.SRCALPHA)
        # Use a distinct glow color for each active bonus combination.
        glow = (255, 170, 40) if beer else (72, 240, 119)
        if magnet:
            glow = (255, 52, 66)
        for inset, alpha in ((0, 35), (5, 50), (10, 68)):
            pygame.draw.circle(layer, (*glow, alpha), (centre, centre), radius - inset)
        if shield:
            pygame.draw.circle(layer, (96, 255, 142, 225), (centre, centre), radius, 3)
        if beer:
            # The bonus timer also drives the bubbles, so pausing freezes them.
            for index in range(8):
                phase = ((GUINNESS_TIME - beer) * 0.7 + index / 8) % 1
                side = 1 if index % 2 else -1
                x = centre + side * (radius * 0.78 + 4 * math.sin(phase * math.tau))
                y = centre + radius * (0.8 - 1.6 * phase)
                pygame.draw.circle(layer, (255, 214, 95, 230), (round(x), round(y)), 3 + index % 3, 1)
        if magnet:
            angle = (MAGNET_SECONDS - magnet) * 3
            for index in range(9):
                phase = angle + index * math.tau / 9
                x = round(centre + radius * math.cos(phase))
                y = round(centre + radius * math.sin(phase))
                pygame.draw.circle(layer, (235, 38, 51, 240), (x, y), 4)
                pygame.draw.circle(layer, (255, 189, 165, 255), (x, y), 2)
        screen.blit(layer, layer.get_rect(center=rect.center))

    def draw_player(self, screen, player_rect, shield=False, beer=0.0, magnet=0.0):
        # Draw active auras, jet particles, and the current player frame.
        self.draw_bonus_aura(screen, player_rect, shield, beer, magnet)
        self.draw_jet(screen)                  # Draw particles first so they appear behind the player.
        screen.blit(self.image, player_rect)

    # visuals.14: Create and draw animated goose sprites.
    def get_goose_rect(self, center_x, center_y):
        # Reuse the first frame's dimensions for the goose hitbox.
        return self.goose_frames[0].get_rect(center=(center_x, center_y))

    def draw_goose(self, screen, baddie):
        # Select and draw the goose frame based on its elapsed lifetime.
        index = int(baddie['age'] * GOOSE_FPS) % 2
        screen.blit(self.goose_frames[index], baddie['rect'])

    # Load obstacle images and collision masks.
    def load_obstacles(self):
        # Map each hazard kind to its source images, then create shared frames and masks.
        folder = ASSETS / 'obstacles'
        shooters_folder = ASSETS / 'shooters'

        self.obstacle_frames = {}
        self.obstacle_masks = {}

        # visuals.15: Keep asset paths here and sprite dimensions in settings.py.
        paths = {'barrel': [folder / 'wooden_barrel.png'], 'mug': [ASSETS / 'bonus' / 'beer_mug.png'], 'rock_floor': [folder / 'rock_spike_up.png'], 'rock_ceiling': [folder / 'rock_spike_down.png'], 'rock_horizontal': [folder / 'floating_platform.png'], 'rock_vertical': [folder / 'stone_wall.png'], 'rock_diagonal': [folder / 'stone_bridge.png'], 'cannon': [shooters_folder / 'bear_launcher.png'], 'flame': [shooters_folder / 'dragon_head.png'],}
        paths.update({'goose': [GOOSE_FRAMES_FOLDER / f'goose_{i}.png' for i in range(2)], 'red_goose': [GOOSE_FRAMES_FOLDER / f'red_goose_{i}.png' for i in range(2)], 'bat': [ASSETS / 'bats' / f'bat_{i}.png' for i in (1, 2)],})

        paths.update({f'fence_{i}': [folder / f'fence_{i}.png'] for i in range(len(FENCE_SIZES))})
        for key, filenames in paths.items():
            self.obstacle_frames[key] = load_frames(filenames, OBSTACLE_SIZES[key], trim=key not in LAUNCHERS)
        # Keep launcher source bounds so their muzzle anchors remain calibrated.
        self.goose_frames = self.obstacle_frames['goose']
        self.goose_mask = pygame.mask.from_surface(self.goose_frames[0])

        # Create a collision mask for each resized animation frame.
        for key, frames in self.obstacle_frames.items():
            self.obstacle_masks[key] = [pygame.mask.from_surface(image) for image in frames]

        # Hazard objects repeat these textures at a fixed height and scroll them.
        self.jet_images = {}

        for kind, filename in (('cannon', 'bear_laser.png'), ('flame', 'fire_ball.png'),):
            self.jet_images[kind] = load_image(str(shooters_folder / filename)).convert_alpha()

    # Draw an obstacle, its warning, and its projectile beam.
    def draw_obstacle(self, screen, obstacle):
        # Draw launcher warnings and beams before their launcher sprites.
        if obstacle.kind in ('cannon', 'flame'):
            mouth_x, mouth_y = obstacle.muzzle

            # Blink the firing line before the shot.
            if obstacle.age < JET_WARNING:
                locked = obstacle.age >= JET_WARNING - obstacle.lock_time
                # Blink while tracking, then keep the line visible after locking.
                if locked or int(obstacle.age * 8) % 2 == 0:
                    color = ((255, 205, 70) if obstacle.kind == 'cannon' else (255, 100, 45))

                    pygame.draw.line(screen, color, (0, mouth_y), (mouth_x, mouth_y), 2)

            # Draw the same surface used to create the collision mask.
            if obstacle.firing and obstacle.jet_surface is not None:
                screen.blit(obstacle.jet_surface, obstacle.jet_rect)

        # Draw the launcher over the end of its beam.
        # visuals.16: Fade a copy after firing without changing the shared image.
        if obstacle.kind in LAUNCHERS and obstacle.age >= JET_END:
            image = obstacle.image.copy()
            image.set_alpha(obstacle.opacity)
            screen.blit(image, obstacle.rect)
        else:
            screen.blit(obstacle.image, obstacle.rect)
