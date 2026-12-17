import tempfile
import unittest
from pathlib import Path
import shutil
import subprocess
import studio
import guided_handoff as handoff
import guided_progress
import ai_creator
import ecosystem404
import project_manager
import publisher

class HandoffTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        studio.register_local('LocalGame',self.home)
        studio.register_local('OtherGame',self.home)
    def test_isolation_and_previous_revision(self):
        self.assertEqual(studio.catalog(self.home)['LocalGame'],'')
        handoff.save('LocalGame',0,'Idea original',self.home)
        self.assertIsNone(handoff.load('OtherGame',0,self.home))
        handoff.save('LocalGame',1,'Diseño',self.home)
        handoff.save('LocalGame',2,'Tecnología',self.home)
        self.assertEqual(handoff.status('LocalGame',2,self.home),'REGISTRADA')
        handoff.save('LocalGame',0,'Idea revisada',self.home)
        self.assertEqual(handoff.status('LocalGame',2,self.home),'REVISAR CONTEXTO ANTERIOR')
        handoff.save('LocalGame',1,'Diseño revisado',self.home)
        self.assertEqual(handoff.status('LocalGame',2,self.home),'REVISAR CONTEXTO ANTERIOR')
    def test_invalid_and_missing(self):
        handoff.save('LocalGame',1,'Diseño',self.home)
        self.assertEqual(handoff.status('LocalGame',1,self.home),'FALTA ENTREGA ANTERIOR')
        for project,phase,value in [('Unknown',0,'x'),('../escape',0,'x'),('LocalGame',9,'x'),('LocalGame',0,'  '),('LocalGame',0,'x'*16001)]:
            with self.assertRaises(ValueError):handoff.save(project,phase,value,self.home)
        p=self.home/'guided-creator'/'LocalGame'/'phase-2.json'
        p.write_text('{}',encoding='utf-8')
        with self.assertRaises(ValueError):handoff.save('LocalGame',1,'new',self.home)
        self.assertEqual(p.read_text(encoding='utf-8'),'{}')
    def test_local_remote_guard_and_registration(self):
        with self.assertRaises(ValueError):studio.clone('LocalGame',self.home)
        with self.assertRaises(ValueError):publisher.context('LocalGame',self.home)
        with self.assertRaises(ValueError):studio.register_local('localgame',self.home)
        self.assertEqual(ecosystem404.local_inventory('LocalGame','',self.home)['local'],'LOCAL_ONLY')
        plan=project_manager.plan_import('https://github.com/example/Another',self.home)
        self.assertIn('Another',plan['additions'])
        studio.attach_remote('LocalGame','https://github.com/example/LocalGame',self.home)
        self.assertEqual(studio.catalog(self.home)['LocalGame'],'https://github.com/example/LocalGame')
        with self.assertRaises(ValueError):studio.attach_remote('LocalGame','https://github.com/example/Other',self.home)
    @unittest.skipUnless(shutil.which('node'),'Node necesario')
    def test_original_pilot_idea_to_export(self):
        project='LocalGame'
        concept='Terror cósmico: una estación de mareas ha dejado de existir en los mapas. Explora tres sectores y escapa de su guardián.'
        handoff.save(project,0,concept,self.home)
        guided_progress.save(project,5,self.home)
        report=ai_creator.create(project,'LA ESTACIÓN SIN MAREA',handoff.load(project,0,self.home)['text'],approved=True,home=self.home)
        self.assertEqual(report['integrity']['status'],'INTEGRITY_OK')
        self.assertFalse(report['publication_authorized'])
        folder=ai_creator.prototype_path(project,report['id'],self.home).parent
        handoff.save(project,5,ai_creator.render(report,self.home),self.home)
        self.assertIn(report['runtime_id'],handoff.load(project,5,self.home)['text'])
        self.assertEqual(handoff.status(project,5,self.home),'FALTA ENTREGA ANTERIOR')
        r=subprocess.run(['node',str(Path(__file__).with_name('creator_engine.cjs')),str(folder)],text=True,capture_output=True,timeout=20)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)
        self.assertIn('CREATOR_CAMPAIGN_OK',r.stdout)
        print(r.stdout.strip())
