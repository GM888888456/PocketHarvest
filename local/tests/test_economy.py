"""经济与订单（出荷依頼）系统测试：生成确定性/字段合法性/交付/过期/形象。"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game import economy
from game.config import (MAX_IMAGE, MAX_ORDERS, ORDER_EXPIRE_DAYS,
                         ORDER_IMAGE_REWARD, load_game_data)
from game.day import Farm
from game.models import OrderError

DATA = load_game_data()


def make_farm(seed=1, money=10000):
    return Farm.new(seed=seed, data=DATA, money=money)


def make_order(farm, crop, qty, reward=500, expires_in=5):
    """测试辅助：手动构造一张订单塞进状态。"""
    order = {"id": farm.state.next_order_id, "crop": crop, "quantity": qty,
             "reward": reward, "expires_day": farm.day + expires_in}
    farm.state.next_order_id += 1
    farm.state.orders.append(order)
    return order


class TestOrderGeneration(unittest.TestCase):
    def test_same_seed_same_order(self):
        f1 = make_farm(seed=99)
        f2 = make_farm(seed=99)
        self.assertEqual(economy.generate_order(f1), economy.generate_order(f2))

    def test_different_seeds_differ_somewhere(self):
        orders = {tuple(sorted(economy.generate_order(make_farm(seed=s)).items()))
                  for s in range(30)}
        self.assertGreater(len(orders), 1)  # 30 个种子应产生不止一种订单

    def test_order_fields_valid(self):
        farm = make_farm()
        o = economy.generate_order(farm)
        self.assertIn(o["crop"], DATA.crops)
        tpl = next(t for t in DATA.orders if t["crop"] == o["crop"])
        self.assertGreaterEqual(o["quantity"], tpl["min_qty"])
        self.assertLessEqual(o["quantity"], tpl["max_qty"])
        self.assertEqual(o["reward"], int(o["quantity"] * DATA.crops[o["crop"]]["base_price"]
                                          * tpl["reward_mult"]))
        self.assertEqual(o["expires_day"], farm.day + ORDER_EXPIRE_DAYS)
        self.assertEqual(o["id"], 1)

    def test_respects_max_orders_cap(self):
        farm = make_farm()
        for _ in range(MAX_ORDERS):
            farm.state.orders.append(economy.generate_order(farm))
        self.assertEqual(economy.maybe_generate_orders(farm), [])
        self.assertEqual(len(farm.state.orders), MAX_ORDERS)


class TestDeliverOrder(unittest.TestCase):
    def test_deliver_pays_reward_and_removes(self):
        farm = make_farm()
        order = make_order(farm, "lettuce", 2)
        farm.state.add_crop_item("lettuce", 1, 3)
        img0, money0 = farm.image, farm.money
        done = farm.deliver_order(order["id"])
        self.assertEqual(done["id"], order["id"])
        self.assertEqual(farm.money, money0 + order["reward"])
        self.assertEqual(farm.image, min(MAX_IMAGE, img0 + ORDER_IMAGE_REWARD))
        self.assertEqual(farm.state.count_crop("lettuce"), 1)  # 3-2
        self.assertEqual(farm.state.orders, [])
        self.assertEqual(farm.state.stats["orders_completed"], 1)
        self.assertEqual(farm.state.stats["order_rewards"], order["reward"])

    def test_deliver_prefers_low_quality_items(self):
        farm = make_farm()
        make_order(farm, "lettuce", 2)
        farm.state.add_crop_item("lettuce", 5, 1)  # 品牌蔬菜
        farm.state.add_crop_item("lettuce", 1, 2)
        farm.deliver_order(farm.state.orders[0]["id"])
        qs = sorted(it["quality"] for it in farm.state.crop_items)
        self.assertEqual(qs, [5])  # 低品质被扣掉，品牌蔬菜保留

    def test_deliver_insufficient_crops_raises(self):
        farm = make_farm()
        order = make_order(farm, "lettuce", 5)
        farm.state.add_crop_item("lettuce", 1, 2)
        money0 = farm.money
        with self.assertRaises(OrderError):
            farm.deliver_order(order["id"])
        self.assertEqual(farm.money, money0)
        self.assertEqual(farm.state.count_crop("lettuce"), 2)
        self.assertEqual(len(farm.state.orders), 1)  # 订单保留

    def test_deliver_unknown_order_raises(self):
        farm = make_farm()
        with self.assertRaises(OrderError):
            farm.deliver_order(999)


class TestExpiry(unittest.TestCase):
    def test_expired_order_removed_by_advance_day(self):
        farm = make_farm()
        make_order(farm, "lettuce", 2, expires_in=1)
        farm.advance_day()  # 第1天：未过期（day <= expires_day）
        self.assertTrue(any(o["id"] == 1 for o in farm.state.orders))
        farm.advance_day()  # 第2天：过期被移除
        self.assertFalse(any(o["id"] == 1 for o in farm.state.orders))

    def test_expire_orders_returns_expired(self):
        farm = make_farm()
        o = make_order(farm, "lettuce", 2, expires_in=0)  # day0 创建，第1天即过期
        expired = economy.expire_orders(farm)
        # 注意：当前 day=0，0 <= 0 未过期
        self.assertEqual(expired, [])
        farm.state.day = 1
        expired = economy.expire_orders(farm)
        self.assertEqual([o["id"] for o in expired], [1])
        self.assertEqual(farm.state.orders, [])


if __name__ == "__main__":
    unittest.main()