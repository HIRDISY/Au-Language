import unittest
from au_events import EventWorld, validate_v2, Unclear

class EventsTest(unittest.TestCase):
    def test_wait_new_event(self):
        w = EventWorld([[4,0],[1,0,0,0]], [8,0,0])
        self.assertEqual(w.tick([], [9,0,0]), "waiting")
        self.assertEqual(w.tick([], [9,1,0]), "waiting")
        self.assertFalse(w.lights[0])
        self.assertEqual(w.tick([], [10,1,0]), "done")
        self.assertTrue(w.lights[0])
        self.assertEqual(w.tick([], [11,1,0]), "done")
        self.assertEqual(len(w.trace), 2)

    def test_condition_fresh_and_negation(self):
        w = EventWorld([[4,1],[3,[1],[[1,1,1,0]],[[1,1,1,1]]]])
        self.assertEqual(w.tick([1]), "waiting")
        self.assertEqual(w.tick([], [0,1,0]), "done")
        self.assertTrue(w.lights[1])
        self.assertEqual(w.trace[-1], ["prohibited",1,1])

    def test_cancel(self):
        w=EventWorld([[1,0,0,0],[4,2],[1,1,1,0]])
        self.assertEqual(w.tick(), "waiting")
        self.assertEqual(w.cancel(), "cancelled")
        self.assertEqual(w.tick([], [0,0,1]), "cancelled")
        self.assertEqual(w.lights,[True,True])
        self.assertEqual(w.cancel(), "cancelled")
        self.assertEqual(w.trace.count(["cancelled"]),1)

    def test_repeat_wait(self):
        w=EventWorld([[4,0],[4,0],[1,0,0,0]])
        self.assertEqual(w.tick(), "waiting")
        self.assertEqual(w.tick([], [1,0,0]), "waiting")
        self.assertEqual(w.tick([], [1,0,0]), "waiting")
        self.assertEqual(w.tick([], [2,0,0]), "done")

    def test_nested(self):
        w=EventWorld([[3,[1],[[4,2],[1,1,1,0]],[]]])
        self.assertEqual(w.tick([1]), "waiting")
        self.assertEqual(w.tick([], [0,0,1]), "done")
        self.assertFalse(w.lights[1])

    def test_invalid(self):
        for bad in ([[4,True]], [[4,3]], [[4]], [[4,-1]], [[4,0,0]], [[3,[1],[[4,3]],[]]], [[True,0,0,0]]):
            with self.subTest(bad=bad):
                with self.assertRaises(Unclear):validate_v2(bad)
        w=EventWorld([[4,0]], [3,0,0])
        for rev in ([2,0,0],[3,True,0],[3,0],[-1,0,0]):
            with self.subTest(rev=rev):
                with self.assertRaises(Unclear):w.tick([], rev)
        self.assertEqual(w.status,"ready")
        self.assertEqual(w.trace,[])

    def test_copy(self):
        p=[[4,0],[1,0,0,0]]
        w=EventWorld(p)
        p[1][1]=1
        w.tick()
        w.tick([], [1,0,0])
        self.assertTrue(w.lights[0])

    def test_legacy(self):
        w=EventWorld([[2,[1]],[1,1,1,0]])
        self.assertEqual(w.tick(),"waiting")
        self.assertEqual(w.tick([1]),"done")
        self.assertFalse(w.lights[1])
