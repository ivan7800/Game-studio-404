import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
import creative_canvas as c
import creative
import multimedia

class CanvasTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.home=Path(t.name);self.project='AFTERLIGHT-404'
    def board(self):return c.load(self.project,self.home)
    def card(self):return c.add(self.board(),'personaje','Viajero','Descripción',20,30)
    def save(self,b):return c.save(self.project,b,self.home)
    def asset(self,project=None):
        f=self.home/'test.png';Image.new('RGBA',(64,64),(1,2,3,255)).save(f)
        return creative.stage(project or self.project,f,'fixture','original',self.home).name
    def test_roundtrip(self):
        b=self.save(self.card());self.assertEqual(b,self.board());self.assertEqual(b['revision'],1)
    def test_edit_position_status(self):
        b=self.card();ident=b['nodes'][0]['id'];r=c.edit(b,ident,x=400,y=300,status='en revisión',title='Nuevo');self.assertEqual(r['nodes'][0]['x'],400);self.assertEqual(b['nodes'][0]['x'],20)
    def test_conflict(self):
        b=self.card();self.save(b);self.assertRaises(ValueError,self.save,b)
    def test_lock(self):
        b=self.card();(c.folder(self.project,self.home)/'write.lock').mkdir();self.assertRaises(ValueError,self.save,b)
    def test_project_isolation(self):
        self.save(self.card());self.assertEqual(c.load('DEAD-CABIN-404',self.home)['nodes'],[])
        self.assertRaises(ValueError,c.save,'DEAD-CABIN-404',self.card(),self.home)
    def test_links(self):
        b=c.add(self.card(),'escenario','Bosque',x=300);a,z=[n['id'] for n in b['nodes']];b=c.connect(b,a,z,'visita');self.assertEqual(len(b['links']),1);self.assertEqual(c.remove(b,z)['links'],[]);self.assertEqual(c.disconnect(b,a,z)['links'],[])
    def test_invalid_links(self):
        b=c.add(self.card(),'nota','Nota');a,z=[n['id'] for n in b['nodes']];self.assertRaises(ValueError,c.connect,b,a,a,'self');self.assertRaises(ValueError,c.connect,b,a,'a'*32,'missing');b=c.connect(b,a,z,'usa');self.assertRaises(ValueError,c.connect,b,a,z,'otra')
    def test_invalid_position(self):
        b=self.card();ident=b['nodes'][0]['id'];self.assertRaises(ValueError,c.edit,b,ident,x=-1);self.assertRaises(ValueError,c.edit,b,ident,y=True)
    def test_invalid_kind_status(self):
        self.assertRaises(ValueError,c.add,self.board(),'xyz','x');b=self.card();self.assertRaises(ValueError,c.edit,b,b['nodes'][0]['id'],status='publicado')
    def test_duplicate_node(self):
        b=self.card();b['nodes'].append(b['nodes'][0]);self.assertRaises(ValueError,self.save,b)
    def test_asset_reference(self):
        ident=self.asset();r=c.reference(self.project,'asset',ident,self.home);b=c.add(self.board(),'personaje','Test',ref=r);self.assertEqual(c.audit(self.project,b,self.home)['cards'][0]['reference_status'],'OK')
        f=creative.area(self.home,self.project,'assets')/ident/'asset.png';f.write_bytes(b'changed');self.assertEqual(c.audit(self.project,b,self.home)['cards'][0]['reference_status'],'MISMATCH')
    def test_asset_cross_project(self):
        ident=self.asset('DEAD-CABIN-404');self.assertRaises(ValueError,c.reference,self.project,'asset',ident,self.home)
    def test_plan_reference(self):
        ident=multimedia.create(self.project,'cover','Original',self.home).name;r=c.reference(self.project,'plan',ident,self.home);b=c.add(self.board(),'portada','Cover',ref=r);self.assertEqual(c.audit(self.project,b,self.home)['cards'][0]['reference_status'],'OK');(multimedia.plan_dir(self.project,ident,self.home)/'plan.json').unlink();self.assertEqual(c.audit(self.project,b,self.home)['cards'][0]['reference_status'],'MISSING')
    def test_delete_keeps_asset(self):
        ident=self.asset();r=c.reference(self.project,'asset',ident,self.home);b=c.add(self.board(),'personaje','Test',ref=r);self.save(c.remove(b,b['nodes'][0]['id']));self.assertEqual(c.reference(self.project,'asset',ident,self.home),r)
    def test_export(self):
        self.save(self.card());p=c.export(self.project,self.home);r=json.loads(p.read_text(encoding='utf-8'));self.assertEqual(r['board'],self.board());self.assertFalse(r['audit']['release_approved']);self.assertEqual(len(r['sha256']),64)
    def test_invalid_file_preserved(self):
        p=c.folder(self.project,self.home)/'board.json';p.write_text('broken');self.assertRaises(ValueError,self.board);self.assertEqual(p.read_text(encoding='utf-8'),'broken')
    def test_symlink(self):
        p=c.folder(self.project,self.home)/'board.json';target=self.home/'target';target.write_text('do not touch')
        try:p.symlink_to(target)
        except (OSError,NotImplementedError):self.skipTest("Sin permisos para crear enlaces simbólicos")
        self.assertRaises(ValueError,self.board);self.assertEqual(target.read_text(encoding='utf-8'),'do not touch')
    def test_limits(self):
        b=self.card();b['nodes']*=201;self.assertRaises(ValueError,self.save,b)
