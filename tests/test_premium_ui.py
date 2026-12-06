import unittest
import premium_ui as ui
import desktop_shell as shell

class PremiumTests(unittest.TestCase):
    def test_accent(self):self.assertEqual(ui.normalize('  DISEÑO  de   Mundos '),'diseno de mundos')
    def test_search_accent(self):self.assertEqual(ui.find_tools('diseno de mundos',shell.MODULES,{})[0][0],'World Builder')
    def test_action_search(self):self.assertEqual(ui.find_tools('multimedia engine 404',shell.MODULES,{'Asset Studio':['Multimedia Engine 404']})[0][:2],('Asset Studio','Multimedia Engine 404'))
    def test_empty(self):self.assertEqual(len(ui.find_tools('',shell.MODULES,{})),18)
    def test_missing(self):self.assertEqual(ui.find_tools('zzzzzzzzzzz',shell.MODULES,{}),[])
    def test_multiple_terms(self):self.assertEqual(ui.find_tools('engine animar',shell.MODULES,{'Asset Studio':['Animar spritesheet']}),[])
    def test_columns(self):self.assertEqual([ui.action_columns(x) for x in (350,570,1049,1050)],[1,2,2,3])
    def test_state(self):self.assertEqual(ui.status_tag('RUTA INSEGURA'),'danger');self.assertEqual(ui.status_tag('LOCAL'),'local')
    def test_image(self):self.assertTrue(ui.matches_asset({'filename':'Cámara.png','asset':'asset.png','integrity':'OK','id':'a'*32},'camara','Imagen','Íntegro'))
    def test_audio(self):self.assertTrue(ui.matches_asset({'asset':'asset.wav','integrity':'ERROR'},'','Audio','Revisar'))
    def test_integrity(self):self.assertFalse(ui.matches_asset({'asset':'asset.wav','integrity':'ERROR'},'','Audio','Íntegro'))
    def test_mismatch(self):self.assertFalse(ui.matches_asset({'asset':'asset.wav','integrity':'OK'},'','Imagen','Todos'))
