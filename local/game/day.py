"""天数推进循环与 Farm 主控类。

Farm 持有三样东西：FarmState（纯数据）、GameData（静态数据表）、
random.Random(seed)（注入的确定性 RNG）。所有随机事件（游客波动、
订单生成）都只经由 farm.rng，因此同种子 + 同操作序列 => 完全可重放。

advance_day() 一天的结算顺序：
    1. day += 1
    2. 作物成熟提示（生长本身是被动按天数判定的）
    3. 动物产出结算 (animals.collect)
    4. 游客收入结算 (facilities.daily_income)
    5. 订单过期清理 + 新订单生成 (economy)
"""
import random

from . import animals, crops, economy, facilities
from .config import PLOT_COUNT, START_IMAGE, START_MONEY, load_game_data
from .models import FarmState, make_plot


class Farm:
    """农场主控：封装状态 + 数据 + RNG，对外提供全部操作接口。"""

    def __init__(self, state, data, rng):
        self.state = state
        self.data = data
        self.rng = rng

    @classmethod
    def new(cls, seed=42, data=None, plot_count=PLOT_COUNT, money=START_MONEY):
        """新建农场。data 缺省时加载 local/data/*.json。"""
        data = data if data is not None else load_game_data()
        state = FarmState(
            money=money,
            day=0,
            seed=seed,
            image=START_IMAGE,
            plots=[make_plot(i) for i in range(plot_count)],
            variety_levels={cid: 1 for cid in sorted(data.crops)},
        )
        return cls(state, data, random.Random(seed))

    # --- 只读属性 -----------------------------------------------------------

    @property
    def money(self):
        return self.state.money

    @property
    def day(self):
        return self.state.day

    @property
    def image(self):
        return self.state.image

    # --- 作物系统 ------------------------------------------------------------

    def plant(self, plot_index, crop_id):
        return crops.plant(self, plot_index, crop_id)

    def harvest(self, plot_index):
        return crops.harvest(self, plot_index)

    def improve_variety(self, crop_id):
        return crops.improve_variety(self, crop_id)

    def sell_crops(self, crop_id=None, quality=None):
        return crops.sell_crop(self, crop_id, quality)

    def crop_inventory(self):
        return self.state.crop_inventory()

    def growth_stage(self, plot):
        return crops.growth_stage(self, plot)

    # --- 动物系统 ------------------------------------------------------------

    def buy_animal(self, kind):
        return animals.buy(self, kind)

    def sell_products(self, product_id=None):
        return animals.sell_product(self, product_id)

    # --- 设施系统 ------------------------------------------------------------

    def build_facility(self, kind):
        return facilities.build(self, kind)

    def total_attraction(self):
        return facilities.total_attraction(self)

    # --- 经济 / 订单 -----------------------------------------------------------

    def orders(self):
        """当前订单的副本列表。"""
        return [dict(o) for o in self.state.orders]

    def deliver_order(self, order_id):
        return economy.deliver_order(self, order_id)

    # --- 天数推进 ---------------------------------------------------------------

    def advance_day(self):
        """推进一天，返回当日事件文本列表（供演示/日志）。"""
        s = self.state
        s.day += 1
        events = [f"—— 第 {s.day} 天 ——"]

        # 1) 作物成熟提示
        for i, plot in enumerate(s.plots):
            if plot["crop"] is None:
                continue
            stage, total, mature = crops.growth_stage(self, plot)
            if mature and s.day == plot["planted_day"] + crops.crop_cfg(self, plot["crop"])["grow_days"]:
                cfg = crops.crop_cfg(self, plot["crop"])
                events.append(f"  田地{i + 1}：{cfg['label']} 成熟了，可以收获！")

        # 2) 动物产出
        produced = animals.collect(self)
        if produced:
            desc = "、".join(f"{animals.product_label(self, pid)}×{n}"
                             for pid, n in sorted(produced.items()))
            events.append(f"  动物产出：{desc}")

        # 3) 游客收入
        visitors, income = facilities.daily_income(self)
        events.append(f"  游客 {visitors} 人，消费收入 ¥{income}")

        # 4) 订单：过期清理 + 新订单
        for o in economy.expire_orders(self):
            events.append(f"  出荷依頼 #{o['id']} 已过期，撤销（形象未变）")
        for o in economy.maybe_generate_orders(self):
            label = self.data.crops[o["crop"]]["label"]
            events.append(
                f"  新的出荷依頼：{label}×{o['quantity']}，报酬 ¥{o['reward']}"
                f"（第 {o['expires_day']} 天前交付）")

        return events

    # --- 展示 -------------------------------------------------------------------

    def status(self):
        """多行状态摘要（演示与调试用）。"""
        s = self.state
        lines = [f"第 {s.day} 天 | 金钱 ¥{s.money} | 形象 {s.image}/{100} | 种子 {s.seed}"]

        planted = []
        for i, p in enumerate(s.plots):
            if p["crop"]:
                cfg = self.data.crops[p["crop"]]
                left = crops.days_to_mature(self, p)
                state = "已成熟" if left == 0 else f"还需{left}天成熟"
                planted.append(f"  田地{i + 1}：{cfg['label']}（品质Lv{p['quality']}，{state}）")
        lines.extend(planted or ["  （没有种植作物）"])

        if s.animals:
            counts = {}
            for a in s.animals:
                counts[a["kind"]] = counts.get(a["kind"], 0) + 1
            desc = "、".join(f"{self.data.animals[k]['label']}×{n}"
                             for k, n in sorted(counts.items()))
            lines.append(f"  动物：{desc}")

        if s.facilities:
            counts = {}
            for f in s.facilities:
                counts[f["kind"]] = counts.get(f["kind"], 0) + 1
            desc = "、".join(f"{self.data.facilities[k]['label']}×{n}"
                             for k, n in sorted(counts.items()))
            lines.append(f"  设施：{desc}（吸引力 {self.total_attraction()}）")

        inv = s.crop_inventory()
        if inv:
            desc = "、".join(
                f"{self.data.crops[c]['label']}(Lv{q}×{n})"
                for c, qs in sorted(inv.items()) for q, n in sorted(qs.items()))
            lines.append(f"  作物库存：{desc}")

        if s.products:
            desc = "、".join(f"{animals.product_label(self, p)}×{n}"
                             for p, n in sorted(s.products.items()))
            lines.append(f"  名産品：{desc}")

        if s.orders:
            for o in s.orders:
                label = self.data.crops[o["crop"]]["label"]
                lines.append(f"  订单#{o['id']}：{label}×{o['quantity']} → ¥{o['reward']}"
                             f"（第{o['expires_day']}天前）")
        else:
            lines.append("  （没有出荷依頼）")

        return "\n".join(lines)