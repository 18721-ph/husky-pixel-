"""Isolated, deterministic comparisons; never captures the user's desktop."""
from PySide6.QtCore import QTimer
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QDialog,QVBoxLayout,QHBoxLayout,QComboBox,QPushButton,QLabel,QWidget
from .locomotion_lab import TurnSimulation,Scenario
from .turning import MODES


class ComparisonCanvas(QWidget):
    def __init__(self,library,renderer):
        super().__init__(); self.library=library; self.renderer=renderer
        self.setFixedSize(640,450); self.runs=[]; self.time=0

    def paintEvent(self,event):
        painter=QPainter(self); painter.fillRect(self.rect(),QColor('#203246'))
        for i,sim in enumerate(self.runs):
            row=min(sim.samples,key=lambda r:abs(r['timestamp']-self.time))
            top=i*225; floor=top+195
            painter.setPen(QColor('#597489')); painter.drawLine(0,floor,640,floor)
            painter.setPen(QColor('#dbe7f2'))
            painter.drawText(12,top+22,f"{sim.mode} · {MODES[sim.mode]} | {row['turning_phase']}")
            painter.drawText(12,top+43,f"{self.time:.2f}s | {row['velocity']:.1f}px/s | frame {row['frame_index']+1}")
            frame=self.library.clips[row['animation']].frames[row['frame_index']]
            painter.save(); painter.translate(round(row['position']-64),round(floor-116-(240-row['ground_anchor'])))
            self.renderer.paint(painter,frame,128,row['render_facing']); painter.restore()


class LocomotionDialog(QDialog):
    def __init__(self,library,renderer,parent=None):
        super().__init__(parent); self.setWindowTitle('Husky Havoc · Locomotion comparisons')
        self.library=library; self.time=0
        layout=QVBoxLayout(self); row=QHBoxLayout(); layout.addLayout(row)
        self.selectors=[]
        for default in ('A','G'):
            select=QComboBox()
            for key,name in MODES.items(): select.addItem(f'{key} — {name}',key)
            select.setCurrentIndex(list(MODES).index(default)); row.addWidget(select); self.selectors.append(select)
            select.currentIndexChanged.connect(self.reset)
        self.gait=QComboBox(); self.gait.addItems(['walk','trot','sprint']); self.gait.setCurrentText('trot')
        row.addWidget(self.gait); self.gait.currentTextChanged.connect(self.reset)
        self.canvas=ComparisonCanvas(library,renderer); layout.addWidget(self.canvas)
        controls=QHBoxLayout(); layout.addLayout(controls)
        self.pause=QPushButton('Pause'); self.pause.setCheckable(True); controls.addWidget(self.pause)
        self.rate=QComboBox(); self.rate.addItems(['1× real time','0.25× slow motion']); controls.addWidget(self.rate)
        step=QPushButton('Step 1/60 s'); step.clicked.connect(self.step); controls.addWidget(step)
        reset=QPushButton('Restart'); reset.clicked.connect(self.reset); controls.addWidget(reset)
        layout.addWidget(QLabel('128 logical px · approved sprites · approximate paw contacts · isolated scene'))
        self.timer=QTimer(self); self.timer.timeout.connect(self.tick); self.timer.start(16); self.reset()

    def reset(self,*args):
        if not hasattr(self,'canvas'): return
        self.time=0; self.canvas.runs=[TurnSimulation(self.library,s.currentData(),Scenario(width=640,height=240,gait=self.gait.currentText())).run() for s in self.selectors]
        self.canvas.time=0; self.canvas.update()

    def step(self):
        self.pause.setChecked(True); self.time+=1/60; self.canvas.time=self.time; self.canvas.update()

    def tick(self):
        if not self.pause.isChecked():
            self.time+=.016*(1 if self.rate.currentIndex()==0 else .25)
            if self.time>max(s.time for s in self.canvas.runs)+.8: self.time=0
        self.canvas.time=self.time; self.canvas.update()

    def closeEvent(self,event):
        self.timer.stop(); super().closeEvent(event)
