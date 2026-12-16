"""Guided Creator acceptance: isolated storage and actual browser controls."""
import sys
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import guided_progress as gp
from playwright.sync_api import sync_playwright

class GuidedQA(unittest.TestCase):
    def test_cursor(self):
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp)
            with patch.object(gp.studio,'catalog',return_value={'Alpha':'','Beta':''}):
                self.assertEqual(gp.load('Alpha',home),0)
                gp.save('Alpha',7,home)
                self.assertEqual(gp.load('Alpha',home),7)
                self.assertEqual(gp.load('Beta',home),0)
                for bad in (-1,9,True,'3'):
                    with self.assertRaises(ValueError):gp.save('Alpha',bad,home)
                with self.assertRaises(ValueError):gp.load('../escape',home)
                with self.assertRaises(ValueError):gp.load('Unknown',home)
                p=home/'guided-creator'/'Alpha.json'
                p.write_text('{}',encoding='utf-8')
                with self.assertRaises(ValueError):gp.save('Alpha',1,home)
                self.assertEqual(p.read_text(encoding='utf-8'),'{}')

    def test_tutorial(self):
        with sync_playwright() as pw:
            browser=pw.chromium.launch()
            page=browser.new_page()
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto((Path(__file__).resolve().parents[1]/'docs'/'black-signal-tutorial.html').as_uri())
            status=page.locator('#status')
            self.assertIn('Turnos: 0',status.inner_text())
            page.keyboard.press('ArrowUp')
            self.assertIn('Turnos: 0',status.inner_text())
            for key in 'RRRRRRRDRRRDRRRRRDDLLLLLLLLLDDLLLDDLLLUUUUUUUU':
                page.keyboard.press(dict(R='ArrowRight',L='ArrowLeft',U='ArrowUp',D='ArrowDown')[key])
            self.assertIn('Victoria',status.inner_text())
            page.locator('#reset').click()
            self.assertIn('Turnos: 0',status.inner_text())
            for key in 'RRRRRRRRRRDDRDDDDRDD':
                page.keyboard.press(dict(R='ArrowRight',L='ArrowLeft',U='ArrowUp',D='ArrowDown')[key])
            self.assertIn('Derrota',status.inner_text())
            page.locator('#reset').click()
            page.locator('[data-d="1,0"]').click()
            self.assertIn('Turnos: 1',status.inner_text())
            self.assertFalse(errors)
            browser.close()

if __name__=='__main__':unittest.main()
