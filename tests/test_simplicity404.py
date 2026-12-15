import unittest
import simplicity404 as ux
import desktop_shell

class SimplicityTests(unittest.TestCase):
    def test_six_home_choices(self):
        self.assertEqual(len(ux.HOME),6)
        self.assertEqual(len({x[0] for x in ux.HOME}),6)
        for route, label, description in ux.HOME:
            self.assertTrue(route=="wizard" or route in desktop_shell.MODULES)
            self.assertTrue(label and description)
    def test_all_modules_have_help(self):
        self.assertEqual(set(ux.GUIDES),set(desktop_shell.MODULES))
        for name,(title,steps,related) in ux.GUIDES.items():
            self.assertTrue(title)
            self.assertEqual(len(steps),3)
            self.assertTrue(set(related)<=set(desktop_shell.MODULES))
    def test_recommend(self):
        self.assertEqual(ux.recommend("Mejorar criaturas, niebla y escenarios")[0],"Creative Engine")
        self.assertEqual(ux.recommend("Crear misiones y narrativa")[0],"Game Designer")
        self.assertEqual(ux.recommend("Auditoría de errores y rendimiento")[0],"Quality Gate")
        self.assertEqual(ux.recommend("Publicar una release")[0],"GitHub Publisher")
        self.assertEqual(ux.recommend("Quiero música y sonido")[0],"Audio & Atmosphere")
        self.assertEqual(ux.recommend("xyz"),("Game Director",))
        self.assertIn("Game Designer",ux.recommend("criaturas, niebla, misiones"))
        self.assertEqual(ux.recommend("crear crear crear"),("Game Factory",))
        for x in (None," ","x"*1001):
            with self.assertRaises(ValueError): ux.recommend(x)
    def test_progressive_disclosure(self):
        labels=("Crear brief artístico","Instalar motor OhMyGame","Premium Multimedia Studio")
        self.assertEqual(ux.visible_actions("Creative Engine",labels,"Guiado"),(labels[0],labels[2]))
        self.assertEqual(ux.visible_actions("Creative Engine",labels,"Guiado",True),labels)
        for mode in ("Profesional","Experto"):
            self.assertEqual(ux.visible_actions("Creative Engine",labels,mode),labels)
        self.assertEqual(ux.visible_actions("unknown",("a","b","c","d"),"Guiado"),("a","b","c"))
        self.assertEqual(ux.visible_actions("Inicio",(),"Guiado"),())
    def test_walkthroughs(self):
        self.assertEqual(set(ux.TOURS),{label for _,label,_ in ux.HOME})
        for name in ux.TOURS:
            seq=ux.walkthrough(name)
            self.assertEqual(len(seq),3)
            for route,title,instruction,expected in seq:
                self.assertTrue(route=="wizard" or route in desktop_shell.MODULES)
                self.assertTrue(title and instruction and expected)
        self.assertEqual(ux.walkthrough("Publicar videojuego")[-1][0],"GitHub Publisher")
        with self.assertRaises(ValueError): ux.walkthrough("missing")
    def test_step_navigation(self):
        for i,d,result in [(0,-1,0),(0,1,1),(1,-1,0),(1,1,2),(2,1,2)]:
            self.assertEqual(ux.move_step(i,d,3),result)
        for args in [(-1,1,3),(3,-1,3),(0,0,3),(0,1,0),(True,1,3)]:
            with self.assertRaises(ValueError): ux.move_step(*args)
    def test_modes(self):
        self.assertEqual(ux.MODES,("Guiado","Profesional","Experto"))

if __name__=="__main__":
    unittest.main()
