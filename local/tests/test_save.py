"""存档系统测试：保存/读取/版本号/损坏处理/RNG 连续性/槽位管理。"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.config import SAVE_VERSION, load_game_data
from game.day import Farm
from game.models import SaveError
from game.save import SaveManager

DATA = load_game_data()


class TestSaveLoad(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="ph_saves_")
        self.sm = SaveManager(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sample_farm(self, seed=42, money=20000):
        """构造一个有多种数据的农场，并返回 (farm, 重放脚本)。"""
        farm = Farm.new(seed=seed, data=DATA, money=money)
        farm.plant(0, "lettuce")
        farm.buy_animal("chicken")
        farm.advance_day()   # 第1天
        farm.advance_day()   # 第2天：生菜成熟
        farm.harvest(0)
        farm.build_facility("camp_site")
        farm.advance_day()   # 第3天
        farm.sell_crops("lettuce")
        farm.sell_products("egg")
        return farm

    def test_roundtrip_preserves_state(self):
        farm = self._sample_farm()
        path = self.sm.save(farm, "slot1")
        self.assertTrue(os.path.exists(path))
        loaded = self.sm.load("slot1")
        self.assertEqual(loaded.state.to_dict(), farm.state.to_dict())

    def test_save_file_structure_and_version(self):
        farm = self._sample_farm()
        path = self.sm.save(farm, "v")
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
        self.assertEqual(payload["version"], SAVE_VERSION)
        self.assertIn("saved_at", payload)
        self.assertIn("seed", payload)
        self.assertIn("rng_state", payload)
        self.assertIn("state", payload)
        self.assertEqual(payload["state"]["day"], farm.day)

    def test_missing_save_raises(self):
        with self.assertRaises(SaveError):
            self.sm.load("no_such_slot")

    def test_corrupt_json_raises(self):
        with open(os.path.join(self.tmp, "bad.json"), "w", encoding="utf-8") as f:
            f.write("{ this is not json")
        with self.assertRaises(SaveError):
            self.sm.load("bad")

    def test_wrong_version_raises(self):
        farm = self._sample_farm()
        path = self.sm.save(farm, "old")
        with open(path, encoding="utf-8") as f:
            payload = json.load(f)
        payload["version"] = SAVE_VERSION + 99
        with open(path, "w", encoding="utf-8") as f:
            json.dump(payload, f)
        with self.assertRaises(SaveError):
            self.sm.load("old")

    def test_rng_continuity_after_load(self):
        """读档后 RNG 状态被恢复：后续推进与同种子一次性重放完全一致。"""
        farm = self._sample_farm(seed=42)
        self.sm.save(farm, "cont")
        loaded = self.sm.load("cont")
        for _ in range(5):
            loaded.advance_day()

        ref = Farm.new(seed=42, data=DATA, money=20000)
        ref.plant(0, "lettuce")
        ref.buy_animal("chicken")
        ref.advance_day()
        ref.advance_day()
        ref.harvest(0)
        ref.build_facility("camp_site")
        ref.advance_day()
        ref.sell_crops("lettuce")
        ref.sell_products("egg")
        for _ in range(5):
            ref.advance_day()

        self.assertEqual(loaded.state.to_dict(), ref.state.to_dict())

    def test_no_temp_file_left_after_save(self):
        farm = self._sample_farm()
        self.sm.save(farm, "clean")
        leftovers = [n for n in os.listdir(self.tmp) if n.endswith(".tmp")]
        self.assertEqual(leftovers, [])

    def test_list_and_delete_slots(self):
        farm = self._sample_farm()
        self.sm.save(farm, "b")
        self.sm.save(farm, "a")
        self.assertEqual(self.sm.list_slots(), ["a", "b"])
        self.assertTrue(self.sm.exists("a"))
        self.assertTrue(self.sm.delete("a"))
        self.assertFalse(self.sm.delete("a"))
        self.assertFalse(self.sm.exists("a"))
        self.assertEqual(self.sm.list_slots(), ["b"])

    def test_invalid_slot_name_rejected(self):
        farm = self._sample_farm()
        for bad in ("", "../evil", "a/b", "a\\b"):
            with self.assertRaises(SaveError):
                self.sm.save(farm, bad)

    def test_save_dir_auto_created(self):
        nested = os.path.join(self.tmp, "x", "y")
        sm = SaveManager(nested)
        farm = self._sample_farm()
        sm.save(farm, "z")
        self.assertTrue(os.path.exists(os.path.join(nested, "z.json")))

    def test_reload_after_more_progress(self):
        """存档→继续玩→再存→读，进度不丢。"""
        farm = self._sample_farm()
        self.sm.save(farm, "multi")
        loaded = self.sm.load("multi")
        loaded.plant(1, "tomato")
        for _ in range(3):
            loaded.advance_day()
        self.sm.save(loaded, "multi")
        again = self.sm.load("multi")
        self.assertEqual(again.state.to_dict(), loaded.state.to_dict())
        self.assertEqual(again.day, loaded.day)
        self.assertEqual(again.state.plots[1]["crop"], "tomato")


if __name__ == "__main__":
    unittest.main()