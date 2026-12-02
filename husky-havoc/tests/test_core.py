import json
import random
import tempfile
import unittest
from pathlib import Path
from husky_havoc.animation import Library, AnimationController
from husky_havoc.behaviour import Behaviour
from husky_havoc.model import Area, Character, Surface
from husky_havoc.personality import Personality
from husky_havoc.physics import Physics
from husky_havoc.settings import Settings, load, save

ROOT = Path(__file__).resolve().parents[1]


class SimulationTests(unittest.TestCase):
    def test_jump_lands_once(self):
        physics = Physics(); area = Area(-1920, -300, 1920, 1080)
        pet = Character(x=-900, y=780)
        physics.jump(pet)
        events = []; heights = []
        for _ in range(240):
            events.extend(physics.step(pet, area, 1 / 120, 60)); heights.append(pet.y)
        self.assertEqual(events.count("land"), 1)
        self.assertLess(min(heights), 700)
        self.assertEqual(pet.surface, Surface.BOTTOM)
        self.assertEqual(pet.y, 780)

    def test_long_random_simulation_remains_visible(self):
        rng = random.Random(4); physics = Physics(); pet = Character()
        area = Area(-1200, -400, 1200, 900)
        for tick in range(25000):
            if tick % 1000 == 0:
                area = Area(rng.randint(-2000, 1000), rng.randint(-600, 100), rng.randint(280, 2500), rng.randint(280, 1600))
                pet.size = rng.randint(64, 256)
            if tick % 250 == 0: physics.jump(pet)
            physics.step(pet, area, 1 / 120, rng.choice([-250, 0, 250]))
            left, right, top, bottom = physics.bounds(pet, area)
            self.assertTrue(left <= pet.x <= right)
            self.assertTrue(top <= pet.y <= bottom)

    def test_wall_climb_and_drop(self):
        pet = Character(x=55, y=600, surface=Surface.LEFT, vy=-90)
        physics = Physics(); area = Area(0, 0, 800, 600); events = []
        for _ in range(800): events.extend(physics.step(pet, area, 1 / 120))
        self.assertIn("hang", events)
        self.assertEqual(pet.surface, Surface.TOP)
        pet.surface = Surface.AIR
        for _ in range(300): physics.step(pet, area, 1 / 120)
        self.assertEqual(pet.surface, Surface.BOTTOM)

    def test_behaviour_cooldowns_and_history(self):
        behaviour = Behaviour(Personality.preset("Chaotic Husky"), 4)
        settings = Settings(); actions = set(behaviour.weights(settings, Surface.BOTTOM))
        previous = None; last = {}
        for now in range(0, 10000, 9):
            action = behaviour.choose(now, settings, Surface.BOTTOM, actions)
            if action:
                self.assertNotEqual(action, previous)
                if action in last: self.assertGreaterEqual(now - last[action], 50 if action == "backflip" else 18)
                previous = action; last[action] = now
        self.assertGreater(len(last), 7)

    def test_airborne_has_no_random_actions(self):
        behaviour = Behaviour(Personality.preset("Chaotic Husky"), 1)
        self.assertIsNone(behaviour.choose(50, Settings(), Surface.AIR, {"idle", "walk"}))

    def test_every_personality_parameter_changes_probabilities(self):
        from dataclasses import fields
        for field in fields(Personality):
            p = Personality.preset("Playful Husky")
            behaviour = Behaviour(p)
            before = behaviour.weights(Settings(), Surface.BOTTOM)
            setattr(p, field.name, 0)
            self.assertNotEqual(before, behaviour.weights(Settings(), Surface.BOTTOM), field.name)

    def test_settings_atomic_roundtrip_and_corruption(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "settings.json"
            settings = Settings(size=200, personality="Sleepy Husky", interaction=True)
            save(settings, path)
            self.assertEqual(load(path), settings)
            path.write_text('{"size": "bad", "speed": -2, "quiet": "yes"}')
            recovered = load(path)
            self.assertEqual(recovered.size, 128); self.assertEqual(recovered.speed, 1)
            self.assertTrue(recovered.quiet)
            path.write_text("broken")
            self.assertEqual(load(path), Settings())


class AnimationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library = Library(ROOT / "assets" / "manifest.json")

    def test_takeoff_event_and_noninterruptible_stunt(self):
        controller = AnimationController(self.library)
        self.assertTrue(controller.play("backflip"))
        self.assertFalse(controller.play("walk"))
        events = []
        for _ in range(100): events.extend(controller.advance(.016))
        self.assertEqual(events.count("takeoff"), 1)
        self.assertEqual(events.count("finished"), 1)
        self.assertTrue(controller.play("idle"))

    def test_loops_and_distinct_frame_content(self):
        from PIL import Image
        for clip in self.library.clips.values():
            images = [Image.open(self.library.root / f.path) for f in clip.frames]
            self.assertEqual(len({im.tobytes() for im in images}), len(images), clip.name)
            for image in images:
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
                bbox = image.getchannel("A").getbbox()
                self.assertGreater(bbox[0], 0); self.assertGreater(bbox[1], 0)
                self.assertLess(bbox[2], image.width); self.assertLess(bbox[3], image.height)

    def test_animation_clock_is_render_rate_independent(self):
        a = AnimationController(self.library); b = AnimationController(self.library)
        a.play("walk"); b.play("walk")
        for _ in range(60): a.advance(1 / 60)
        for _ in range(30): b.advance(1 / 30)
        self.assertEqual(a.index, b.index)
        self.assertAlmostEqual(a.elapsed, b.elapsed)


if __name__ == "__main__":
    unittest.main()
