"""Organization capability UI and asynchronous transaction boundaries."""
import json,time,base64
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox,QDialog,QVBoxLayout,QLabel,QComboBox,QPushButton,QDialogButtonBox,QFormLayout,QSpinBox,QLineEdit,QCheckBox
from .shell_layout import ShellLayout
from .organization import LayoutTransaction,OrganizationSchedule,plan_layout,durable
from .settings import default_path,save
from .system_event_router import idle_seconds
from .transport import Transport,METHODS

# Coordinate API is verified separately. Physical delivery has not passed its
# acceptance gate, so neither manual nor scheduled requests may bypass it.
TRANSPORT_VALIDATED = False

class OrganizationService:
    def __init__(self,c):
        self.c=c;self.backend=ShellLayout();self.folder=(c.settings_path or default_path()).parent/'layouts'
        self.transaction=LayoutTransaction(self.folder/'transaction.json',self.backend)
        self.schedule=OrganizationSchedule(self.folder/'schedule.json')
        self.pool=ThreadPoolExecutor(max_workers=1,thread_name_prefix='Husky Shell coordinates')
        self.future=None;self.task='';self.status='Not checked';self.snapshot=None;self.plan=[];self.running=False;self.paused=False
        self.elapsed=0;self.current=None;self.next_schedule=0;self.closed=False
        self.transport=None;self.last_tick=time.monotonic();self.auto_request=False
        self.requested=False;self.previous_status=None
        try:self.excluded=json.loads((self.folder/'excluded.json').read_text())
        except (OSError,ValueError):self.excluded=[]
        self.timer=QTimer();self.timer.timeout.connect(self.tick);self.timer.start(250)

    def monitors(self):
        return [[s.name(),s.geometry().x(),s.geometry().y(),s.geometry().width(),s.geometry().height(),s.devicePixelRatio()] for s in self.c.app.screens()]
    def bounds(self):
        # Shell coordinates are native pixels; only permit the tested primary-origin configuration.
        if len(self.c.app.screens())!=1:raise ValueError('Real organization disabled for unverified multi-monitor Shell coordinate mapping')
        s=self.c.app.screens()[0];g=s.availableGeometry();d=s.devicePixelRatio()
        if g.x()!=0 or g.y()!=0:raise ValueError('Nonzero Shell origin requires calibration')
        return [[0,0,int(g.width()*d),int(g.height()*d)]]
    def eligible(self):
        if not TRANSPORT_VALIDATED:return False
        c=self.c;idle=idle_seconds()
        return c.desktop.native.desktop_visible and c.desktop.screen_on and not (c.hidden or c.paused or c.suppressed or c.desktop.locked or c.interactions.busy or (c.cognition.busy and not self.current)) and idle is not None and idle>8
    @property
    def owns_position(self):return bool(self.running and self.current and not self.paused and not self.c.cognition.route and self.eligible())
    def submit(self,name,fn):
        if self.future or self.closed:return False
        self.task=name;self.future=self.pool.submit(fn);return True
    def preview(self):
        self.submit('preview',self.backend.snapshot)
    def tick(self):
        if self.closed:return
        c=self.c
        self.timer.setInterval(16 if self.running else 1000)
        if hasattr(c,'organization_status') and self.previous_status!=self.status:
            c.organization_status.setText(self.status[:120]);self.previous_status=self.status
        if self.future and self.future.done():
            task=self.task;finished=self.future;self.future=None
            try:
                result=finished.result();self.status='Supported Shell coordinate interface'
                if task=='preview':
                    self.snapshot=result
                    if self.auto_request:
                        self.auto_request=False;self.prepare()
                    else:self.show_plan()
                elif task=='begin':self.running=True
                elif task=='commit':
                    c.desktop.prop.hide();self.current=None;self.elapsed=0
                    if self.transaction.data['status']=='complete':self.running=False;self.schedule.success(datetime.now());self.status='Organization complete'
                elif task=='undo':self.status='Original eligible positions restored'
                elif task=='exclude':
                    selected=[i['id'] for i in result['items'] if i.get('selected')]
                    self.excluded=sorted(set(self.excluded+selected));durable(self.folder/'excluded.json',self.excluded)
                    self.status='Selected icon excluded' if selected else 'No selected Shell item'
            except Exception as error:
                self.status=str(error);self.running=False;c.desktop.prop.hide()
                c.log.warning('organization unavailable/conflict; no automatic recovery')
        dt=min(.3,time.monotonic()-self.last_tick);self.last_tick=time.monotonic()
        if self.running and not self.future and not self.paused:
            if c.cognition.route:return
            if not self.eligible():
                c.desktop.prop.hide();return
            remaining=[m for m in self.transaction.data['plan'] if m['id'] not in self.transaction.data['completed']]
            if not remaining:self.running=False;return
            if self.current is None:
                self.current=remaining[0];self.elapsed=0
                item=next(i for i in self.transaction.data['snapshot']['items'] if i['id']==self.current['id'])
                if not item.get('image') or not c.desktop.prop.set_icon(base64.b64decode(item['image'])):
                    self.status='Shell icon bitmap unavailable; paused before mutation';self.running=False;return
                d=c.desktop.screen.devicePixelRatio()
                start=tuple(v/d for v in self.current['old']);end=tuple(v/d for v in self.current['target'])
                method=METHODS[len(self.transaction.data['completed'])%len(METHODS)]
                if method=='UPRIGHT_CARRY' and 'bipedal' not in c.library.clips:method='MOUTH_DRAG'
                self.transport=Transport(start,end,c.pet.size,method)
                # Do not teleport the pet to the item: require a feasible approach.
                from .navigation import jump,Move
                first=self.transport.pose(0).pet
                protection=c.cognition.protection()
                if not protection.valid(first):self.status='Unsafe approach; paused';self.running=False;return
                start_pet=(c.pet.x,c.pet.y)
                approach=jump(start_pet,first,protection)
                if abs(first[1]-start_pet[1])<3 and protection.clear_segment(start_pet,first):approach=Move('walk',start_pet,first,max(.2,abs(first[0]-start_pet[0])/95))
                if approach is None:self.status='Item beyond validated reach; paused without moving it';self.running=False;return
                c.cognition.route=[approach];c.cognition.elapsed=0;c.motion.cancel();return
            self.elapsed+=dt
            pose=self.transport.pose(self.elapsed)
            if not c.cognition.protection().valid(pose.pet):self.status='Transport path blocked; paused';self.running=False;c.desktop.prop.hide();return
            c.pet.x,c.pet.y=pose.pet;c.pet.facing=pose.facing;c.pet.vx=c.pet.vy=0
            c.controller.play(pose.action,True);c.pet.action=pose.action
            c.desktop.prop.move(round(pose.prop[0]-c.desktop.prop.width()/2),round(pose.prop[1]-c.desktop.prop.height()/2));c.desktop.prop.show()
            c.overlay.place();c.overlay.update()
            if self.elapsed>=self.transport.duration:
                monitors=self.monitors();self.submit('commit',lambda:self.transaction.commit_one(monitors))
        now=time.monotonic()
        if self.requested and not self.future and not self.running and self.eligible():
            self.requested=False;self.auto_request=True;self.preview()
        if now>=self.next_schedule:
            self.next_schedule=now+30
            if not self.running and not self.future and self.schedule.opportunity(datetime.now(),c.settings,self.eligible()):
                self.auto_request=True;self.preview()

    def prepare(self):
        if not TRANSPORT_VALIDATED:
            self.status='Preview only: physical transport acceptance gate has not passed';return
        if not self.eligible():self.requested=True;self.status='Waiting for an idle, visible, unlocked desktop';return
        try:self.plan=plan_layout(self.snapshot,self.bounds(),self.strategy(),self.excluded)
        except ValueError as e:self.status=str(e);return
        if not self.plan:self.status='No moves required';return
        if any(not i.get('image') for i in self.snapshot['items'] if any(m['id']==i['id'] for m in self.plan)):
            self.status='Stable Shell bitmap mapping unavailable';return
        monitors=self.monitors();self.submit('begin',lambda:self.transaction.begin(self.plan,monitors))

    def show_plan(self):
        try:self.plan=plan_layout(self.snapshot,self.bounds(),self.strategy(),self.excluded)
        except ValueError as e:self.status=str(e);return
        dialog=QDialog();dialog.setWindowTitle('Desktop organization — preview');layout=QVBoxLayout(dialog)
        layout.addWidget(QLabel(f'{len(self.plan)} proposed coordinate changes. Protected system icons stay in place.\nOnly coordinates change; original icons remain visible until final placement.\nNo icons have been moved. Unreachable or obstructed routes pause safely.'))
        for move in self.plan[:12]:layout.addWidget(QLabel(f"{move['old']} → {move['target']}"))
        close=QDialogButtonBox(QDialogButtonBox.StandardButton.Close);close.rejected.connect(dialog.reject);layout.addWidget(close)
        begin=QPushButton('Organize when desktop is idle');layout.addWidget(begin)
        begin.setEnabled(TRANSPORT_VALIDATED)
        if not TRANSPORT_VALIDATED:layout.addWidget(QLabel('Preview only in this release: physical transport acceptance is incomplete.'))
        begin.clicked.connect(lambda:(dialog.accept(),self.prepare()))
        self.c.dialogs.append(dialog);dialog.finished.connect(lambda _:self.c.dialogs.remove(dialog) if dialog in self.c.dialogs else None);dialog.show()
    def command(self,name):
        if name=='Preview Planned Layout':self.preview();return
        if name=='Organize Now':
            if not TRANSPORT_VALIDATED:self.status='Preview only: physical transport acceptance gate has not passed';self.preview();return
            self.requested=True;self.status='Waiting for an idle, visible, unlocked desktop';return
        if name=='Pause Organization':self.paused=not self.paused;self.c.desktop.prop.hide();return
        if name=='Cancel Organization':
            self.running=False;self.requested=False;self.c.desktop.prop.hide()
            if self.transaction.path.exists() and not self.future:self.transaction.cancel()
            return
        if name in ('Undo Last Organization','Restore Saved Layout'):
            if self.transaction.path.exists():
                monitors=self.monitors();self.submit('undo',lambda:self.transaction.undo(monitors))
            else:self.status='No saved transaction to restore'
            return
        if name=='Exclude Selected Icon':
            self.submit('exclude',self.backend.snapshot);return
        if name=='Organization Settings':self.settings_dialog()
    def strategy(self):
        value=self.c.settings.organization_strategy
        if value=='random':
            import random
            value=random.Random(datetime.now().date().isoformat()).choice(('grouped','uniform','edge'))
        return value
    def settings_dialog(self):
        c=self.c;dialog=QDialog();dialog.setWindowTitle('Organization settings');form=QFormLayout(dialog)
        enabled=QCheckBox();enabled.setChecked(c.settings.organization_enabled);form.addRow('Allow eligible opportunities',enabled)
        times=QLineEdit(c.settings.organization_times);form.addRow('Local times (HH:MM,HH:MM)',times)
        strategy=QComboBox();strategy.addItems(['grouped','uniform','edge','random']);strategy.setCurrentText(c.settings.organization_strategy);form.addRow('Layout',strategy)
        controls={}
        for key,label,low,high in [('organization_probability','Chance (%)',0,100),('organization_daily_limit','Daily maximum',1,2),('organization_grace_minutes','Grace (minutes)',0,60)]:
            spin=QSpinBox();spin.setRange(low,high);spin.setValue(getattr(c.settings,key));controls[key]=spin;form.addRow(label,spin)
        form.addRow(QLabel('Capability and transport gates always apply. No Windows scheduled task or startup change.'))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Save|QDialogButtonBox.StandardButton.Cancel);form.addRow(buttons);buttons.accepted.connect(dialog.accept);buttons.rejected.connect(dialog.reject)
        if dialog.exec():
            c.settings.organization_enabled=enabled.isChecked();c.settings.organization_times=times.text()
            c.settings.organization_strategy=strategy.currentText()
            for key,spin in controls.items():setattr(c.settings,key,spin.value())
            save(c.settings,c.settings_path)
    def close(self):
        self.closed=True;self.timer.stop();self.pool.shutdown(wait=False,cancel_futures=True)
