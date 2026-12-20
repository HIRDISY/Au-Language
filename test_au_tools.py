import unittest
from au_tools import inspect,split,explain,validate,Unclear

class AuTests(unittest.TestCase):
    def test_chinese_without_semicolon(self):
        self.assertEqual(inspect("先查看冰核，然后不要熄灭它")["au"],[[1,2,0,0],[1,1,0,1]])
    def test_joined_english(self):
        self.assertEqual(inspect("first inspect the beacon, then don't turn off it")["au"],[[1,2,1,0],[1,1,1,1]])
    def test_chinese_quotes(self):
        s='显示「关灯塔，然后；点亮冰核」，然后查看灯塔'
        self.assertEqual(split(s),['显示「关灯塔，然后；点亮冰核」','查看灯塔'])
        self.assertIsNone(inspect(s)["au"])
    def test_quote_vs_contraction(self):
        self.assertEqual(split("display \"don't close; inspect\", then check the beacon"),
                         ["display \"don't close; inspect\"","check the beacon"])
    def test_nested_quotes(self):
        self.assertEqual(split("显示“里面「甲；乙」”，然后查看灯塔"),["显示“里面「甲；乙」”","查看灯塔"])
    def test_unclosed_quote(self):
        self.assertIsNone(inspect("显示「别关灯塔；然后看冰核")["au"])
    def test_wait_not_branch(self):
        self.assertEqual(inspect("查看灯塔；等天黑再点亮冰核")["readback"],["查看灯塔","等待：天黑","点亮冰核"])
    def test_wrong_polarity(self):
        self.assertEqual(inspect("please 不要 turn off the 灯塔",[[1,1,1,0]])["status"],"meaning_mismatch")
    def test_wrong_object(self):
        self.assertEqual(inspect("查看冰核，然后不要熄灭它",[[1,2,0,0],[1,1,1,1]])["status"],"meaning_mismatch")
    def test_missing_wait(self):
        self.assertEqual(inspect("等天黑再点亮冰核",[[1,0,0,0]])["status"],"meaning_mismatch")
    def test_valid_candidate(self):
        self.assertEqual(inspect("不要熄灭灯塔",[[1,1,1,1]])["status"],"matches_reference")
    def test_invalid_candidate(self):
        self.assertIsNone(inspect("查看冰核",[[1,2,7,0]])["au"])
    def test_branch(self):
        self.assertEqual(inspect("如果起风，就熄灭灯塔，否则不要熄灭灯塔")["au"],
                         [[3,[2],[[1,1,1,0]],[[1,1,1,1]]]])
    def test_unless(self):
        self.assertEqual(inspect("除非天黑，否则不要熄灭灯塔")["au"],[[3,[3,[1]],[[1,1,1,1]],[]]])
    def test_no_referent(self):
        self.assertIsNone(inspect("查看它",[[1,2,0,0]])["au"])
    def test_branch_reference_not_assumed(self):
        self.assertIsNone(inspect("如果起风，就熄灭灯塔；查看它")["au"])
    def test_exact_indent(self):
        self.assertEqual(explain([[3,[2],[[1,1,1,0]],[[1,1,1,1]]]]),["如果 起风：","  熄灭灯塔","否则：","  禁止熄灭灯塔"])
    def test_boolean_is_not_integer(self):
        with self.assertRaises(Unclear):validate([[True,2,0,0]])

if __name__=="__main__":unittest.main()

