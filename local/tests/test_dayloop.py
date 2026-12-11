"""天数推进循环测试：advance_day 的完整结算与确定性重放。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import crops
from game.config import load_game_data
from game.day import Farm

DATA = load_game_data()


class TestAdvanceDay(unittest.TestCase):
    def test_day_increments_by_exactly_one(self):
        farm = Farm.new(seed=3, data=DATA)
        d0 = farm.day
        farm.advance_day()
        self.assertEqual(farm.day, d0 + 1)
        farm.advance_day()
        self.assertEqual(farm.day, d0 + 2)

    def test_events_report_visitors_and_income(self):
        farm = Farm.new(seed=3, data=DATA)
        events = farm.advance_day()
        self.assertTrue(any("游客" in e for e in events))
        self.assertTrue(events[0].startswith("—— 第 1 天 ——"))

    def test_visitor_income_booked_to_stats(self):
        farm = Farm.new(seed=3, data=DATA)
        before = farm.money
        farm.advance_day()
        delta = farm.money - before
        self.assertEqual(delta, farm.state.stats["visitor_income"])
        self.assertGreaterEqual(delta, 0)

    def test_crops_mature_exactly_on_schedule(self):
        farm = Farm.new(seed=3, data=DATA)
        farm.plant(0, "corn")  # grow_days = 5
        for day in range(1, 6):
            farm.advance_day()
            mature = crops.growth_stage(farm, farm.state.plots[0])[2]
            self.assertEqual(mature, day >= 5, f"第{day}天成熟状态不符")

    def test_animals_produce_during_advance(self):
        farm = Farm.new(seed=3, data=DATA)
        farm.buy_animal("chicken")
        for _ in range(3):
            farm.advance_day()
        self.assertEqual(farm.state.products.get("egg", 0), 3)

    def test_full_10_day_loop(self):
        farm = Farm.new(seed=11, data=DATA, money=20000)
        farm.plant(0, "tomato")
        farm.buy_animal("chicken")
        farm.build_facility("flower_garden")
        for _ in range(10):
            farm.advance_day()
            # 成熟就收
            p = farm.state.plots[0]
            if p["crop"] and crops.days_to_mature(farm, p) == 0:
                farm.harvest(0)
            # 订单能交就交
            for o in farm.orders():
                if farm.state.count_crop(o["crop"]) >= o["quantity"]:
                    farm.deliver_order(o["id"])
                    break
        self.assertEqual(farm.day, 10)
        self.assertGreater(farm.state.stats["harvested"], 0)
        self.assertGreater(sum(farm.state.products.values()), 0)
        self.assertGreater(farm.state.stats["visitor_income"], 0)


class TestDeterminism(unittest.TestCase):
    def _run_script(self):
        """固定的操作+推进脚本，返回最终状态。"""
        farm = Farm.new(seed=21, data=DATA, money=20000)
        farm.plant(0, "lettuce")
        farm.plant(1, "strawberry")
        farm.buy_animal("chicken")
        farm.build_facility("camp_site")
        farm.improve_variety("lettuce")
        for _ in range(8):
            farm.advance_day()
            for i, p in enumerate(farm.state.plots):
                if p["crop"] and crops.days_to_mature(farm, p) == 0:
                    farm.harvest(i)
            for o in farm.orders():
                if farm.state.count_crop(o["crop"]) >= o["quantity"]:
                    farm.deliver_order(o["id"])
                    break
        return farm.state.to_dict()

    def test_same_seed_same_script_same_result(self):
        self.assertEqual(self._run_script(), self._run_script())

    def test_different_seed_different_result(self):
        farm_a = Farm.new(seed=1, data=DATA, money=20000)
        farm_b = Farm.new(seed=2, data=DATA, money=20000)
        for f in (farm_a, farm_b):
            f.build_facility("camp_site")
            for _ in range(6):
                f.advance_day()
        # 游客波动与订单生成不同 → 状态几乎必然不同
        self.assertNotEqual(farm_a.state.to_dict(), farm_b.state.to_dict())


if __name__ == "__main__":
    unittest.main()