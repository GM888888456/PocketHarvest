"""动物系统测试：购买/成熟/周期产出/出售。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.config import load_game_data
from game.day import Farm
from game.models import AnimalError

DATA = load_game_data()


def make_farm(seed=1, money=10000):
    return Farm.new(seed=seed, data=DATA, money=money)


class TestBuy(unittest.TestCase):
    def test_buy_deducts_and_records(self):
        farm = make_farm(money=5000)
        a = farm.buy_animal("chicken")
        self.assertEqual(a["kind"], "chicken")
        self.assertEqual(a["id"], 1)
        self.assertEqual(a["bought_day"], 0)
        self.assertEqual(farm.money, 5000 - DATA.animals["chicken"]["cost"])
        self.assertEqual(len(farm.state.animals), 1)
        self.assertEqual(farm.state.stats["animals_bought"], 1)

    def test_buy_insufficient_money(self):
        farm = make_farm(money=10)
        with self.assertRaises(AnimalError):
            farm.buy_animal("cow")

    def test_buy_unknown_animal(self):
        farm = make_farm()
        with self.assertRaises(AnimalError):
            farm.buy_animal("dragon")

    def test_ids_increment(self):
        farm = make_farm(money=10000)
        a1 = farm.buy_animal("chicken")
        a2 = farm.buy_animal("chicken")
        self.assertEqual((a1["id"], a2["id"]), (1, 2))


class TestProduction(unittest.TestCase):
    def test_chicken_produces_egg_daily_after_maturity(self):
        farm = make_farm()
        farm.buy_animal("chicken")  # mature_days=1, produce_every=1
        farm.advance_day()  # age=1 → 产出
        self.assertEqual(farm.state.products.get("egg", 0), 1)
        farm.advance_day()  # age=2 → 再产出
        self.assertEqual(farm.state.products.get("egg", 0), 2)

    def test_cow_produces_on_schedule(self):
        farm = make_farm()
        cfg = DATA.animals["cow"]  # mature_days=3, produce_every=2
        farm.buy_animal("cow")
        for _ in range(cfg["mature_days"] - 1):
            farm.advance_day()
        self.assertEqual(farm.state.products.get("milk", 0), 0)  # age=2 未成熟
        farm.advance_day()  # age=3 → 首次产出
        self.assertEqual(farm.state.products.get("milk", 0), 1)
        farm.advance_day()  # age=4 → 休息
        self.assertEqual(farm.state.products.get("milk", 0), 1)
        farm.advance_day()  # age=5 → 产出
        self.assertEqual(farm.state.products.get("milk", 0), 2)

    def test_no_animals_no_production(self):
        farm = make_farm()
        farm.advance_day()
        self.assertEqual(sum(farm.state.products.values()), 0)


class TestSellProducts(unittest.TestCase):
    def test_sell_specific_product(self):
        farm = make_farm()
        farm.buy_animal("chicken")
        farm.advance_day()
        n = farm.state.products["egg"]
        before = farm.money
        total, count = farm.sell_products("egg")
        self.assertEqual(count, n)
        self.assertEqual(total, n * DATA.animals["chicken"]["product_price"])
        self.assertEqual(farm.money, before + total)
        self.assertEqual(farm.state.products.get("egg", 0), 0)
        self.assertEqual(farm.state.stats["animal_sales"], total)

    def test_sell_all_products(self):
        farm = make_farm(money=10000)
        farm.buy_animal("chicken")
        farm.buy_animal("sheep")  # mature_days=2
        farm.advance_day()  # 鸡产蛋；羊未成熟
        farm.advance_day()  # 鸡产蛋；羊(age2)产毛
        self.assertEqual(farm.state.products.get("egg", 0), 2)
        self.assertEqual(farm.state.products.get("wool", 0), 1)
        before = farm.money
        total, count = farm.sell_products()
        self.assertEqual(count, 3)
        self.assertEqual(total, 2 * DATA.animals["chicken"]["product_price"]
                         + DATA.animals["sheep"]["product_price"])
        self.assertEqual(farm.money, before + total)
        self.assertEqual(sum(farm.state.products.values()), 0)

    def test_sell_nothing_returns_zero(self):
        farm = make_farm()
        self.assertEqual(farm.sell_products("egg"), (0, 0))


if __name__ == "__main__":
    unittest.main()