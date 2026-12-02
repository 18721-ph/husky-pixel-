from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFormLayout, QSpinBox, QDoubleSpinBox, QComboBox, QCheckBox, QDialogButtonBox, QWidget)
from .settings import Settings
from .personality import PRESETS
from .animation import AnimationController
from dataclasses import replace

STYLE = """
QDialog { background: #101b29; color: #e7edf5; }
QLabel, QCheckBox { color: #dbe7f2; }
QLabel#title { font-size: 24px; font-weight: 700; color: #a9e4fc; }
QLabel#muted { color: #97aabe; }
QComboBox, QSpinBox, QDoubleSpinBox { background: #203246; color: #edf6ff;
 border: 1px solid #37506a; border-radius: 5px; padding: 5px; min-width: 150px; }
QPushButton { background: #284960; color: white; padding: 8px 16px; border-radius: 5px; }
QPushButton:hover { background: #376580; }
"""


class SettingsDialog(QDialog):
    def __init__(self, current, monitors, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Husky Havoc · Settings")
        self.setStyleSheet(STYLE)
        self.setMinimumWidth(460)
        layout = QVBoxLayout(self)
        title = QLabel("HUSKY HAVOC"); title.setObjectName("title")
        layout.addWidget(title)
        subtitle = QLabel("A little wild. Right at home."); subtitle.setObjectName("muted")
        layout.addWidget(subtitle)
        form = QFormLayout(); layout.addLayout(form)
        self.controls = {}
        self.original_settings = current
        for key, label, low, high in (("size", "Character size (px)", 64, 256),
                ("activity", "Activity (%)", 0, 100), ("stunts", "Stunt influence (%)", 0, 100)):
            control = QSpinBox(); control.setRange(low, high); control.setValue(getattr(current, key))
            form.addRow(label, control); self.controls[key] = control
        speed = QDoubleSpinBox(); speed.setRange(.25, 2); speed.setSingleStep(.1); speed.setValue(current.speed)
        form.addRow("Animation speed", speed); self.controls["speed"] = speed
        for key, label, choices in (("personality", "Personality", list(PRESETS)),
                ("monitor", "Monitor", ["primary"] + monitors.names()),
                ("edges", "Allowed edges", ["all", "bottom"]),
                ("fullscreen", "Fullscreen behaviour", ["hide", "pause", "continue"])):
            control = QComboBox(); control.addItems(choices); control.setCurrentText(getattr(current, key))
            form.addRow(label, control); self.controls[key] = control
        for key, label in (("cursor", "Notice nearby cursor"), ("interaction", "Enable petting and dragging"),
                ("roaming", "Roam between monitors"), ("quiet", "Quiet mode during fullscreen"),
                ("sound", "Soft petting / landing sounds"), ("startup", "Start with Windows (opt-in)")):
            control = QCheckBox(label); control.setChecked(getattr(current, key))
            form.addRow(control); self.controls[key] = control
        note = QLabel("Interaction off keeps every desktop click passing through.\nQuiet mode overrides fullscreen ‘continue’. Sounds are off by default.")
        note.setObjectName("muted"); note.setWordWrap(True); layout.addWidget(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel |
                                   QDialogButtonBox.StandardButton.RestoreDefaults)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(self.reset)
        layout.addWidget(buttons)

    def reset(self):
        defaults = Settings()
        for key, control in self.controls.items():
            value = getattr(defaults, key)
            if isinstance(control, QCheckBox): control.setChecked(value)
            elif isinstance(control, QComboBox): control.setCurrentText(value)
            else: control.setValue(value)

    def settings(self):
        data = {}
        for key, control in self.controls.items():
            if isinstance(control, QCheckBox): data[key] = control.isChecked()
            elif isinstance(control, QComboBox): data[key] = control.currentText()
            else: data[key] = control.value()
        return replace(self.original_settings, **data).validated()


class InteractionSettingsDialog(QDialog):
    """Separate controls reuse the existing style without resizing/redesigning the original dialog."""
    def __init__(self, current):
        super().__init__()
        self.current = current
        self.setWindowTitle("Husky Havoc · Interaction preferences")
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self); form = QFormLayout(); layout.addLayout(form)
        self.controls = {}
        for key, label in (("interaction", "Interactive mode (off = Ghost)"), ("chasing", "Playful cursor chasing"),
                           ("dragging", "Hold to pick up"), ("click_stunts", "Click-triggered stunts")):
            control = QCheckBox(label); control.setChecked(getattr(current, key)); form.addRow(control)
            self.controls[key] = control
        for key, label, low, high in (("cursor_sensitivity", "Cursor sensitivity (%)", 50, 200),
                ("petting_sensitivity", "Petting sensitivity (%)", 50, 200),
                ("interaction_frequency", "Spontaneous interaction (%)", 0, 100)):
            control = QSpinBox(); control.setRange(low, high); control.setValue(getattr(current, key))
            form.addRow(label, control); self.controls[key] = control
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)

    def settings(self):
        return replace(self.current, **{key: control.isChecked() if isinstance(control, QCheckBox) else control.value()
                                       for key, control in self.controls.items()}).validated()


