import unittest
from simulate import World
class SimulationTests(unittest.TestCase):
    def test_pauses_until_dark(self):
        w=World([[2,[1]],[1,0,0,0]])
        self.assertEqual(w.tick(2),"waiting")
        self.assertEqual(w.trace,[])
        self.assertEqual(w.tick(1),"done")
        self.assertEqual(w.trace,[["set",0,True]])
    def test_else_keeps_light(self):
        w=World([[3,[2],[[1,1,1,0]],[[1,1,1,1]]]])
        self.assertEqual(w.tick(),"done")
        self.assertTrue(w.lights[1])
        self.assertEqual(w.trace,[["prohibited",1,1]])

