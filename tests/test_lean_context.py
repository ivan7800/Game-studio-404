import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import shutil
import lean_context as lean
import studio

class LeanContextTests(unittest.TestCase):
    def test_allowed_and_ranking(self):
        for path in ('../src/a.js','.env.example','src/access_token.py','vendor/a.js','src/min.js','C:/a.py','src/a.exe','package-lock.json'):
            self.assertFalse(lean.allowed(path))
        rows=[{'path':p,'bytes':n,'oid':'a'*40} for p,n in [('README.md',1),('src/combat.py',200),('tests/test_combat.py',100),('src/audio.py',10)]]
        report=lean.shortlist(rows,['combat'],2)
        self.assertEqual([x['path'] for x in report['files']],['tests/test_combat.py','src/combat.py'])
        self.assertEqual(report['omitted'],1)
        self.assertEqual(report['eligible'],4)
        with self.assertRaises(ValueError):lean.shortlist(rows,['x'],0)

    @unittest.skipUnless(shutil.which('git'),'Git required')
    def test_immutable_git_slice(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            studio.git(['init','-q'],root)
            studio.git(['config','user.name','Test'],root)
            studio.git(['config','user.email','test@example.invalid'],root)
            (root/'source.py').write_text('one = 1\ntwo = 2\nthree = 3\n',encoding='utf-8')
            (root/'credentials.json').write_text('{}',encoding='utf-8')
            # Dummy marker satisfies the same production scanner without using a real key.
            (root/'other.py').write_text('-----BEGIN '+'PRIVATE KEY-----\n',encoding='utf-8')
            studio.git(['add','--','source.py','other.py','credentials.json'],root)
            studio.git(['commit','-qm','fixture'],root)
            commit=studio.git(['rev-parse','HEAD'],root)
            (root/'source.py').write_text('changed\n',encoding='utf-8')
            rows=lean.inventory(root,commit)
            self.assertEqual({r['path'] for r in rows},{'source.py','other.py'})
            r=lean.slice_blob(root,commit,'source.py',2,3)
            self.assertEqual(r['lines'],[{'line':2,'text':'two = 2'},{'line':3,'text':'three = 3'}])
            for args in [('source.py',1,4),('credentials.json',1,1),('other.py',1,1),('source.py',0,1)]:
                with self.assertRaises(ValueError):lean.slice_blob(root,commit,*args)

    def test_plan_checks_task_and_does_not_read_source(self):
        repo='owner/game';sha='a'*40
        with patch.object(lean.agents,'load',return_value={'base_commit':sha}),patch.object(lean.agents,'handoff',return_value='approved prompt'),patch.object(lean.swarm_bridge,'context',return_value=(repo,sha)),patch.object(lean.studio,'project_path',return_value=Path('unused')),patch.object(lean,'inventory',return_value=[{'path':'README.md','bytes':100,'oid':'b'*40}]),patch.object(lean,'git_bytes') as reader:
            r=lean.plan('game','c'*32,['combat'])
            self.assertEqual(r['status'],'REVIEW_REQUIRED')
            self.assertNotIn('approved prompt',str(r))
            reader.assert_not_called()