class PreviewCanvas(QWidget):
    def __init__(self, renderer, controller):
        super().__init__()
        self.renderer, self.controller = renderer, controller
        self.setFixedSize(384, 300)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#203246"))
        for x in range(0, self.width(), 16):
            for y in range(0, self.height(), 16):
                if (x // 16 + y // 16) % 2:
                    painter.fillRect(x, y, 16, 16, QColor("#263b50"))
        painter.translate(64, 20)
        self.renderer.paint(painter, self.controller.frame, 256, 1)


class PreviewDialog(QDialog):
    def __init__(self, library, renderer):
        super().__init__()
        self.setWindowTitle("Husky Havoc · Animation Studio")
        self.setStyleSheet(STYLE)
        self.controller = AnimationController(library)
        layout = QVBoxLayout(self)
        title = QLabel("ANIMATION STUDIO"); title.setObjectName("title"); layout.addWidget(title)
        self.select = QComboBox(); self.select.addItems(library.clips); layout.addWidget(self.select)
        self.canvas = PreviewCanvas(renderer, self.controller); layout.addWidget(self.canvas)
        self.info = QLabel(); layout.addWidget(self.info)
        row = QHBoxLayout(); layout.addLayout(row)
        self.pause = QPushButton("Pause"); self.pause.setCheckable(True); row.addWidget(self.pause)
        step = QPushButton("Step frame"); row.addWidget(step); step.clicked.connect(self.step)
        compare = QPushButton('Locomotion comparisons'); layout.addWidget(compare)
        def open_comparison():
            from .locomotion_studio import LocomotionDialog
            dialog = LocomotionDialog(library, renderer, self); dialog.show()
        compare.clicked.connect(open_comparison)
        self.select.currentTextChanged.connect(lambda name: self.controller.play(name, True))
        self.timer = QTimer(self); self.timer.setInterval(16); self.timer.timeout.connect(self.tick); self.timer.start()

    def step(self):
        self.pause.setChecked(True)
        self.controller.index = (self.controller.index + 1) % len(self.controller.clip.frames)
        self.canvas.update()

    def tick(self):
        if not self.pause.isChecked():
            if self.controller.finished:
                self.controller.play(self.controller.clip.name, True)
            self.controller.advance(.016)
        self.info.setText(f"Frame {self.controller.index + 1}/{len(self.controller.clip.frames)} · "
                          f"{self.controller.frame.duration * 1000:.0f} ms · alpha / alignment review")
        self.canvas.update()

    def closeEvent(self, event):
        self.timer.stop()
        super().closeEvent(event)


class DesktopSettingsDialog(InteractionSettingsDialog):
    def __init__(self, current):
        QDialog.__init__(self)
        self.current = current
        self.setWindowTitle("Husky Havoc ? Desktop Awareness")
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self); form = QFormLayout(); layout.addLayout(form)
        self.controls = {}
        for key, label in (("dynamic_taskbar", "Dynamic taskbar ground"),
                ("desktop_mischief", "Desktop icon mischief"), ("virtual_icon_carrying", "Virtual icon carrying"),
                ("recycle_bin_comedy", "Recycle Bin comedy"), ("internet_watchdog", "Internet watchdog"),
                ("battery_guardian", "Battery guardian"), ("window_exploration", "Window-edge exploration"),
                ("semantic_avoidance", "Avoid active controls"), ("icon_parkour", "Desktop icon parkour"),
                ("usb_reactions", "Device arrival / removal reactions"), ("idle_reactions", "Idle and return reactions"),
                ("sound", "Sound effects")):
            control = QCheckBox(label); control.setChecked(getattr(current, key))
            form.addRow(control); self.controls[key] = control
        control = QSpinBox(); control.setRange(0, 100); control.setValue(current.environment_frequency)
        form.addRow("Environmental frequency (50 = medium)", control)
        self.controls["environment_frequency"] = control
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept); buttons.rejected.connect(self.reject); layout.addWidget(buttons)
