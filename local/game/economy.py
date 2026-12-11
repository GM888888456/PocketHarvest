"""经济系统：金钱记账、农场形象/品牌值、出荷依頼（订单）的生成/交付/过期。

金钱与形象是本作的两条核心资源线：
- 金钱 money：支出（种子/动物/设施/改良）与收入（卖作物/名産品/游客/订单）都走这里。
- 形象 image：衡量农场品牌，随收获/建设/完成订单增长，影响游客人均消费。
"""
from . import config
from .models import OrderError


# ---------------------------------------------------------------------------
# 形象 / 品牌值
# ---------------------------------------------------------------------------

def add_image(farm, delta):
    """调整农场形象值，钳制在 [0, MAX_IMAGE]。返回调整后的值。"""
    s = farm.state
    s.image = max(0, min(config.MAX_IMAGE, s.image + delta))
    return s.image


# ---------------------------------------------------------------------------
# 金钱记账（集中入口，便于统计与审计）
# ---------------------------------------------------------------------------

def earn(farm, amount, stat_key):
    """获得金钱并计入对应统计项。"""
    farm.state.money += amount
    farm.state.stats[stat_key] = farm.state.stats.get(stat_key, 0) + amount
    return farm.state.money


def spend(farm, amount, stat_key="spent"):
    """支出金钱并计入统计。余额不足时抛 OrderError 由调用方决定，这里只做记账。"""
    farm.state.money -= amount
    farm.state.stats[stat_key] = farm.state.stats.get(stat_key, 0) + amount
    return farm.state.money


# ---------------------------------------------------------------------------
# 出荷依頼（订单）
# ---------------------------------------------------------------------------

def find_order(farm, order_id):
    for o in farm.state.orders:
        if o["id"] == order_id:
            return o
    return None


def generate_order(farm):
    """用注入的 RNG 依模板生成一张订单（确定性）。"""
    s = farm.state
    tpl = farm.rng.choice(farm.data.orders)
    crop_id = tpl["crop"]
    qty = farm.rng.randint(tpl["min_qty"], tpl["max_qty"])
    base_price = farm.data.crops[crop_id]["base_price"]
    reward = int(qty * base_price * tpl["reward_mult"])
    order = {
        "id": s.next_order_id,
        "crop": crop_id,
        "quantity": qty,
        "reward": reward,
        "expires_day": s.day + config.ORDER_EXPIRE_DAYS,
    }
    s.next_order_id += 1
    return order


def maybe_generate_orders(farm):
    """每日刷新：低于上限时按概率生成 0..n 张新订单，返回新生成的订单列表。"""
    s = farm.state
    generated = []
    while len(s.orders) + len(generated) < config.MAX_ORDERS:
        if farm.rng.random() < config.ORDER_GENERATE_CHANCE:
            generated.append(generate_order(farm))
        else:
            break
    s.orders.extend(generated)
    return generated


def expire_orders(farm):
    """移除过期订单，返回被移除的订单列表。"""
    s = farm.state
    keep, expired = [], []
    for o in s.orders:
        (keep if s.day <= o["expires_day"] else expired).append(o)
    s.orders = keep
    return expired


def deliver_order(farm, order_id):
    """交付订单：扣除对应作物库存，发放金钱与形象奖励。库存不足抛 OrderError。"""
    s = farm.state
    order = find_order(farm, order_id)
    if order is None:
        raise OrderError(f"订单不存在: #{order_id}")
    need = order["quantity"]
    have = s.count_crop(order["crop"])
    if have < need:
        raise OrderError(f"作物不足: 需要 {need} {order['crop']}，现有 {have}")
    s.remove_crop_items(order["crop"], need)
    s.orders = [o for o in s.orders if o["id"] != order_id]
    earn(farm, order["reward"], "order_rewards")
    add_image(farm, config.ORDER_IMAGE_REWARD)
    s.stats["orders_completed"] += 1
    return order