"""作物系统：种植 → 按天数多阶段生长 → 成熟收获 → 品种改良 → 出售。

生长模型：plot 记录 planted_day 与 quality；成熟判定为
    day >= planted_day + grow_days
收获时按当前品种等级 (variety_levels) 写入库存品质，库存品质决定售价倍率。
品种改良 (improve_variety) 消耗金钱提升 variety_levels，从而提升后续收获品质与售价。
"""
from . import config, economy
from .models import CropError


# ---------------------------------------------------------------------------
# 查询
# ---------------------------------------------------------------------------

def crop_cfg(farm, crop_id):
    cfg = farm.data.crops.get(crop_id)
    if cfg is None:
        raise CropError(f"未知作物: {crop_id}")
    return cfg


def growth_stage(farm, plot):
    """返回 (stage_index, total_stages, mature)。多阶段：把 grow_days 均分为 3 个可视阶段。"""
    if plot["crop"] is None:
        return 0, 3, False
    cfg = crop_cfg(farm, plot["crop"])
    total = cfg["grow_days"]
    elapsed = farm.state.day - plot["planted_day"]
    if elapsed >= total:
        return 3, 3, True
    # 未成熟：按进度映射到 0..2 阶段
    stage = min(2, (elapsed * 3) // total) if total else 0
    return stage, 3, False


def days_to_mature(farm, plot):
    """距离成熟还需要的天数（0 表示已成熟）。"""
    if plot["crop"] is None:
        return 0
    cfg = crop_cfg(farm, plot["crop"])
    return max(0, cfg["grow_days"] - (farm.state.day - plot["planted_day"]))


def unit_price(farm, crop_id, quality):
    """单件售价 = 基础价 * 品质倍率（向下取整）。"""
    cfg = crop_cfg(farm, crop_id)
    mult = config.QUALITY_PRICE_MULT.get(quality, 1.0)
    return int(cfg["base_price"] * mult)


# ---------------------------------------------------------------------------
# 操作
# ---------------------------------------------------------------------------

def plant(farm, plot_index, crop_id):
    """在指定田地块种植作物，扣除种子费。"""
    s = farm.state
    if not (0 <= plot_index < len(s.plots)):
        raise CropError(f"田地编号越界: {plot_index}")
    plot = s.plots[plot_index]
    if plot["crop"] is not None:
        raise CropError(f"田地 #{plot_index} 已有作物，无法种植")
    cfg = crop_cfg(farm, crop_id)
    if s.money < cfg["seed_cost"]:
        raise CropError(f"金钱不足: 种子需要 ¥{cfg['seed_cost']}")
    economy.spend(farm, cfg["seed_cost"])
    plot["crop"] = crop_id
    plot["planted_day"] = s.day
    # 种植时继承当前品种等级作为初始品质
    plot["quality"] = s.variety_levels.get(crop_id, 1)
    s.stats["planted"] += 1
    return dict(plot)


def harvest(farm, plot_index):
    """收获成熟作物入库存，清空田地。未成熟抛 CropError。"""
    s = farm.state
    if not (0 <= plot_index < len(s.plots)):
        raise CropError(f"田地编号越界: {plot_index}")
    plot = s.plots[plot_index]
    if plot["crop"] is None:
        raise CropError(f"田地 #{plot_index} 没有作物")
    cfg = crop_cfg(farm, plot["crop"])
    if not growth_stage(farm, plot)[2]:
        raise CropError(f"作物尚未成熟（还需 {days_to_mature(farm, plot)} 天）")
    crop_id = plot["crop"]
    quality = s.variety_levels.get(crop_id, 1)
    count = cfg["yield"]
    s.add_crop_item(crop_id, quality, count)
    plot["crop"] = None
    plot["planted_day"] = 0
    plot["quality"] = 1
    s.stats["harvested"] += count
    economy.add_image(farm, 1)  # 每次收获 +1 形象
    return {"crop": crop_id, "quality": quality, "count": count}


def improve_variety(farm, crop_id):
    """品种改良：消耗金钱提升该作物品种等级（+1），封顶 MAX_QUALITY。"""
    s = farm.state
    cfg = crop_cfg(farm, crop_id)  # 校验存在
    current = s.variety_levels.get(crop_id, 1)
    if current >= config.MAX_QUALITY:
        raise CropError(f"{cfg['label']} 品种已达最高品质 Lv{config.MAX_QUALITY}")
    cost = config.IMPROVE_COST_PER_LEVEL * current
    if s.money < cost:
        raise CropError(f"金钱不足: 改良到 Lv{current + 1} 需要 ¥{cost}")
    economy.spend(farm, cost)
    s.variety_levels[crop_id] = current + 1
    economy.add_image(farm, 2)  # 改良成功 +2 形象
    return {"crop": crop_id, "level": current + 1, "cost": cost}


def sell_crop(farm, crop_id=None, quality=None):
    """出售库存作物。crop_id 为 None 时出售全部；quality 为 None 时不限品质。
    返回 (总收入, 出售件数)。"""
    s = farm.state
    total = 0
    count = 0
    remaining = []
    for it in s.crop_items:
        match_crop = crop_id is None or it["crop"] == crop_id
        match_q = quality is None or it["quality"] == quality
        if match_crop and match_q:
            total += unit_price(farm, it["crop"], it["quality"])
            count += 1
        else:
            remaining.append(it)
    s.crop_items = remaining
    if count:
        economy.earn(farm, total, "crop_sales")
    return total, count