"""设施与游客系统测试：建造/吸引力/游客数/消费收入。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import facilities
from game.config import (BASE_VISITORS, START_MONEY, VISITORS_PER_ATTRACTION,
                         load_game_data)
from game.day import Farm
from game.models import FacilityError

DATA = load_game_data()


def make_farm(seed=1, money=10000):
    return Farm.new(seed=seed, data=DATA, money=money)


class TestBuild(unittest.TestCase):
    def test_build_deducts_cost_and_gains_image(self):
        farm = make_farm(money=START_MONEY)
        img0 = farm.image
        f = farm.build_facility("camp_site")
        self.assertEqual(f["kind"], "camp_site")
        self.assertEqual(len(farm.state.facilities), 1)
        self.assertEqual(farm.money, START_MONEY - DATA.facilities["camp_site"]["cost"])
        self.assertEqual(farm.image, img0 + facilities.FACILITY_IMAGE_GAIN)
        self.assertEqual(farm.state.stats["facilities_built"], 1)

    def test_build_insufficient_money(self):
        farm = make_farm(money=100)
        with self.assertRaises(FacilityError):
            farm.build_facility("hot_air_balloon")

    def test_build_unknown_facility(self):
        farm = make_farm()
        with self.assertRaises(FacilityError):
            farm.build_facility("space_port")

    def test_attraction_sums(self):
        farm = make_farm(money=10000)
        self.assertEqual(farm.total_attraction(), 0)
        farm.build_facility("camp_site")       # +10
        farm.build_facility("flower_garden")   # +6
        self.assertEqual(farm.total_attraction(), 16)


class TestVisitors(unittest.TestCase):
    def test_visitors_without_facilities_at_least_base(self):
        farm = make_farm()
        for _ in range(10):
            self.assertGreaterEqual(facilities.compute_visitors(farm), BASE_VISITORS)

    def test_visitors_with_attraction_meet_formula_floor(self):
        farm = make_farm()
        farm.build_facility("camp_site")  # attraction=10 → 基础 2 + 5 = 7
        floor = int(BASE_VISITORS + 10 * VISITORS_PER_ATTRACTION)
        for _ in range(10):
            self.assertGreaterEqual(facilities.compute_visitors(farm), floor)

    def test_more_facilities_more_visitors_on_average(self):
        plain = make_farm(seed=3)
        fancy = make_farm(seed=3)
        fancy.build_facility("hot_air_balloon")  # attraction=35
        avg_plain = sum(facilities.compute_visitors(plain) for _ in range(50)) / 50
        avg_fancy = sum(facilities.compute_visitors(fancy) for _ in range(50)) / 50
        self.assertGreater(avg_fancy, avg_plain)

    def test_daily_income_added_to_money(self):
        farm = make_farm()
        farm.build_facility("camp_site")
        before = farm.money
        visitors, income = facilities.daily_income(farm)
        self.assertGreater(visitors, 0)
        self.assertGreater(income, 0)
        self.assertEqual(farm.money, before + income)
        self.assertEqual(farm.state.stats["visitor_income"], income)

    def test_image_raises_spend_per_visitor(self):
        farm = make_farm()
        low = facilities.spend_per_visitor(farm)
        farm.state.image = 50
        high = facilities.spend_per_visitor(farm)
        self.assertGreater(high, low)


if __name__ == "__main__":
    unittest.main()