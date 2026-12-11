"""动物系统：购买动物 → 成熟后按周期产出名産品（鸡蛋/羊毛/牛奶等）→ 出售。

产出模型：动物记录 bought_day；
    age = day - bought_day
    age >= mature_days 且 (age - mature_days) % produce_every == 0 时产出 1 件。
产出由 day.advance_day() 每日调用 collect() 结算。
"""
from . import economy
from .models import AnimalError


def animal_cfg(farm, kind):
    cfg = farm.data.animals.get(kind)
    if cfg is None:
        raise AnimalError(f"未知动物: {kind}")
    return cfg


def buy(farm, kind):
    """购买一只动物，扣除价款。"""
    s = farm.state
    cfg = animal_cfg(farm, kind)
    if s.money < cfg["cost"]:
        raise AnimalError(f"金钱不足: 购买{cfg['label']}需要 ¥{cfg['cost']}")
    economy.spend(farm, cfg["cost"])
    animal = {"id": s.next_animal_id, "kind": kind, "bought_day": s.day}
    s.next_animal_id += 1
    s.animals.append(animal)
    s.stats["animals_bought"] += 1
    return dict(animal)


def product_label(farm, product_id):
    for cfg in farm.data.animals.values():
        if cfg["product"] == product_id:
            return cfg["product_label"]
    return product_id


def collect(farm):
    """每日结算：返回 {product_id: 本次产量}，并写入库存。由 advance_day 调用。"""
    s = farm.state
    produced = {}
    for a in s.animals:
        cfg = animal_cfg(farm, a["kind"])
        age = s.day - a["bought_day"]
        if age >= cfg["mature_days"] and (age - cfg["mature_days"]) % cfg["produce_every"] == 0:
            produced[cfg["product"]] = produced.get(cfg["product"], 0) + 1
    for pid, n in produced.items():
        s.add_product(pid, n)
    return produced


def sell_product(farm, product_id=None):
    """出售名産品。product_id 为 None 时出售全部。返回 (总收入, 总件数)。"""
    s = farm.state
    total = 0
    count = 0
    for pid, n in list(s.products.items()):
        if product_id is not None and pid != product_id:
            continue
        if n <= 0:
            continue
        cfg = next((c for c in farm.data.animals.values() if c["product"] == pid), None)
        if cfg is None:
            raise AnimalError(f"未知名産品: {pid}")
        total += cfg["product_price"] * n
        count += n
        del s.products[pid]
    if count:
        economy.earn(farm, total, "animal_sales")
    return total, count