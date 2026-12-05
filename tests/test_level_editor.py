import copy
import unittest
import world_builder as world
import level_editor as edit

class LevelEditorTests(unittest.TestCase):
    def setUp(self): self.d=world.template(12,10)
    def test_rectangle_reverse(self):
        a=edit.rectangle(self.d,(5,5),(3,3),'~');self.assertEqual(a['tiles'][4][3:6],'~~~');self.assertEqual(self.d['tiles'][4][3:6],'...')
    def test_room(self):
        a=edit.rectangle(self.d,(3,3),(7,7),room=True);self.assertEqual(a['tiles'][3][3:8],'#####');self.assertEqual(a['tiles'][4][3:8],'#...#');self.assertEqual(a['tiles'][7][3:8],'#####')
        self.assertIn((4,4),edit.overlay(a)['unreachable']);b=edit.paint(a,{(3,5):'D'});self.assertIn((4,4),edit.overlay(b)['reachable'])
    def test_room_too_small(self):
        with self.assertRaises(ValueError):edit.rectangle(self.d,(3,3),(4,5),room=True)
    def test_fill_connected_only(self):
        a=edit.rectangle(self.d,(3,3),(7,7),room=True);b=edit.fill(a,(4,4),'~');self.assertEqual(b['tiles'][4][3:8],'#~~~#');self.assertEqual(b['tiles'][2][4],'.')
    def test_protect_spawn_atomic(self):
        before=copy.deepcopy(self.d)
        with self.assertRaises(ValueError):edit.rectangle(self.d,(1,1),(3,3),'#')
        self.assertEqual(self.d,before)
    def test_protect_patrol(self):
        self.d['entities'].append({'id':'enemy1','kind':'enemy','ref':'vigia','x':4,'y':4,'patrol':[[5,4]]})
        with self.assertRaises(ValueError):edit.paint(self.d,{(5,4):'~'})
    def test_fill_cannot_bury_entity(self):
        with self.assertRaises(ValueError):edit.fill(self.d,(2,2),'#')
    def test_move(self):
        a=edit.move(self.d,'inicio',(2,2));self.assertEqual((a['entities'][0]['x'],a['entities'][0]['y']),(2,2));self.assertEqual(self.d['entities'][0]['x'],1)
    def test_move_occupied_and_wall(self):
        for p in [(10,8),(0,0)]:
            with self.assertRaises(ValueError):edit.move(self.d,'inicio',p)
    def test_move_disconnected_patrol(self):
        a=edit.rectangle(self.d,(3,3),(7,7),room=True);a['entities'].append({'id':'enemy1','kind':'enemy','ref':'vigia','x':4,'y':4,'patrol':[[5,4]]})
        with self.assertRaises(ValueError):edit.move(a,'enemy1',(2,2))
    def test_overlay(self):
        o=edit.overlay(self.d);self.assertEqual(len(o['reachable']),80);self.assertEqual(len(o['blocked']),40);self.assertFalse(o['unreachable'])
    def test_bad_coordinates_and_tile(self):
        for p in [(-1,2),(True,2),(2,99)]:
            with self.assertRaises(ValueError):edit.paint(self.d,{p:'.'})
        with self.assertRaises(ValueError):edit.paint(self.d,{(2,2):'?'})
    def test_undo_redo_and_branch(self):
        h=edit.History();h.record(self.d);a=edit.paint(self.d,{(3,3):'#'});b=h.undo(a);self.assertEqual(b,self.d);self.assertEqual(h.redo(b),a);h.undo(a);h.record(self.d);self.assertFalse(h.future)
    def test_history_bound_and_isolation(self):
        h=edit.History(2)
        for i in range(3):h.record(self.d)
        self.d['title']='modified';self.assertEqual(len(h.past),2);self.assertNotEqual(h.undo(self.d)['title'],'modified')
    def test_contract_unchanged(self):
        a=edit.rectangle(self.d,(3,3),(7,7),room=True);a=edit.paint(a,{(3,5):'D'});self.assertFalse(world.validate(a)['errors']);self.assertEqual(set(a),set(self.d))
