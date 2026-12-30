"""v3.10.384 merge flags."""
import unittest
import flashdrill as f
class T(unittest.TestCase):
    def test_flags_survive(self):
        base={"a":{"right":1,"wrong":0}}
        local={"a":{"right":2,"wrong":0}}
        file_={"a":{"right":1,"wrong":0,"favorite":True}}
        stats,_=f.merge_stats_external(local,{},file_,{},base,{})
        self.assertEqual(stats["a"]["right"],2)
        self.assertTrue(stats["a"]["favorite"])
        local2={"a":{"right":1,"wrong":0,"suspended":True}}
        file2={"a":{"right":3,"wrong":0}}
        stats,_=f.merge_stats_external(local2,{},file2,{},base,{})
        self.assertEqual(stats["a"]["right"],3)
        self.assertTrue(stats["a"]["suspended"])
        # un-star locally is a change, not resurrected by file
        base3={"a":{"right":1,"favorite":True}}
        stats,_=f.merge_stats_external({"a":{"right":2}}, {}, {"a":{"right":1,"favorite":True}}, {}, base3, {})
        self.assertNotIn("favorite",stats["a"])
        store={"k":{"right":1,"suspended":True}}
        f._keep_stronger(store,"k",{"right":9})
        self.assertTrue(store["k"]["suspended"])
    def test_version(self): self.assertRegex(f.__version__, r"^\d+\.\d+\.\d+$")
if __name__=="__main__": unittest.main()
