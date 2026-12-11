"""全局常量与数据加载。

数值常量集中在此，便于平衡性调整与跨平台移植（iOS/HTML5 可直接照抄本表）。
数据来自 data/*.json，仅用标准库 json 读取，完全离线。
"""
import json
import os

from .models import DataError

# --- 路径 ------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # local/
DEFAULT_DATA_DIR = os.path.join(BASE_DIR, "data")
DEFAULT_SAVE_DIR = os.path.join(BASE_DIR, "saves")

# --- 存档 ------------------------------------------------------------------
SAVE_VERSION = 1  # 存档格式版本号；load 时不匹配则拒绝（见 save.py）

# --- 农场初始值 ------------------------------------------------------------
START_MONEY = 5000      # 新农场初始资金
START_IMAGE = 10        # 新农场初始形象/品牌值
PLOT_COUNT = 8          # 田地格数
MAX_IMAGE = 100         # 形象值上限

# --- 作物 / 品种改良 ---------------------------------------------------------
MAX_QUALITY = 5                                   # 品质（品种等级）上限
QUALITY_PRICE_MULT = {1: 1.0, 2: 1.3, 3: 1.7, 4: 2.2, 5: 3.0}  # 品质售价倍率
IMPROVE_COST_PER_LEVEL = 150                      # Lv L → L+1 改良费 = 150 * L

# --- 设施 / 游客 -------------------------------------------------------------
BASE_VISITORS = 2             # 无任何设施时的基础日游客
VISITORS_PER_ATTRACTION = 0.5  # 每 1 点吸引力的游客数
VISITOR_NOISE_MAX = 3          # 每日游客随机波动上限（用注入 RNG）
VISITOR_BASE_SPEND = 10        # 每位游客基础消费
IMAGE_SPEND_BONUS = 0.2        # 每点农场形象带来的额外人均消费

# --- 订单（出荷依頼） ----------------------------------------------------------
MAX_ORDERS = 3                 # 同时存在的订单上限
ORDER_EXPIRE_DAYS = 5          # 订单有效期（天）
ORDER_GENERATE_CHANCE = 0.75   # 低于上限时，每日生成新订单的概率
ORDER_IMAGE_REWARD = 5         # 完成订单奖励的形象值


class GameData:
    """四张数据表的内存容器（crops/animals/facilities/orders）。"""

    def __init__(self, crops, animals, facilities, orders):
        self.crops = crops
        self.animals = animals
        self.facilities = facilities
        self.orders = orders

    def __repr__(self):
        return (f"<GameData crops={len(self.crops)} animals={len(self.animals)} "
                f"facilities={len(self.facilities)} order_templates={len(self.orders)}>")


def _require(d, key, what):
    if key not in d:
        raise DataError(f"{what} 缺少字段: {key}")
    return d[key]


def load_game_data(data_dir=None):
    """加载并校验 data/*.json；data_dir 缺省为 local/data。"""
    data_dir = data_dir or DEFAULT_DATA_DIR

    def _load(name):
        path = os.path.join(data_dir, name)
        if not os.path.exists(path):
            raise DataError(f"数据文件缺失: {path}")
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    crops = _load("crops.json")
    animals = _load("animals.json")
    facilities = _load("facilities.json")
    orders = _load("orders.json")

    for cid, c in crops.items():
        for k in ("label", "seed_cost", "grow_days", "base_price", "yield"):
            _require(c, k, f"作物 {cid}")
    for aid, a in animals.items():
        for k in ("label", "cost", "product", "product_label",
                  "product_price", "mature_days", "produce_every"):
            _require(a, k, f"动物 {aid}")
    for fid, f_ in facilities.items():
        for k in ("label", "cost", "attraction"):
            _require(f_, k, f"设施 {fid}")
    for i, t in enumerate(orders):
        for k in ("crop", "min_qty", "max_qty", "reward_mult"):
            _require(t, k, f"订单模板 #{i}")
        if t["crop"] not in crops:
            raise DataError(f"订单模板 #{i} 引用了未知作物: {t['crop']}")

    return GameData(crops, animals, facilities, orders)