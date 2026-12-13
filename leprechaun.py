# Game entry point: menu, gameplay loop, HUD, and world transitions.
from math import ceil

import pygame
import random
import sys
from ui.game_strip import GameStrip
from pygame.locals import KEYDOWN, KEYUP, K_c, K_ESCAPE, K_p, K_SPACE, MOUSEBUTTONDOWN, QUIT
from gameplay.coins import CoinSpawner
from gameplay.bonus import BonusSpawner
from ui.menu import show_menu
from support.save_data import Profile
from uuid import uuid4
from ui.game_over import show_game_over
from settings import *
from gameplay.gravity import JetpackPhysics
from ui.visuals import Visuals
from gameplay.entities import Hazard
from gameplay.worlds import next_hazard, next_gate, other_world
from ui.transitions import Transition
from support.audio import Audio
from ui.pause_menu import show_pause
from ui.fortune_wheel import FortuneWheel

def terminate():
    # Close pygame cleanly before exiting the application.
    pygame.quit()
    sys.exit()

def main():
    # Initialize shared game services before entering the menu and run loops.
    # Set up pygame, the window, and the mouse cursor.
    pygame.init()
    mainClock = pygame.time.Clock()
    windowSurface = pygame.display.set_mode((WINDOWWIDTH, WINDOWHEIGHT))
    pygame.display.set_caption("Leprechaun Escape")
    pygame.mouse.set_visible(True)

    # Set up the fonts.
    bonus_font = pygame.font.Font(str(ASSETS / "fonts" / "tiny5_duo.ttf"), 22)

    # Keep music and sound-effect behavior inside the audio manager.
    audio = Audio()

    # Set up images.
    profile = Profile()
    visuals = Visuals(profile.active_skin)  # Load the selected skin's frames and masks.
    hud = GameStrip()
    # Provide the shared resources to all hazards.
    Hazard.configure(visuals.obstacle_frames, visuals.obstacle_masks, visuals.jet_images)

    topScore = profile.high_score
    last_score = profile.last_score
    sound_enabled = profile.sound_enabled
    open_main_menu = True
    gravity = JetpackPhysics()
    coins = CoinSpawner()
    bonuses = BonusSpawner()
    wheel = FortuneWheel()
    while True:
        # Play the main-menu track, including when returning from Game Over.
        if open_main_menu:
            audio.stop_game_over()
            audio.set_enabled(sound_enabled)
            audio.play("menu")
            sound_enabled = show_menu(windowSurface, high_score=topScore, last_score=last_score, sound_enabled=sound_enabled, profile=profile)
            pygame.mouse.set_pos((WINDOWWIDTH - 1, 0))

        # Apply the currently selected skin before starting the next run.
        visuals.set_skin(profile.active_skin)

        # Apply the SOUND ON/OFF choice made in the menu.
        audio.set_enabled(sound_enabled)
        audio.stop_game_over()

        # main.1: Reset the run and its starting world.
        run_id = uuid4().hex
        hazards = []
        world = 'meadow'
        distance = 0.0
        score = 0
        speed = START_SPEED
        gold_visits = 0         # Gold-world visits during this run.
        wheel_used = False      # Show the wheel at most once per run.

        # Time until hazards may spawn.
        danger_timer = 1.0
        safe_timer = 0.0

        # Start each new run with the player airborne.
        visuals.set_player_mode('fly')
        playerRect = visuals.get_rect()
        playerRect.center = (WINDOWWIDTH / 3 - 100, WINDOWHEIGHT / 2)
        gravity.reset(playerRect.centery)
        thrusting = False

        # Reset visual effects, coins, and HUD state.
        visuals.reset_backgrounds()
        visuals.reset_jet()
        coins.reset()
        coin_count = 0
        hud.reset()
        hud.pot_max = POT_REQUIRED

        bonuses.reset()

        gold_remaining = 0.0
        gold_return_world = random.choice(['meadow', 'cave', 'pub'])

        # Initialize portal state.
        next_portal = next_gate(distance)
        portal_x = None
        portal_destination = None
        transition = None

        audio.play(world)
        leave_action = None  # None continues the run; pause may choose "restart" or "menu".

        # main.2: Run the gameplay loop.
        while True:
            # Cap the loop to the configured frame rate and process input.
            mainClock.tick(FPS)

            # Use a fixed time step to preserve the existing physics.
            dt = 1 / FPS

            collision = False
            pause_requested = False

            for event in pygame.event.get():
                if event.type == QUIT:
                    terminate()

                # Check for a click on the HUD pause button.
                if event.type == MOUSEBUTTONDOWN and event.button == 1:
                    if hud.pause_rect.collidepoint(event.pos):
                        pause_requested = True

                if event.type == KEYDOWN:
                    if event.key == K_p:
                        pause_requested = True
                    if event.key == K_SPACE:
                        thrusting = True
                    if event.key == K_c and transition is None:
                        bonuses.activate('clover')

                if event.type == KEYUP:
                    if event.key == K_ESCAPE:
                        terminate()

                    if event.key == K_SPACE:
                        thrusting = False

            # Open the blocking pause menu; the game remains frozen while it is open.
            if pause_requested:
                thrusting = False
                audio.pause()
                choice = show_pause(windowSurface)
                audio.unpause()

                if choice != "resume":
                    leave_action = choice
                    break

            # main.3: Advance an active world transition.
            if transition is not None:

                # Change worlds when the curtain covers the screen.
                if transition.update(dt):
                    world = transition.destination
                    audio.play(world)

                # Finish the transition and prepare the next section.
                if transition.done:
                    transition = None
                    portal_destination = None

                    safe_timer = SAFE_SECONDS
                    danger_timer = 0.0

                    bonuses.clear()
                    if world == 'gold':
                        gold_visits += 1
                        bonuses.consume_pots()
                        hud.pot = 0
                        gold_remaining = GOLD_SECONDS
                        coins.timer = 0
                        next_portal = float('inf')
                    else:
                        next_portal = next_gate(distance)

            # main.4: Advance gameplay only when no transition is active.
            else:
                safe_timer = max(0.0, safe_timer - dt)

                if world == 'gold':
                    speed = GOLD_SPEED

                else:
                    speed = min(MAX_SPEED, START_SPEED + distance * SPEED_PER_METER)

                    distance += speed * dt * METERS_PER_PIXEL
                    score = int(distance)
                    profile.unlock_distance_skins(distance)

                visuals.scroll_background(world, speed * dt)

                # Update player animation and movement.
                # Space starts takeoff from the ground; mode changes preserve the feet position.
                inverted = bonuses.remaining('beer') > 0
                if (thrusting or inverted) and visuals.mode == 'walk':
                    playerRect = visuals.set_player_mode('fly', playerRect)
                    gravity.reset(playerRect.centery)

                playerRect.centery = gravity.update(thrusting, playerRect.height, inverted=inverted)

                # Switch to the standing pose only when the player's feet reach FLOOR.
                if (not inverted and not thrusting and playerRect.bottom >= FLOOR and gravity.velocity >= 0):
                    if visuals.mode != 'walk':
                        playerRect = visuals.set_player_mode('walk', playerRect)
                        playerRect.bottom = FLOOR
                        gravity.reset(playerRect.centery)

                # Update the collision mask along with the animation frame.
                visuals.update_pose()
                visuals.update_jet(playerRect, thrusting)

                # main.5: Move existing hazards and identify launchers that have not finished firing.
                launchers = [h for h in hazards if h.kind in ('cannon', 'flame') and h.age < JET_END]

                # Stop both launchers from tracking when two are active.
                if len(launchers) > 1:
                    for launcher in launchers:
                        launcher.tracking = False

                for obstacle in hazards:
                    obstacle.update(dt, speed, playerRect)

                # Remove hazards that have left the screen or finished firing.
                hazards = [obstacle for obstacle in hazards if not obstacle.offscreen()]

                # main.6: Update pickups and trigger an immediate rainbow transition when ready.
                bonuses.update(playerRect, visuals.mask, speed, hazards, dt, world, blocked=(portal_x is not None or (world != 'gold' and distance >= next_portal)))
                hud.pot = bonuses.pots
                hud.clover = bonuses.clover_status

                if world == 'gold':
                    gold_remaining = max(0.0, gold_remaining - dt)
                    gate_pending = gold_remaining <= 0
                    if gate_pending:
                        transition = Transition.rainbow(gold_return_world)
                        hazards.clear()
                        coins.reset()
                        bonuses.clear()
                elif bonuses.ready:
                    gold_return_world = world
                    transition = Transition.rainbow('gold')
                    portal_x = None
                    portal_destination = None
                    hazards.clear()
                    coins.reset()
                    bonuses.clear()
                    gate_pending = True
                else:
                    gate_pending = distance >= next_portal
                    if gate_pending and portal_x is None and not hazards:
                        portal_x = WINDOWWIDTH + 140
                        portal_destination = other_world(world)

                # main.7: Move the portal left toward the player.
                if portal_x is not None:
                    portal_x -= speed * dt

                    # Start the transition when the portal reaches the player.
                    if portal_x <= playerRect.centerx:
                        transition = Transition(portal_destination, start_x=portal_x - 20, portal_x=portal_x)

                        # The transition now draws the portal.
                        portal_x = None
                        coins.reset()
                        bonuses.clear()

                # main.8: Decide whether new hazards may spawn.
                can_spawn = (world != 'gold' and not gate_pending and portal_x is None and transition is None and safe_timer <= 0)

                if can_spawn:
                    danger_timer -= dt

                    if danger_timer <= 0:
                        obstacle = next_hazard(world, distance, hazards, speed,)

                        if obstacle is not None:
                            hazards.append(obstacle)

                            # Gradually reduce the delay between hazard spawns.
                            progress = min(1.0, distance / DENSITY_MAX_DISTANCE)

                            interval = (OBSTACLE_INTERVAL_START + (OBSTACLE_INTERVAL_MIN - OBSTACLE_INTERVAL_START) * progress)

                            danger_timer = max(OBSTACLE_INTERVAL_MIN, interval * random.uniform(0.9, 1.1))

                        else:
                            # Retry soon when no hazard candidate is allowed.
                            danger_timer = 0.10

                # main.9: Check collisions only outside transitions and safe periods.
                if transition is None and safe_timer <= 0 and not bonuses.invincible:
                    for obstacle in hazards:
                        if obstacle.collides_with(playerRect, visuals.mask):
                            collision = True
                            break
                # main.9b: Use the gold-world coin interval and apply active multipliers.
                if transition is None:
                    in_gold = world == 'gold'
                    gained = coins.update(playerRect, speed, hazards, blocked=gate_pending, dt=dt, interval=GOLD_COIN_INTERVAL if in_gold else COIN_INTERVAL, gold=in_gold, magnet=bonuses.remaining('magnet') > 0)
                    coin_count += gained * bonuses.coin_multiplier

                    # Play a sound when at least one coin is collected.
                    if gained > 0:
                        audio.play_pickup()

            # Render the scene in layers, placing the HUD above gameplay objects.
            # main.10: Draw the current world's background.
            visuals.draw_background(windowSurface, world)

            coins.draw(windowSurface)
            bonuses.draw(windowSurface)

            # Draw hazards and the player.
            for obstacle in hazards:
                visuals.draw_obstacle(windowSurface, obstacle)

            shield = bonuses.remaining('clover')
            beer = bonuses.remaining('beer')
            magnet = bonuses.remaining('magnet')
            visuals.draw_player(windowSurface, playerRect, shield=shield, beer=beer, magnet=magnet)

            # main.11: Draw the approaching portal.
            if portal_x is not None:
                visuals.draw_portal(windowSurface, portal_x)

            # main.12: Draw the transition over the scenery.
            if transition is not None:
                transition.draw(windowSurface, visuals.portal_image)

            # main.13: Draw the wooden HUD bar last.
            hud.draw(windowSurface, score, coin_count, max(topScore, score))

            # Stack active effects under the wooden HUD.
            text_y = CEILING + 3
            for remaining, label, color in ((magnet, "Magnet", (255, 104, 110)), (shield, "Shield", (110, 255, 145)), (beer, "Reverse gravity & double coins", (255, 199, 77)),):
                if remaining > 0:
                    message = f"{label}: {ceil(remaining)} s"
                    text = bonus_font.render(message, False, color)
                    shadow = bonus_font.render(message, False, (38, 26, 20))
                    box = text.get_rect(midtop=(WINDOWWIDTH // 2, text_y))
                    windowSurface.blit(shadow, box.move(2, 2))
                    windowSurface.blit(text, box)
                    text_y += bonus_font.get_linesize()

            # main.13b: Draw the gold timer; it remains frozen while paused.
            if world == 'gold' and transition is None:
                hud.draw_gold_timer(windowSurface, gold_remaining, GOLD_SECONDS)

            pygame.display.update()

            # main.14: End the run after a collision.
            if collision:
                audio.play_game_over()

                # Show the wheel once after the required number of Gold City visits.
                if gold_visits >= WHEEL_GOLD_VISITS_REQUIRED and not wheel_used:
                    wheel_used = True
                    thrusting = False
                    reward = wheel.run(windowSurface, mainClock)  # Blocks until the wheel result is resolved.
                    coin_count += reward['coins']

                    if reward['revive']:
                        hazards.clear()                          # Remove active hazards.
                        safe_timer = REVIVE_SAFE_SECONDS         # Block both spawns and collisions.
                        danger_timer = 1.0                       # Add a delay after the safe period ends.
                        gravity.reset(playerRect.centery)
                        if 'clover' in bonuses.definitions:
                            bonuses.collect('clover')            # Keep the HUD shield indicator visible.
                        audio.play(world)
                        continue

                topScore = max(topScore, score)
                break

        # Leaving from the pause menu skips the Game Over screen.
        if leave_action is not None:
            open_main_menu = leave_action == "menu"
            continue

        # Save the latest score and update the session record.
        last_score = score
        profile.finish_run(run_id, coin_count, score)
        topScore = max(topScore, score)

        # Show the game-over panel over the frozen game.
        action = show_game_over(windowSurface, score, topScore)

        # Choose whether to open the main menu before the next game.
        open_main_menu = action == "menu"   

if __name__ == "__main__":
    main()
