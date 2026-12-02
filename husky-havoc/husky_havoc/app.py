import argparse
import hashlib
import json
import logging
import sys
import time
from pathlib import Path
from PySide6.QtCore import QTimer, QLockFile, QStandardPaths, Qt, QUrl, QPoint
from PySide6.QtGui import QIcon, QCursor, QAction
from PySide6.QtWidgets import QApplication, QSystemTrayIcon, QMenu, QMessageBox
from .animation import Library, AnimationController
from .behaviour import Behaviour
from .model import Character, Surface
from .physics import Physics
from .personality import Personality
from .renderer import SpriteRenderer
from .overlay import Overlay
from .monitors import Monitors
from . import settings as preferences
from .windows import foreground_fullscreen, set_startup
from .ui import SettingsDialog, PreviewDialog
from .lifecycle import lifecycle_logger
from .interactions import InteractionController
from .desktop_awareness import DesktopAwareness
from .locomotion import Locomotion
from .visibility import VisibilityGuard
from .cognition import Cognition
from .organization_service import OrganizationService


def asset_root():
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1])) / "assets"


class Companion:
    def __init__(self, app, settings_path=None, seed=None):
        self.app = app
        self.settings_path = settings_path
        self.log = lifecycle_logger(settings_path or preferences.default_path())
        self.visibility_reason = None
        self.log.info("starting companion; persistent Qt event loop; independent overlay")
        self.settings = preferences.load(settings_path)
        self.library = Library(asset_root() / "manifest.json")
        from .additive_animation import load_additive
        load_additive(self.library,asset_root().parent/'additive-assets')
        self.controller = AnimationController(self.library)
        self.renderer = SpriteRenderer(self.library)
        self.monitors = Monitors()
        self.pet = Character(size=self.settings.size)
        self.physics = Physics()
        self.personality = Personality.preset(self.settings.personality)
        self.behaviour = Behaviour(self.personality, seed)
        self.area = self.monitors.area(self.settings.monitor)
        self.pet.x = self.area.x + self.area.width * .7
        self.pet.y = self.area.y + self.area.height
        self.overlay = Overlay(self.renderer, self.controller, self.pet)
        self.motion = Locomotion(self)
        self.overlay.set_interactive(self.settings.interaction)
        self.monitors.changed.connect(self.display_changed)
        self.paused = self.hidden = self.suppressed = self.dragging = False
        self.clock = 0.0
        self.effect_until = 0.0
        self.action_until = 0.0
        self.last = time.perf_counter()
        self.accumulator = 0.0
        self.dialogs = []
        self.last_paint = None
        self.sound = None
        self.interactions = InteractionController(self, app.doubleClickInterval() / 1000, seed)
        self.overlay.pointer_pressed.connect(self.pointer_press)
        self.overlay.pointer_released.connect(lambda x, y: self.interactions.release((x, y)))
        self.overlay.context_requested.connect(self.character_menu)
        self.overlay.capture_lost.connect(self.cancel_pointer_capture)
        self.make_tray()
        self.overlay.place(); self.overlay.show()
        self.timer = QTimer(); self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.tick); self.timer.start(33)
        self.environment_timer = QTimer(); self.environment_timer.timeout.connect(self.environment)
        self.environment_timer.start(1000)
        self.cursor_timer = QTimer()
        self.cursor_timer.timeout.connect(self.sample_cursor)
        self.cursor_timer.start(100)
        self.desktop = DesktopAwareness(self)
        self.visibility = VisibilityGuard(self)
        self.cognition = Cognition(self)
        self.organization = OrganizationService(self)

    def make_tray(self):
        icon = QIcon(str(asset_root() / "icon.png"))
        self.tray = QSystemTrayIcon(icon, self.app)
        self.tray.setToolTip("Husky Havoc · right-click for controls")
        self.menu = QMenu()
        self.pause_action = self.menu.addAction("Pause"); self.pause_action.setCheckable(True)
        self.pause_action.toggled.connect(self.set_paused)
        self.hide_action = self.menu.addAction("Hide"); self.hide_action.setCheckable(True)
        self.hide_action.toggled.connect(self.set_hidden)
        self.menu.addSeparator()
        self.menu.addAction("Settings…", self.open_settings)
        self.menu.addAction("Animation studio…", self.open_preview)
        self.menu.addAction("Return to taskbar", self.reset_position)
        self.mode_action = self.menu.addAction("Interactive mode (off = Ghost)")
        self.mode_action.setCheckable(True); self.mode_action.setChecked(self.settings.interaction)
        self.mode_action.toggled.connect(self.set_interactive)
        self.menu.addAction("Interaction preferences…", self.open_interaction_settings)
        self.menu.addAction("Desktop Awareness…", self.open_desktop_settings)
        self.desktop_pause = self.menu.addAction("Pause Desktop Interactions")
        self.desktop_pause.setCheckable(True)
        self.desktop_pause.toggled.connect(self.pause_desktop)
        organize=self.menu.addMenu('Desktop organization')
        self.organization_status=organize.addAction('Not checked');self.organization_status.setEnabled(False)
        for name in ('Organize Now','Preview Planned Layout','Pause Organization','Cancel Organization','Undo Last Organization','Restore Saved Layout','Exclude Selected Icon','Organization Settings'):
            organize.addAction(name,lambda checked=False,command=name:self.organization.command(command))
        self.menu.addAction('Move aside',lambda:self.cognition.relocate('single-click'))
        self.menu.addAction('Hide for 30 seconds',lambda:self.visibility.temporary_hide(30))
        self.menu.addSeparator()
        self.menu.addAction("Exit Husky Havoc", self.app.quit)
        self.tray.setContextMenu(self.menu); self.tray.show()
        self.tray.activated.connect(lambda reason: self.open_settings() if reason == QSystemTrayIcon.ActivationReason.DoubleClick else None)

    def set_paused(self, value):
        self.paused = value
        if value: self.interactions.cancel()
        self.pause_action.setText("Resume" if value else "Pause")
        self.last = time.perf_counter()
        if value and hasattr(self, 'desktop'): self.desktop.controller.cancel()

    def set_hidden(self, value):
        self.hidden = value
        if value: self.interactions.cancel()
        self.hide_action.setText("Show" if value else "Hide")
        self.environment()

    def environment(self):
        full = foreground_fullscreen(int(self.overlay.winId()))
        if hasattr(self,'visibility'):
            self.visibility.reconcile(full)
            if self.suppressed:
                self.interactions.cancel();self.desktop.controller.cancel()
            self.display_changed()
            return
        mode = self.settings.fullscreen
        self.suppressed = full and (self.settings.quiet or mode != "continue")
        hide = self.hidden or (full and (mode == "hide" or self.settings.quiet))
        if hasattr(self, 'desktop') and self.desktop.locked:
            hide = True; self.suppressed = True
        reason = "user-hidden" if self.hidden else ("fullscreen-hidden" if hide else ("fullscreen-paused" if self.suppressed else "visible"))
        if reason != self.visibility_reason:
            self.log.info("visibility=%s", reason)
            self.visibility_reason = reason
        if self.overlay.isVisible() == hide:
            self.overlay.setVisible(not hide)
        if self.suppressed: self.interactions.cancel()
        if (hide or self.suppressed) and hasattr(self, 'desktop'): self.desktop.controller.cancel()
        self.display_changed()

    def sample_cursor(self):
        if self.paused or self.hidden or self.suppressed or not (self.settings.cursor or self.settings.interaction):
            self.cursor_timer.setInterval(250); return
        point = QCursor.pos()
        local = self.overlay.mapFromGlobal(point)
        hit = self.overlay.alpha_hit(local.x(), local.y())
        pet_zone = 24 + self.pet.size * .15 <= local.y() <= 24 + self.pet.size * .72
        self.interactions.sample((point.x(), point.y()), hit, pet_zone)
        near = abs(point.x() - self.pet.x) + abs(point.y() - self.pet.y) < self.pet.size * 4
        self.cursor_timer.setInterval(16 if self.dragging or self.interactions.gestures.clicks else (100 if near or self.interactions.gestures.press_at is not None else 250))

    def cancel_pointer_capture(self):
        # Normal button release also drops native capture; keep completed click groups.
        if self.dragging or self.interactions.gestures.press_at is not None:
            self.interactions.cancel()

    def pointer_press(self, x, y):
        if hasattr(self,'organization') and self.organization.running:
            self.organization.paused=True;self.desktop.prop.hide()
        if hasattr(self, 'desktop') and self.desktop.controller.busy: self.desktop.controller.cancel()
        self.interactions.press((x,y))

    def set_interactive(self, value):
        previous = self.settings.interaction
        self.settings.interaction = value
        try:
            preferences.save(self.settings, self.settings_path)
        except OSError as error:
            self.settings.interaction = previous
            self.mode_action.blockSignals(True); self.mode_action.setChecked(previous); self.mode_action.blockSignals(False)
            QMessageBox.warning(None, "Could not save preferences", str(error)); return
        self.interactions.cancel()
        self.overlay.set_interactive(value)
        self.overlay.releaseMouse()

    def character_menu(self, x, y):
        if self.paused or self.hidden or self.suppressed: return
        menu = QMenu(self.overlay)
        for command in ('Move aside','Go away','Sit','Stay','Lie down','Stand','Stretch','Follow temporarily','Two-legged stunt','Desktop parkour','Hide for 30 seconds'):
            action=menu.addAction(command,lambda checked=False,name=command:self.cognition.command(name))
            if command=='Two-legged stunt' and 'bipedal' not in self.library.clips:action.setEnabled(False)
        menu.addAction("Perform random stunt", lambda: self.interactions.request("double"))
        menu.addAction("Play", lambda: self.interactions.request("play"))
        menu.addAction("Rest", lambda: self.interactions.request("rest"))
        menu.addAction("Return to screen edge", self.reset_position)
        menu.addAction("Ghost mode", lambda: self.mode_action.setChecked(False))
        menu.addAction("Settings…", self.open_settings)
        menu.exec(QPoint(round(x), round(y)))
        menu.deleteLater()

    def open_interaction_settings(self):
        from .ui import InteractionSettingsDialog
        dialog = InteractionSettingsDialog(self.settings)
        if dialog.exec():
            updated = dialog.settings()
            try: preferences.save(updated, self.settings_path)
            except OSError as error:
                QMessageBox.warning(None, "Could not save preferences", str(error)); return
            self.settings = updated
            self.interactions.cancel()
            self.overlay.set_interactive(updated.interaction)
            self.mode_action.blockSignals(True); self.mode_action.setChecked(updated.interaction); self.mode_action.blockSignals(False)

    def display_changed(self):
        if hasattr(self, 'desktop'):
            self.desktop.refresh_monitor(); self.desktop.apply_geometry()
        else: self.area = self.monitors.area(self.settings.monitor)
        if (not hasattr(self, 'desktop') or not self.desktop.controller.position_owned) and not (hasattr(self,'cognition') and self.cognition.owns_position) and not (hasattr(self,'organization') and self.organization.owns_position):
            self.physics.rescue(self.pet, self.area)
        self.overlay.place()

    def reset_position(self):
        if hasattr(self,'cognition'):self.cognition.cancel();self.cognition.resting=False
        self.motion.cancel()
        if hasattr(self, 'desktop'): self.desktop.controller.cancel()
        self.physics.surfaces.support = None
        if hasattr(self, "interactions"): self.interactions.cancel()
        self.pet.surface = Surface.BOTTOM
        self.pet.vx = self.pet.vy = 0
        self.pet.x = self.area.x + self.area.width / 2
        self.start_action("idle", True)
        self.display_changed()

    def start_action(self, action, force=False):
        if action == 'turn' and self.motion.core.mode != 'A':
            self.request_direction(-self.pet.facing)
            return
        if self.motion.busy:
            if action in ('fall', 'land', 'climb'):
                self.motion.cancel()
            else:
                return
        if action not in self.library.clips:
            return
        if not self.controller.play(action, force):
            return
        self.pet.action = action
        self.action_until = self.clock + self.behaviour.rng.uniform(3, 8)
        if action == "fall":
            self.pet.surface, self.pet.vy = Surface.AIR, 0
        elif action == "climb":
            left, right, _, _ = self.physics.bounds(self.pet, self.area)
            self.pet.surface = Surface.LEFT if self.pet.x - left < right - self.pet.x else Surface.RIGHT
            self.pet.facing = -1 if self.pet.surface == Surface.LEFT else 1
            self.pet.vx, self.pet.vy = 0, -90
            self.physics.rescue(self.pet, self.area)

    def sound_event(self, name):
        if not self.settings.sound or self.suppressed:
            return
        try:
            from PySide6.QtMultimedia import QSoundEffect
            if self.sound is None:
                self.sound = QSoundEffect()
                self.sound.setVolume(.12)
            self.sound.setSource(QUrl.fromLocalFile(str(asset_root() / "sounds" / f"{name}.wav")))
            self.sound.play()
        except Exception:
            logging.exception("Optional sound unavailable")

    def request_direction(self, direction):
        return self.motion.request(direction)

    def tick(self):
        now = time.perf_counter(); dt = min(.1, now - self.last); self.last = now
        if self.paused or self.hidden or self.suppressed:
            self.timer.setInterval(250); self.accumulator = 0
            return
        self.clock += dt
        self.personality.evolve(dt, self.pet.action in ("sit", "sleep"))
        self.cognition.advance(dt)
        if not self.cognition.busy and not self.organization.running:
            self.interactions.advance(dt)
            self.desktop.controller.advance(dt)
        events = self.motion.animation_events(dt)
        if "takeoff" in events and not self.cognition.owns_position:
            self.physics.jump(self.pet, 490 if self.pet.action == "backflip" else 400)
        speeds = {"walk": 45, "trot": 95, "sprint": 220, "jump": 65, "backflip": -45}
        target = speeds.get(self.pet.action, 0) * self.pet.facing
        if self.pet.action=='bipedal' and 12<=self.controller.index<=15:
            target=18*self.pet.size/128*self.pet.facing
            if not self.cognition.protection().valid((self.pet.x+target*.4,self.pet.y)):target=0
        if self.motion.core.mode != 'A' and self.pet.action in ('walk', 'trot', 'sprint'):
            target *= self.pet.size / 128 * self.settings.speed
        if self.interactions.preparing_hold: target = 0
        stationary = self.pet.surface == Surface.BOTTOM and abs(self.pet.vx) < .1 and target == 0 and not self.motion.busy
        self.accumulator = 0 if stationary else self.accumulator + dt
        while self.accumulator >= 1 / 120:
            self.accumulator -= 1 / 120
            if self.cognition.owns_position or self.organization.owns_position:continue
            controlled = self.motion.step(1 / 120, target, self.desktop.controller.position_owned)
            if not self.dragging and not self.desktop.controller.position_owned:
                for event in self.physics.step(self.pet, self.area, 1 / 120, target, horizontal_controlled=controlled):
                    if event == "land":
                        self.start_action("land", True)
                        self.overlay.effect = "·  ·"; self.effect_until = self.clock + .4
                        self.sound_event("land")
                    elif event == "hang":
                        self.start_action("hang", True)
                        self.behaviour.next_at = self.clock + 5
                    elif event == "wall" and self.pet.surface == Surface.BOTTOM:
                        if self.interactions.busy:
                            if self.pet.action != "land" and self.controller.clip.interruptible:
                                self.start_action("turn", True)
                        elif self.settings.roaming and len(self.monitors.names()) > 1:
                            names = self.monitors.names()
                            current = self.monitors.screen(self.settings.monitor).name()
                            self.settings.monitor = names[(names.index(current) + 1) % len(names)]
                            self.area = self.monitors.area(self.settings.monitor)
                            self.pet.x = self.area.x + self.pet.size
                            self.physics.rescue(self.pet, self.area)
                        elif self.settings.edges == "all" and "climb" in self.library.clips and self.behaviour.rng.random() < .25:
                            self.start_action("climb", True)
                        else:
                            self.start_action("turn", True)
        if self.controller.finished and not self.motion.busy and not self.cognition.owns_position:
            if self.pet.surface == Surface.AIR:
                self.start_action("fall", True)
            elif self.pet.action == "sit":
                pass  # Hold seated end pose until next autonomous choice.
            else:
                self.start_action(self.controller.clip.recovery, True)
        if self.pet.action in ("walk", "trot", "sprint") and self.clock >= self.action_until and not self.desktop.controller.busy and not self.motion.busy:
            self.start_action("idle")
        if self.clock >= self.behaviour.next_at and not self.interactions.busy and not self.desktop.controller.busy and not self.motion.busy and not self.cognition.busy and not self.organization.running and (self.controller.clip.interruptible or self.controller.finished):
            left, right, _, _ = self.physics.bounds(self.pet, self.area)
            action = self.behaviour.choose(self.clock, self.settings, self.pet.surface, self.library.clips,
                                           min(self.pet.x - left, right - self.pet.x) < 20)
            if action:
                self.start_action(action)
        if self.clock > self.effect_until:
            self.overlay.effect = "z Z" if self.pet.action == "sleep" else ""
        self.overlay.place()
        paint_key = (self.controller.frame.path, self.pet.size, self.pet.facing, self.overlay.effect)
        if paint_key != self.last_paint:
            self.overlay.update()
            self.last_paint = paint_key
        active = self.pet.surface != Surface.BOTTOM or abs(self.pet.vx) > 1 or self.desktop.controller.position_owned or self.motion.busy or bool(self.cognition.route)
        self.timer.setInterval(16 if active else (100 if self.pet.action == "sleep" else 83))

    def drag(self, x, y):
        self.dragging = True
        self.pet.x, self.pet.y = x, y
        self.pet.surface = Surface.AIR
        self.pet.vx = self.pet.vy = 0
        self.start_action("fall", True)
        self.physics.rescue(self.pet, self.area)

    def release(self):
        self.dragging = False
        self.pet.surface = Surface.AIR
        self.pet.vy = 0

    def petting(self):
        self.personality.pet()
        self.overlay.effect = "♥"; self.effect_until = self.clock + 2
        if self.pet.surface == Surface.BOTTOM:
            self.start_action("sit")
        self.sound_event("pet")

    def open_settings(self):
        dialog = SettingsDialog(self.settings, self.monitors)
        if dialog.exec():
            updated = dialog.settings()
            try:
                if updated.startup != self.settings.startup:
                    set_startup(updated.startup)
                preferences.save(updated, self.settings_path)
            except OSError as error:
                QMessageBox.warning(None, "Could not save preferences", str(error))
                return
            if updated.personality != self.settings.personality:
                self.personality = Personality.preset(updated.personality)
                self.behaviour.personality = self.personality
            self.settings = updated
            self.interactions.cancel()
            self.mode_action.blockSignals(True); self.mode_action.setChecked(updated.interaction); self.mode_action.blockSignals(False)
            self.pet.size = updated.size
            self.renderer.cache.clear()
            self.overlay.set_interactive(updated.interaction)
            if updated.edges == "bottom":
                self.reset_position()
            self.display_changed(); self.environment()

    def open_preview(self):
        dialog = PreviewDialog(self.library, self.renderer)
        self.dialogs.append(dialog)
        dialog.finished.connect(lambda _: self.dialogs.remove(dialog) if dialog in self.dialogs else None)
        dialog.show()

    def shutdown(self):
        self.organization.close()
        self.cognition.close()
        self.motion.close()
        self.log.info("application shutdown requested")
        self.timer.stop(); self.environment_timer.stop()
        self.cursor_timer.stop()
        self.interactions.cancel()
        self.desktop.close()
        self.tray.hide(); self.overlay.close()

    def pause_desktop(self, value):
        self.desktop.controller.paused = value
        self.desktop.controller.cancel(); self.desktop.inbox.pending.clear()
        self.desktop.apply_geometry()

    def open_desktop_settings(self):
        from .ui import DesktopSettingsDialog
        dialog = DesktopSettingsDialog(self.settings)
        if dialog.exec():
            updated = dialog.settings()
            try: preferences.save(updated, self.settings_path)
            except OSError as error:
                QMessageBox.warning(None, 'Could not save preferences', str(error)); return
            self.settings = updated
            self.desktop.controller.cancel(); self.desktop.inbox.pending.clear()
            self.desktop.next_icons = self.desktop.next_network = 0
            self.display_changed()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--smoke-seconds", type=float, default=0)
    parser.add_argument("--settings", type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument('--turning-mode', choices=['A','G'], default='G', help='A: original control; G: predictive hybrid')
    parser.add_argument('--locomotion-trace', type=Path, help='Optional diagnostic CSV; disabled by default')
    parser.add_argument("--foreground", action="store_true", help="Keep source launch attached for diagnostics")
    parser.add_argument("--diagnostic-instance", default="", help=argparse.SUPPRESS)
    args = parser.parse_args()
    app = QApplication(sys.argv[:1]); app.setApplicationName("Husky Havoc")
    app.setQuitOnLastWindowClosed(False)
    suffix = "-" + hashlib.sha256(args.diagnostic_instance.encode()).hexdigest()[:12] if args.diagnostic_instance else ""
    lock_path = Path(QStandardPaths.writableLocation(QStandardPaths.StandardLocation.TempLocation)) / f"husky-havoc{suffix}.lock"
    lock = QLockFile(str(lock_path))
    if not lock.tryLock(100):
        return 0
    if not QSystemTrayIcon.isSystemTrayAvailable() and not args.smoke_seconds:
        QMessageBox.critical(None, "System tray unavailable", "Husky Havoc needs the system tray for reliable controls and exit.")
        return 1
    companion = Companion(app, args.settings, args.seed)
    companion.motion.core.mode = args.turning_mode
    if args.locomotion_trace: companion.motion.enable_trace(args.locomotion_trace)
    app.aboutToQuit.connect(companion.shutdown)
    if args.preview: companion.open_preview()
    if args.smoke_seconds: QTimer.singleShot(int(args.smoke_seconds * 1000), app.quit)
    return app.exec()
