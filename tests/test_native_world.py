import copy
import tempfile
from pathlib import Path
import unittest
import json
import level_editor as edit
import native_world as nw
import native_project_exchange as ex
import world_builder as world

class UnifiedWorldTests(unittest.TestCase):
    def test_room_variants(self):
        for theme in ('archive','bunker','dungeon'):
            for count in (2,3,4):
                with self.subTest(theme=theme,count=count):
                    d=nw.rooms(count,theme=theme)
                    r=world.validate(d)
                    self.assertFalse(r['errors'])
                    self.assertEqual(r['reachable_tiles'],r['walkable_tiles'])
                    self.assertEqual((d['width'],d['height']),(6*count+1,9))
                    self.assertEqual(d,nw.rooms(count,theme=theme))
                    for i in range(1,count):
                        self.assertEqual(''.join(d['tiles'][y][i*6] for y in range(1,8)),'###..##')
                    self.assertEqual(ex.convert(d)[0]['scenes'][0]['demo'],'Explorer')
    def test_generator_bounds(self):
        for n in (True,1,5,3.0):
            with self.assertRaises(ValueError):nw.rooms(n)
        with self.assertRaises(ValueError):nw.rooms(3,theme='unknown')
    def test_height_changes_exact_aabbs(self):
        d=nw.rooms(3)
        p,r=ex.convert(d,wall_height=5.0)
        self.assertEqual(r['wall_height'],5.0)
        for o in p['scenes'][0]['objects']:
            if o['name']=='Wall':
                self.assertEqual((o['position'][1],o['size'][1]),(2.5,5.0))
        self.assertEqual(p['scenes'][0]['objects'][0]['size'][1],0.5)
    def test_height_bounds(self):
        for h in (True,2.4,6.1,float('nan'),float('inf'),'3'):
            with self.subTest(h=h),self.assertRaises(ValueError):ex.convert(nw.rooms(2),wall_height=h)
    def test_projection_same_project(self):
        d=nw.rooms(3,theme='dungeon');before=copy.deepcopy(d)
        p=nw.project_faces(d,wall_height=4)
        self.assertEqual(p['project'],ex.convert(d,wall_height=4)[0])
        self.assertEqual(len(p['faces']),3*p['report']['objects'])
        x0,y0,x1,y1=p['bounds'];self.assertLess(x0,x1);self.assertLess(y0,y1)
        self.assertEqual(before,d)
    def test_projection_height(self):
        d=nw.rooms(2)
        a=nw.project_faces(d,wall_height=3);b=nw.project_faces(d,wall_height=6)
        self.assertLess(b['bounds'][1],a['bounds'][1])
    def test_no_silent_adaptation(self):
        d=nw.rooms(2);row=d['tiles'][4];d['tiles'][4]=row[:6]+'D'+row[7:]
        with self.assertRaises(ValueError):nw.project_faces(d)
        self.assertTrue(nw.project_faces(d,allow_adaptation=True)['report']['warnings'])
    def test_export_matches_preview(self):
        d=nw.rooms(4);p=nw.project_faces(d,wall_height=4)
        with tempfile.TemporaryDirectory() as t:
            dest=Path(t).resolve()/'new.json'
            ex.export_draft(d,dest,wall_height=4)
            self.assertEqual(json.loads(dest.read_text(encoding='utf-8')),p['project'])
            with self.assertRaises(ValueError):ex.export_draft(d,dest)
    def test_undo_generated_map(self):
        old=world.template();h=edit.History();h.record(old);new=nw.rooms(4)
        self.assertEqual(h.undo(new),old);self.assertEqual(h.redo(old),new)
