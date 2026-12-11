"""核心数据模型：纯数据结构 + 序列化，不含玩法规则逻辑。

所有状态字段均为 JSON 可序列化的基础类型（dict/list/int/str），
因此存档 (save.py) 可以直接 dump，移植到 iOS/HTML5 时也可原样映射。
"""
from dataclasses import dataclass, field


# ---------------------------------------------------------------------------
# 错误类型层次（全部继承 GameError，便于上层统一捕获）
# ---------------------------------------------------------------------------

class GameError(Exception):
    """所有游戏内错误的基类。"""


class DataError(GameError):
    """数据文件缺失或格式错误。"""


class CropError(GameError):
    """作物相关操作错误（种植/收获/改良）。"""


class AnimalError(GameError):
    """动物相关操作错误（购买/产出/出售）。"""


class FacilityError(GameError):
    """设施相关操作错误（建造）。"""


class OrderError(GameError):
    """出荷依頼（订单）相关错误（生成/交付/过期）。"""


class SaveError(GameError):
    """存档相关错误（路径/版本/损坏）。"""


# ---------------------------------------------------------------------------
# 统计与工厂函数
# ---------------------------------------------------------------------------

STAT_KEYS = (
    "planted", "harvested", "orders_completed", "animals_bought",
    "facilities_built", "spent", "crop_sales", "animal_sales",
    "visitor_income", "order_rewards",
)


def default_stats():
    """全零统计字典（新农场用）。"""
    return {k: 0 for k in STAT_KEYS}


def make_plot(index):
    """一块空田地。"""
    return {"index": index, "crop": None, "planted_day": 0, "quality": 1}


# ---------------------------------------------------------------------------
# 农场状态
# ---------------------------------------------------------------------------

@dataclass
class FarmState:
    """一次存档对应的完整农场状态。

    字段说明：
    - money           金钱（整数，所有价格向下取整）
    - day             当前天数（新农场为 0，advance_day 后 +1）
    - seed            创建农场的随机种子（用于确定性重放/演示）
    - image           农场形象/品牌值（0..MAX_IMAGE，影响游客消费）
    - plots           田地块列表，元素为 make_plot() 结构的 dict
    - animals         动物列表 [{"id", "kind", "bought_day"}]
    - facilities      设施列表 [{"kind", "built_day"}]
    - crop_items      已收获作物库存 [{"crop": id, "quality": 1..5}]
    - products        名産品库存 {product_id: count}
    - orders          进行中的出荷依頼 [{"id","crop","quantity","reward","expires_day"}]
    - variety_levels  各作物品种品质等级 {crop_id: 1..5}（品种改良结果）
    - next_animal_id / next_order_id  自增 id
    - stats           累计统计（见 STAT_KEYS）
    """

    money: int = 0
    day: int = 0
    seed: int = 0
    image: int = 0
    plots: list = field(default_factory=list)
    animals: list = field(default_factory=list)
    facilities: list = field(default_factory=list)
    crop_items: list = field(default_factory=list)
    products: dict = field(default_factory=dict)
    orders: list = field(default_factory=list)
    variety_levels: dict = field(default_factory=dict)
    next_animal_id: int = 1
    next_order_id: int = 1
    stats: dict = field(default_factory=default_stats)

    # -- 作物库存辅助 ------------------------------------------------------

    def add_crop_item(self, crop, quality, count=1):
        for _ in range(count):
            self.crop_items.append({"crop": crop, "quality": quality})

    def count_crop(self, crop):
        return sum(1 for it in self.crop_items if it["crop"] == crop)

    def remove_crop_items(self, crop, count):
        """移除至多 count 个指定作物（优先移除低品质，保留品牌蔬菜），返回实际移除数。"""
        idxs = [i for i, it in enumerate(self.crop_items) if it["crop"] == crop]
        idxs.sort(key=lambda i: self.crop_items[i]["quality"])
        removed = idxs[:count]
        for i in sorted(removed, reverse=True):
            del self.crop_items[i]
        return len(removed)

    def crop_inventory(self):
        """{crop_id: {quality: count}} 形式的库存汇总。"""
        inv = {}
        for it in self.crop_items:
            inv.setdefault(it["crop"], {})
            q = it["quality"]
            inv[it["crop"]][q] = inv[it["crop"]].get(q, 0) + 1
        return inv

    # -- 名産品辅助 ---------------------------------------------------------

    def add_product(self, product, count=1):
        self.products[product] = self.products.get(product, 0) + count

    # -- 序列化 -------------------------------------------------------------

    def to_dict(self):
        return {
            "money": self.money,
            "day": self.day,
            "seed": self.seed,
            "image": self.image,
            "plots": [dict(p) for p in self.plots],
            "animals": [dict(a) for a in self.animals],
            "facilities": [dict(f) for f in self.facilities],
            "crop_items": [dict(it) for it in self.crop_items],
            "products": dict(self.products),
            "orders": [dict(o) for o in self.orders],
            "variety_levels": dict(self.variety_levels),
            "next_animal_id": self.next_animal_id,
            "next_order_id": self.next_order_id,
            "stats": dict(self.stats),
        }

    @classmethod
    def from_dict(cls, d):
        """从 dict 重建；缺失的可选字段用默认值（向前兼容旧档）。"""
        stats = default_stats()
        stats.update(d.get("stats") or {})
        return cls(
            money=d.get("money", 0),
            day=d.get("day", 0),
            seed=d.get("seed", 0),
            image=d.get("image", 0),
            plots=[dict(p) for p in d.get("plots", [])],
            animals=[dict(a) for a in d.get("animals", [])],
            facilities=[dict(f) for f in d.get("facilities", [])],
            crop_items=[dict(it) for it in d.get("crop_items", [])],
            products=dict(d.get("products", {})),
            orders=[dict(o) for o in d.get("orders", [])],
            variety_levels=dict(d.get("variety_levels", {})),
            next_animal_id=d.get("next_animal_id", 1),
            next_order_id=d.get("next_order_id", 1),
            stats=stats,
        )