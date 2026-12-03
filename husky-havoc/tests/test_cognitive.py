import copy,json,tempfile,time,unittest
from pathlib import Path
from datetime import datetime
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from husky_havoc.model import Area
from husky_havoc.desktop_environment import Rect
from husky_havoc.semantic_perception import Region,SCRIPT
from husky_havoc.navigation import ProtectionMap,jump,composer_route,footprint
from husky_havoc.organization import LayoutTransaction,OrganizationSchedule,plan_layout
from husky_havoc.settings import Settings
from husky_havoc.transport import Transport,METHODS
ROOT=Path(__file__).resolve().parents[1]

class Backend:
    def __init__(self):
        self.data={'items':[{'id':'a','x':50,'y':50,'kind':'application','protectedItem':False},
                            {'id':'b','x':50,'y':150,'kind':'document','protectedItem':False},
                            {'id':'bin','x':350,'y':350,'kind':'system','protectedItem':True}],
                   'view':77,'autoArrange':False,'spacingX':50,'spacingY':50}
        self.calls=[];self.crash=False
    def snapshot(self):return copy.deepcopy(self.data)
    def position(self,identity,old,target):
        item=next(i for i in self.data['items'] if i['id']==identity)
        if [item['x'],item['y']]!=list(old):raise ValueError('Conflict')
        self.calls.append((identity,old,target));item['x'],item['y']=target
        if self.crash:self.crash=False;raise RuntimeError('simulated crash after Shell write')

class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.backend=Backend();self.tx=LayoutTransaction(Path(self.tmp.name)/'journal.json',self.backend)
        self.monitors=[['test',0,0,800,600,1]]
        self.plan=[{'id':'a','old':[50,50],'target':[150,50]},{'id':'b','old':[50,150],'target':[150,150]}]
    def test_verified_commit_and_undo(self):
        before=self.backend.snapshot();self.tx.begin(self.plan,self.monitors)
        self.tx.commit_one(self.monitors);self.tx.commit_one(self.monitors)
        self.assertEqual(self.tx.data['status'],'complete');self.tx.undo(self.monitors)
        self.assertEqual(before,self.backend.snapshot());self.assertEqual(self.tx.data['status'],'undone')
    def test_crash_after_write_reconciles_without_duplicate_write(self):
        self.tx.begin(self.plan,self.monitors);self.backend.crash=True
        with self.assertRaises(RuntimeError):self.tx.commit_one(self.monitors)
        self.tx.recover(self.monitors);self.assertEqual(self.tx.data['completed'],['a']);self.assertEqual(len(self.backend.calls),1)
        self.tx.undo(self.monitors);self.assertEqual(self.backend.data['items'][0]['x'],50)
    def test_new_user_layout_never_overwritten(self):
        self.tx.begin(self.plan,self.monitors);self.tx.commit_one(self.monitors)
        self.backend.data['items'][0]['x']=251
        with self.assertRaises(ValueError):self.tx.undo(self.monitors)
        self.assertEqual(self.backend.data['items'][0]['x'],251)
    def test_crash_during_undo_recovers(self):
        self.tx.begin(self.plan,self.monitors);self.tx.commit_one(self.monitors);self.backend.crash=True
        with self.assertRaises(RuntimeError):self.tx.undo(self.monitors)
        self.tx.undo(self.monitors);self.assertEqual(self.tx.data['status'],'undone')
    def test_add_remove_rename_explorer_display_invalidate(self):
        for mutation in ('add','remove','rename','explorer','display','auto'):
            with self.subTest(mutation=mutation):
                backend=Backend();tx=LayoutTransaction(Path(self.tmp.name)/(mutation+'.json'),backend);tx.begin(self.plan,self.monitors)
                monitors=copy.deepcopy(self.monitors)
                if mutation=='add':backend.data['items'].append({'id':'new','x':600,'y':500})
                if mutation=='remove':backend.data['items'].pop()
                if mutation=='rename':backend.data['items'][0]['id']='different-pidl'
                if mutation=='explorer':backend.data['view']=78
                if mutation=='display':monitors[0][3]=1024
                if mutation=='auto':backend.data['autoArrange']=True
                with self.assertRaises(ValueError):tx.commit_one(monitors)
                self.assertEqual(backend.calls,[])
    def test_overlap_and_system_icon_rejected_before_journal(self):
        for plan in ([{'id':'bin','old':[350,350],'target':[500,500]}],[{'id':'a','old':[50,50],'target':[50,150]}]):
            with self.assertRaises(ValueError):self.tx.begin(plan,self.monitors)
        self.assertFalse(self.tx.path.exists())

