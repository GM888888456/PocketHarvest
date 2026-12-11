"""设施系统：建造观光设施（露营 field/运动设施/热气球等）→ 提升吸引力 → 吸引游客消费。

游客模型（确定性，使用注入 RNG）：
    visitors = BASE_VISITORS + attraction * VISITORS_PER_ATTRACTION + randint(0, VISITOR_NOISE_MAX)
    人均消费 = VISITOR_BASE_SPEND + image * IMAGE_SPEND_BONUS
    当日收入 = int(visitors * 人均消费)
"""
from . import config, economy
from .models import FacilityError

FACILITY_IMAGE_GAIN = 2  # 每建成一座设施的形象奖励


def facility_cfg(farm, kind):
    cfg = farm.data.facilities.get(kind)
    if cfg is None:
        raise FacilityError(f"未知设施: {kind}")
    return cfg


def build(farm, kind):
    """建造一座设施，扣除价款并提升形象。"""
    s = farm.state
    cfg = facility_cfg(farm, kind)
    if s.money < cfg["cost"]:
        raise FacilityError(f"金钱不足: 建造{cfg['label']}需要 ¥{cfg['cost']}")
    economy.spend(farm, cfg["cost"])
    facility = {"kind": kind, "built_day": s.day}
    s.facilities.append(facility)
    s.stats["facilities_built"] += 1
    economy.add_image(farm, FACILITY_IMAGE_GAIN)
    return dict(facility)


def total_attraction(farm):
    """全部设施的吸引力总和。"""
    return sum(facility_cfg(farm, f["kind"])["attraction"] for f in farm.state.facilities)


def compute_visitors(farm):
    """当日游客数（消耗一次 RNG 抽取，保证可测）。"""
    base = config.BASE_VISITORS + total_attraction(farm) * config.VISITORS_PER_ATTRACTION
    noise = farm.rng.randint(0, config.VISITOR_NOISE_MAX)
    return max(0, int(base) + noise)


def spend_per_visitor(farm):
    """人均消费 = 基础消费 + 形象加成。"""
    return config.VISITOR_BASE_SPEND + farm.state.image * config.IMAGE_SPEND_BONUS


def daily_income(farm):
    """结算游客收入：返回 (游客数, 收入)，并把收入记入金钱与统计。"""
    visitors = compute_visitors(farm)
    income = int(visitors * spend_per_visitor(farm))
    economy.earn(farm, income, "visitor_income")
    return visitors, income