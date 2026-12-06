import shutil
import unittest
import omega_console as ui

class OmegaConsoleTests(unittest.TestCase):
    def test_unknown_action(self):
        with self.assertRaises(ValueError):ui.pilot('anything')

    @unittest.skipUnless(shutil.which('node'),'Node required')
    def test_real_pilot_summary(self):
        for action in ('arena','bugs','balance'):
            with self.subTest(action=action):
                r=ui.pilot(action)
                self.assertEqual(r['exit_code'],0)
                self.assertEqual(r['report']['game'],'omega-grid-pilot')
                text=ui.summarize(r)
                self.assertIn('juego piloto Grid Pilot',text)
                self.assertIn('INFORME JSON COMPLETO',text)
