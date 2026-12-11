"""作物系统测试：种植/生长/收获/品种改良/出售。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import crops
from game.config import load_game_data
from game.day import Farm
from game.models import CropError

DATA = load_game_data()


def make_farm(seed=1, money=10000):
    return Farm.new(seed=seed, data=DATA, money=money)


class TestPlanting(unittest.TestCase):
    def test_plant_deducts_cost_and_records(self):
        farm = make_farm()
        before = farm.money
        farm.plant(0, "lettuce")
        self.assertEqual(farm.money, before - DATA.crops["lettuce"]["seed_cost"])
        plot = farm.state.plots[0]
        self.assertEqual(plot["crop"], "lettuce")
        self.assertEqual(plot["planted_day"], 0)
        self.assertEqual(farm.state.stats["planted"], 1)

    def test_plant_on_occupied_raises(self):
        farm = make_farm()
        farm.plant(0, "lettuce")
        with self.assertRaises(CropError):
            farm.plant(0, "tomato")

    def test_plant_insufficient_money(self):
        farm = make_farm(money=10)
        with self.assertRaises(CropError):
            farm.plant(0, "corn")

    def test_plant_unknown_crop(self):
        farm = make_farm()
        with self.assertRaises(CropError):
            farm.plant(0, "dragonfruit")

    def test_plant_out_of_range(self):
        farm = make_farm()
        with self.assertRaises(CropError):
            farm.plant(99, "lettuce")


class TestGrowthAndHarvest(unittest.TestCase):
    def test_harvest_before_mature_raises(self):
        farm = make_farm()
        farm.plant(0, "lettuce")  # grow_days = 2
        with self.assertRaises(CropError):
            farm.harvest(0)

    def test_lettuce_matures_in_exactly_2_days(self):
        farm = make_farm()
        farm.plant(0, "lettuce")
        farm.advance_day()  # 第1天
        self.assertFalse(crops.growth_stage(farm, farm.state.plots[0])[2])
        with self.assertRaises(CropError):
            farm.harvest(0)
        farm.advance_day()  # 第2天，成熟
        self.assertTrue(crops.growth_stage(farm, farm.state.plots[0])[2])
        res = farm.harvest(0)
        self.assertEqual(res["crop"], "lettuce")
        self.assertEqual(res["count"], DATA.crops["lettuce"]["yield"])
        self.assertEqual(farm.state.count_crop("lettuce"), res["count"])
        self.assertIsNone(farm.state.plots[0]["crop"])
        self.assertEqual(farm.state.stats["harvested"], res["count"])

    def test_harvest_quality_follows_variety_level(self):
        farm = make_farm()
        farm.improve_variety("lettuce")  # Lv2
        farm.plant(0, "lettuce")
        farm.advance_day()
        farm.advance_day()
        res = farm.harvest(0)
        self.assertEqual(res["quality"], 2)
        for it in farm.state.crop_items:
            self.assertEqual(it["quality"], 2)

    def test_unit_price_uses_quality_multiplier(self):
        farm = make_farm()
        base = DATA.crops["lettuce"]["base_price"]
        self.assertEqual(crops.unit_price(farm, "lettuce", 1), int(base * 1.0))
        self.assertEqual(crops.unit_price(farm, "lettuce", 5), int(base * 3.0))


class TestImproveVariety(unittest.TestCase):
    def test_improve_raises_level_and_charges(self):
        farm = make_farm(money=1000)
        r = farm.improve_variety("strawberry")
        self.assertEqual(r["level"], 2)
        self.assertEqual(r["cost"], 150)  # IMPROVE_COST_PER_LEVEL * 1
        self.assertEqual(farm.state.variety_levels["strawberry"], 2)
        self.assertEqual(farm.money, 1000 - 150)

    def test_improve_cost_scales_with_level(self):
        farm = make_farm(money=10**9)
        farm.improve_variety("lettuce")  # 1→2 花 150
        r = farm.improve_variety("lettuce")  # 2→3 花 300
        self.assertEqual(r["cost"], 300)

    def test_improve_caps_at_max_quality(self):
        farm = make_farm(money=10**9)
        for _ in range(4):
            farm.improve_variety("lettuce")
        self.assertEqual(farm.state.variety_levels["lettuce"], 5)
        with self.assertRaises(CropError):
            farm.improve_variety("lettuce")

    def test_improve_insufficient_money(self):
        farm = make_farm(money=100)
        with self.assertRaises(CropError):
            farm.improve_variety("lettuce")  # 需要 150


class TestSellCrops(unittest.TestCase):
    def test_sell_all_items_of_crop(self):
        farm = make_farm()
        farm.plant(0, "lettuce")
        farm.advance_day()
        farm.advance_day()
        farm.harvest(0)
        n = farm.state.count_crop("lettuce")
        before = farm.money
        total, count = farm.sell_crops("lettuce")
        self.assertEqual(count, n)
        self.assertEqual(total, n * DATA.crops["lettuce"]["base_price"])  # Lv1 倍率 1.0
        self.assertEqual(farm.money, before + total)
        self.assertEqual(farm.state.count_crop("lettuce"), 0)
        self.assertEqual(farm.state.stats["crop_sales"], total)

    def test_sell_nothing_returns_zero(self):
        farm = make_farm()
        self.assertEqual(farm.sell_crops("lettuce"), (0, 0))
        self.assertEqual(farm.money, 10000)

    def test_sell_by_quality_filter(self):
        farm = make_farm()
        farm.state.add_crop_item("lettuce", 1, 2)
        farm.state.add_crop_item("lettuce", 3, 1)
        total, count = farm.sell_crops("lettuce", quality=3)
        self.assertEqual(count, 1)
        self.assertEqual(total, crops.unit_price(farm, "lettuce", 3))
        self.assertEqual(farm.state.count_crop("lettuce"), 2)


if __name__ == "__main__":
    unittest.main()