class NavigationTests(unittest.TestCase):
    def test_entire_body_not_center_is_protected(self):
        m=ProtectionMap(Area(0,0,1000,700),128,[Region(Rect(400,600,700,700),'Edit',100)])
        self.assertFalse(m.valid((360,650)));self.assertTrue(m.valid((200,650)))
    def test_visibility_graph_routes_around_composer(self):
        m=ProtectionMap(Area(0,0,1000,700),64,[Region(Rect(400,550,650,700),'Edit',100)])
        path=m.route((300,680),(750,680));self.assertGreater(len(path),2)
        self.assertTrue(all(m.clear_segment(a,b) for a,b in zip(path,path[1:])))
    def test_no_route_in_full_protected_window(self):
        m=ProtectionMap(Area(0,0,1000,700),128,[Region(Rect(0,0,1000,700))]);self.assertIsNone(m.nearest((500,700)))
    def test_ballistic_composer_crossing(self):
        region=Region(Rect(400,600,600,700),'Edit',100)
        m=ProtectionMap(Area(0,0,1000,700),64,[region]);moves=composer_route((310,700),(690,700),region,m)
        self.assertEqual(len(moves),3)
        for move in moves:
            self.assertTrue(all(m.valid(move.point(i*move.duration/120)) for i in range(121)))
    def test_other_control_blocks_jump(self):
        m=ProtectionMap(Area(0,0,1000,700),128,[Region(Rect(350,300,650,700))])
        self.assertIsNone(jump((250,700),(750,700),m))
    def test_semantic_queries_never_read_text(self):
        for forbidden in ('.Name','.Value','TextPattern','InvokePattern','SendKeys','GetWindowText'):
            self.assertNotIn(forbidden,SCRIPT)
    def test_transport_endpoints_are_registered(self):
        for method in METHODS:
            t=Transport((100,200),(500,400),128,method)
            self.assertAlmostEqual(t.pose(t.duration).prop[0],500);self.assertAlmostEqual(t.pose(t.duration).prop[1],400)

class ScheduleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'schedule.json'
        self.settings=Settings(organization_probability=100)
    def test_once_per_opportunity_across_restart_daily_cap(self):
        s=OrganizationSchedule(self.path);now=datetime(2026,12,2,11)
        self.assertTrue(s.opportunity(now,self.settings,True))
        self.assertFalse(OrganizationSchedule(self.path).opportunity(now,self.settings,True))
        s.success(now);self.assertFalse(s.opportunity(datetime(2026,12,2,18),self.settings,True))
    def test_ineligible_grace_and_two_sessions_override(self):
        s=OrganizationSchedule(self.path);self.settings.organization_daily_limit=2
        self.assertFalse(s.opportunity(datetime(2026,12,2,11),self.settings,False))
        self.assertTrue(s.opportunity(datetime(2026,12,2,11,10),self.settings,True));s.success(datetime(2026,12,2,11,10))
        self.assertTrue(s.opportunity(datetime(2026,12,2,18),self.settings,True))
    def test_probability_zero_and_missed_slot(self):
        s=OrganizationSchedule(self.path);self.settings.organization_probability=0
        self.assertFalse(s.opportunity(datetime(2026,12,2,11),self.settings,True))
        self.settings.organization_probability=100
        self.assertFalse(s.opportunity(datetime(2026,12,2,12),self.settings,True))

class CognitiveRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.app=QApplication.instance() or QApplication([]);cls.app.setQuitOnLastWindowClosed(False)
    def setUp(self):
        from husky_havoc.app import Companion
        self.c=Companion(self.app,ROOT/'reports/cognitive-desktop-upgrade/test-settings.json',seed=8)
        c=self.c
        for timer in (c.timer,c.environment_timer,c.cursor_timer,c.desktop.timer,c.cognition.timer,c.organization.timer):timer.stop()
        c.desktop.controller.paused=True;c.behaviour.next_at=1e9;c.cognition.next_parkour=1e9
        c.area=Area(0,0,1000,700);c.pet.x=500;c.pet.y=700;c.physics.surfaces.ground=700
    def tearDown(self):self.c.shutdown()
    def advance(self,seconds):
        for _ in range(round(seconds*60)):self.c.last=time.perf_counter()-1/60;self.c.tick()
    def test_sleep_click_stays_and_explicit_move_aside_clears(self):
        c=self.c;c.start_action('sleep',True);c.interactions.request('single')
        self.assertEqual((c.pet.x,c.pet.y),(500,700))
        self.assertFalse(c.cognition.hidden)
        self.assertEqual(c.pet.action,'sleep')
        c.cognition.command('Move aside')
        self.assertFalse(c.cognition.hidden)
        self.assertEqual((c.pet.x,c.pet.y),(500,700))
        self.advance(.3);self.assertNotEqual(c.pet.action,'sleep');self.assertLess(abs(c.pet.x-500),20)
        self.advance(6);self.assertGreater(abs(c.pet.x-500),128);self.assertEqual(c.pet.y,700)
        self.assertFalse(c.cognition.hidden)
    def test_unknown_full_window_hides_without_stopping(self):
        c=self.c;c.cognition.regions=[Region(Rect(0,0,1000,700),'unknown')]
        c.cognition.relocate();self.assertTrue(c.cognition.hidden)
        before=c.clock;self.advance(.2);self.assertGreater(c.clock,before)
    def test_unexpected_hide_recovered_but_intentional_hide_respected(self):
        c=self.c;c.overlay.hide();c.visibility.reconcile(False);self.assertTrue(c.overlay.isVisible())
        c.hidden=True;c.visibility.reconcile(False);self.assertFalse(c.overlay.isVisible())
    def test_commands_and_bipedal_recovery(self):
        c=self.c
        for name,action in [('Sit','sit'),('Lie down','sleep'),('Stand','idle'),('Stretch','stretch'),('Two-legged stunt','bipedal')]:
            c.cognition.command(name);self.assertEqual(c.pet.action,action)
        self.advance(3);self.assertEqual(c.pet.action,'idle')
        c.cognition.command('Stay');self.assertTrue(c.cognition.busy)
    def test_unvalidated_transport_cannot_begin_or_schedule(self):
        c=self.c
        self.assertFalse(c.organization.eligible())
        c.organization.prepare()
        self.assertFalse(c.organization.running)
        self.assertIsNone(c.organization.future)
        self.assertIn('acceptance gate',c.organization.status)
    def test_screen_off_hides_and_screen_on_recovers(self):
        c=self.c
        c.desktop.native_event('screen-off')
        self.assertFalse(c.overlay.isVisible());self.assertTrue(c.suppressed)
        c.desktop.native_event('screen-on')
        self.assertFalse(c.suppressed);self.assertTrue(c.overlay.isVisible())
    def test_cursor_nearby_never_creates_a_platform(self):
        from unittest.mock import patch
        from PySide6.QtCore import QPoint
        c=self.c;c.start_action('idle',True)
        with patch('husky_havoc.cognition.user32.GetForegroundWindow',return_value=0):
            for x,y in [(500,640),(510,680),(470,700),(500,550)]*8:
                with patch('husky_havoc.cognition.QCursor.pos',return_value=QPoint(x,y)):
                    c.cognition.observe();c.interactions.sample((x,y),False,False,now=c.clock);self.advance(.1)
                self.assertEqual(c.pet.y,700);self.assertFalse(c.cognition.hidden)
                self.assertFalse(c.cognition.owns_position)
    def test_obstruction_hides_without_repositioning(self):
        c=self.c;before=(c.pet.x,c.pet.y)
        c.cognition.regions=[Region(Rect(400,550,600,700),'Edit')]
        c.cognition.relocate('protected-region')
        self.assertTrue(c.cognition.hidden);self.assertEqual((c.pet.x,c.pet.y),before)
        self.advance(.5);self.assertEqual((c.pet.x,c.pet.y),before)
    def test_follow_projects_cursor_to_ground_without_teleport(self):
        c=self.c;c.cognition.last_pointer=(850,100);c.cognition.command('Follow temporarily')
        self.advance(.2);self.assertLess(abs(c.pet.x-500),15);self.assertEqual(c.pet.y,700)
        self.advance(4);self.assertGreater(c.pet.x,550);self.assertEqual(c.pet.y,700)
    def test_commands_cannot_freeze_a_character_in_air(self):
        from husky_havoc.model import Surface
        c=self.c;c.start_action('fall',True);c.pet.y=400
        self.assertFalse(c.cognition.command('Sit'))
        self.advance(.2);self.assertGreater(c.pet.y,400);self.assertEqual(c.pet.surface,Surface.AIR)
        self.advance(2);self.assertEqual(c.pet.y,700)
    def test_icon_parkour_removed_even_with_old_setting(self):
        c=self.c;c.settings.icon_parkour=True
        self.assertFalse(c.cognition.command('Desktop parkour'))
        self.assertFalse(c.cognition.route);self.assertFalse(c.cognition.owns_position)
    def test_bipedal_stunt_has_no_scripted_translation(self):
        c=self.c;c.pet.vx=0;c.cognition.command('Two-legged stunt')
        self.advance(2.5);self.assertEqual((c.pet.x,c.pet.y),(500,700))

if __name__=='__main__':unittest.main()
