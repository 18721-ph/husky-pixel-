"""Durable coordinate-only transactions, conflict-safe undo, and local opportunities."""
import json,os,random,math
from pathlib import Path
from datetime import datetime,timedelta

def durable(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.pending')
    with temp.open('w',encoding='utf-8') as f:json.dump(data,f,indent=2);f.flush();os.fsync(f.fileno())
    os.replace(temp,path)

def positions(snapshot):return {i['id']:(i['x'],i['y']) for i in snapshot['items']}

def plan_layout(snapshot,bounds,strategy='grouped',excluded=()):
    if snapshot['autoArrange']:raise ValueError('Auto arrange is enabled')
    sx,sy=snapshot['spacingX'],snapshot['spacingY']
    if sx<16 or sy<16:raise ValueError('Unknown grid spacing')
    items=snapshot['items'];fixed=[i for i in items if i['protectedItem'] or i['id'] in excluded]
    eligible=[i for i in items if i not in fixed]
    if strategy=='grouped':eligible.sort(key=lambda i:(i['kind'],i['id']))
    else:eligible.sort(key=lambda i:i['id'])
    slots=[]
    for left,top,right,bottom in bounds:
        for x in range(math.ceil(left/sx)*sx+sx//2,int(right-sx//2),sx):
            for y in range(math.ceil(top/sy)*sy+sy//2,int(bottom-sy//2),sy):
                if all(abs(x-i['x'])>=sx or abs(y-i['y'])>=sy for i in fixed):slots.append((x,y))
    if strategy=='edge':slots.sort(key=lambda p:min(min(abs(p[0]-b[0]),abs(p[0]-b[2]),abs(p[1]-b[1]),abs(p[1]-b[3])) for b in bounds))
    if len(slots)<len(eligible):raise ValueError('Insufficient safe nonoverlapping grid slots')
    result={i['id']:list(p) for i,p in zip(eligible,slots)}
    # Sequential transport cannot place on an item that has not moved yet.
    current=positions(snapshot);pending=dict(result);ordered=[]
    while pending:
        progress=False
        for identity,target in list(pending.items()):
            if tuple(target)==current[identity]:del pending[identity];progress=True;continue
            if all(k==identity or abs(target[0]-v[0])>=sx or abs(target[1]-v[1])>=sy for k,v in current.items()):
                ordered.append({'id':identity,'old':list(current[identity]),'target':target})
                current[identity]=tuple(target);del pending[identity];progress=True
        if not progress:raise ValueError('Layout requires a blocked swap; choose a layout with free staging space')
    return ordered

class LayoutTransaction:
    def __init__(self,path,backend):self.path=Path(path);self.backend=backend;self.data=None
    def begin(self,plan,monitors):
        if self.path.exists():
            old=json.loads(self.path.read_text())
            if old.get('status') not in ('complete','undone','cancelled'):raise ValueError('Resolve the existing partial transaction first')
            durable(self.path.with_name('previous-layout.json'),old)
        snap=self.backend.snapshot()
        if snap['autoArrange']:raise ValueError('Auto arrange is enabled')
        current=positions(snap)
        if any(current.get(m['id'])!=tuple(m['old']) for m in plan):raise ValueError('Plan is stale')
        identities=set();simulated=dict(current);protected={i['id'] for i in snap['items'] if i['protectedItem']}
        for move in plan:
            identity=move['id'];target=move['target']
            if identity in identities or identity in protected:raise ValueError('Duplicate or protected identity')
            identities.add(identity)
            if len(target)!=2 or any(type(v) is not int for v in target):raise ValueError('Invalid coordinates')
            if not any(m[1]<=target[0]<m[1]+m[3]*m[5] and m[2]<=target[1]<m[2]+m[4]*m[5] for m in monitors):raise ValueError('Destination outside monitor geometry')
            if any(k!=identity and abs(target[0]-p[0])<snap['spacingX'] and abs(target[1]-p[1])<snap['spacingY'] for k,p in simulated.items()):raise ValueError('Destination overlaps another icon')
            simulated[identity]=tuple(target)
        self.data={'version':1,'status':'prepared','monitors':monitors,'snapshot':snap,'plan':plan,'completed':[],
                   'pending':None,'created':datetime.now().isoformat(),'expected':{k:list(v) for k,v in current.items()}}
        durable(self.path,self.data)
    def load(self):
        self.data=json.loads(self.path.read_text());return self.data
    def validate(self,monitors):
        if self.data is None:self.load()
        if self.data['monitors']!=monitors:raise ValueError('Monitor configuration changed')
        snap=self.backend.snapshot()
        if snap['autoArrange'] or snap['view']!=self.data['snapshot']['view']:raise ValueError('Shell view changed')
        if positions(snap)!={k:tuple(v) for k,v in self.data['expected'].items()}:raise ValueError('Desktop changed externally; automatic recovery is disabled')
        return snap
    def commit_one(self,monitors):
        self.validate(monitors)
        remaining=[m for m in self.data['plan'] if m['id'] not in self.data['completed']]
        if not remaining:return False
        move=remaining[0];self.data['pending']=move;self.data['pending_kind']='move';self.data['status']='committing';durable(self.path,self.data)
        self.backend.position(move['id'],move['old'],move['target'])
        if positions(self.backend.snapshot()).get(move['id'])!=tuple(move['target']):raise ValueError('Position verification failed')
        self.data['expected'][move['id']]=move['target'];self.data['completed'].append(move['id']);self.data['pending']=None
        self.data['status']='complete' if len(self.data['completed'])==len(self.data['plan']) else 'paused';durable(self.path,self.data)
        return True
    def recover(self,monitors):
        self.load();pending=self.data['pending']
        if pending:
            snap=self.backend.snapshot();actual=positions(snap);before={k:tuple(v) for k,v in self.data['expected'].items()}
            after=dict(before);after[pending['id']]=tuple(pending['target'])
            if actual==after:
                self.data['expected'][pending['id']]=pending['target']
                if self.data.get('pending_kind')=='undo':
                    if pending['id'] in self.data['completed']:self.data['completed'].remove(pending['id'])
                elif pending['id'] not in self.data['completed']:self.data['completed'].append(pending['id'])
            elif actual!=before:raise ValueError('Recovery conflict; newer user layout preserved')
            self.data['pending']=None;self.data['status']='paused';durable(self.path,self.data)
        self.validate(monitors);self.data['status']='paused';durable(self.path,self.data)
        return self.data
    def undo(self,monitors):
        self.recover(monitors)
        for move in reversed(self.data['plan']):
            if move['id'] not in self.data['completed']:continue
            self.validate(monitors)
            self.data['pending']={'id':move['id'],'old':move['target'],'target':move['old']};self.data['pending_kind']='undo';self.data['status']='undoing';durable(self.path,self.data)
            self.backend.position(move['id'],move['target'],move['old'])
            if positions(self.backend.snapshot()).get(move['id'])!=tuple(move['old']):raise ValueError('Undo verification failed')
            self.data['expected'][move['id']]=move['old'];self.data['completed'].remove(move['id']);self.data['pending']=None;durable(self.path,self.data)
        self.data['status']='undone';durable(self.path,self.data)
    def cancel(self):
        if self.data is None:self.load()
        self.data['status']='cancelled';durable(self.path,self.data)

class OrganizationSchedule:
    def __init__(self,path,seed=719):
        self.path=Path(path)
        try:self.state=json.loads(self.path.read_text())
        except (OSError,ValueError):self.state={'day':'','count':0,'evaluated':{},'last_success':None,'seed':seed}
    def opportunity(self,now,settings,eligible):
        day=now.date().isoformat()
        if self.state['day']!=day:self.state.update(day=day,count=0,evaluated={})
        if not settings.organization_enabled or self.state['count']>=settings.organization_daily_limit:return False
        for clock in settings.organization_times.split(','):
            moment=datetime.combine(now.date(),datetime.strptime(clock,'%H:%M').time());key=day+'T'+clock
            if moment<=now<=moment+timedelta(minutes=settings.organization_grace_minutes) and key not in self.state['evaluated']:
                if not eligible:return False
                # Persistent deterministic per-opportunity draw; restart cannot reroll.
                draw=random.Random(str(self.state['seed'])+key).random()*100
                accepted=draw<settings.organization_probability
                self.state['evaluated'][key]=accepted
                durable(self.path,self.state);return accepted
        durable(self.path,self.state);return False
    def success(self,now):
        self.state['count']+=1;self.state['last_success']=now.isoformat();durable(self.path,self.state)
