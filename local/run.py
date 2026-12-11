#!/usr/bin/env python3
"""《晴空农场物语》本地版 — 命令行演示。

完整走一遍核心经营闭环：
    新农场 → 种植 → 推进天数 → 收获 → 品种改良 → 买动物 → 建设施
    → 接订单/交订单 → 继续推进 → 出售 → 存档 → 读档校验（含确定性重放校验）

用法：
    python3 run.py                        # 默认种子 20261211，存档槽 demo
    python3 run.py --seed 7 --days 10 --slot myfarm
"""
import argparse
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from game import crops as crops_mod
from game.config import DEFAULT_SAVE_DIR, load_game_data
from game.day import Farm
from game.save import SaveManager


def show(events):
    for line in events:
        print(line)


def main(argv=None):
    parser = argparse.ArgumentParser(description="PocketHarvest 本地版演示")
    parser.add_argument("--seed", type=int, default=20261211, help="随机种子（默认 20261211）")
    parser.add_argument("--days", type=int, default=8, help="演示后段推进的天数（默认 8）")
    parser.add_argument("--slot", default="demo", help="存档槽名（默认 demo → saves/demo.json）")
    args = parser.parse_args(argv)

    data = load_game_data()
    print("=" * 62)
    print("《晴空农场物语》本地版演示  PocketHarvest local prototype v0.1")
    print("=" * 62)

    # [1] 新农场
    farm = Farm.new(seed=args.seed, data=data)
    print("\n[1] 新建农场（初始资金 ¥{}，8 块田地）:".format(farm.money))
    print(farm.status())

    # [2] 种植
    print("\n[2] 种植作物：生菜×2（田地1/2）、番茄×1（田地3）")
    farm.plant(0, "lettuce")
    farm.plant(1, "lettuce")
    farm.plant(2, "tomato")
    print(f"    支付种子费后剩余 ¥{farm.money}")

    # [3] 推进两天（生菜 2 天成熟）
    print("\n[3] 推进 2 天：")
    show(farm.advance_day())
    show(farm.advance_day())

    # [4] 收获
    print("\n[4] 收获成熟作物：")
    print(f"    田地1 → {farm.harvest(0)}")
    print(f"    田地2 → {farm.harvest(1)}")
    print(f"    当前库存：{farm.crop_inventory()}")

    # [5] 品种改良
    print("\n[5] 品种改良（培育品牌蔬菜）：生菜 Lv1 → Lv2")
    r = farm.improve_variety("lettuce")
    print(f"    花费 ¥{r['cost']}，生菜品种等级现为 Lv{r['level']}（收获品质与售价随之提升）")

    # [6] 补种改良后的生菜
    farm.plant(0, "lettuce")
    print(f"\n[6] 在田地1补种生菜（将继承 Lv{farm.state.variety_levels['lettuce']} 品质），"
          f"剩余 ¥{farm.money}")

    # [7] 买动物
    print("\n[7] 购买动物：")
    a = farm.buy_animal("chicken")
    print(f"    买入{data.animals[a['kind']]['label']} #{a['id']}（¥{data.animals['chicken']['cost']}），"
          f"成熟后每日产鸡蛋，剩余 ¥{farm.money}")

    # [8] 建设施
    print("\n[8] 建造观光设施：")
    farm.build_facility("flower_garden")
    farm.build_facility("camp_site")
    print(f"    建成 花坛 + 露营field，总吸引力 {farm.total_attraction()}，"
          f"农场形象升至 {farm.image}")

    # [9] 订单
    print("\n[9] 当前出荷依頼（商店订单）：")
    orders = farm.orders()
    if not orders:
        print("    （暂无，推进天数后会自动生成）")
    for o in orders:
        label = data.crops[o["crop"]]["label"]
        print(f"    #{o['id']}：{label}×{o['quantity']} → 报酬 ¥{o['reward']}（第{o['expires_day']}天前）")

    # [10] 推进若干天：收获成熟作物、能交就交订单
    print(f"\n[10] 推进 {args.days} 天（自动收获成熟作物、尝试交付订单）：")
    for _ in range(args.days):
        show(farm.advance_day())
        for i, p in enumerate(farm.state.plots):
            if p["crop"] and crops_mod.days_to_mature(farm, p) == 0:
                res = farm.harvest(i)
                print(f"    ✔ 收获田地{i + 1}：{data.crops[res['crop']]['label']}×{res['count']}"
                      f"（品质Lv{res['quality']}）")
        for o in farm.orders():
            if farm.state.count_crop(o["crop"]) >= o["quantity"]:
                done = farm.deliver_order(o["id"])
                print(f"    ✔ 完成订单#{done['id']}：交付{data.crops[done['crop']]['label']}"
                      f"×{done['quantity']} → +¥{done['reward']}，形象+5")
                break

    # [11] 出售库存
    print("\n[11] 出售剩余库存：")
    crop_income, crop_n = farm.sell_crops()
    prod_income, prod_n = farm.sell_products()
    print(f"    作物 {crop_n} 件 → ¥{crop_income}；名産品 {prod_n} 件 → ¥{prod_income}")
    print(f"    最终金钱 ¥{farm.money}")

    # [12] 状态总览
    print("\n[12] 农场状态总览：")
    print(farm.status())

    # [13] 存档 / 读档 / 确定性校验
    print("\n[13] 存档与读档：")
    sm = SaveManager(DEFAULT_SAVE_DIR)
    path = sm.save(farm, args.slot)
    print(f"    已保存 → {path}")
    reloaded = sm.load(args.slot)
    ok = reloaded.state.to_dict() == farm.state.to_dict()
    print(f"    已读取 ← {path}；状态完全一致：{ok}")
    if not ok:
        raise SystemExit("存档/读档校验失败！")

    # [确定性/连续性校验] 存档里的 RNG 状态被完整恢复，
    # 因此「读档后继续推进」与「原档继续推进」结果逐字段一致。
    farm_snapshot = copy.deepcopy(farm.state)
    for _ in range(3):
        farm.advance_day()
        reloaded.advance_day()
    det = farm.state.to_dict() == reloaded.state.to_dict()
    print(f"    确定性校验（读档后与原档各推进3天，结果一致）：{det}")
    if not det:
        raise SystemExit("确定性校验失败！")
    # 顺带确认推进确实改变了状态（不是空转）
    changed = farm.state.to_dict() != farm_snapshot
    print(f"    推进3天后状态确有变化：{changed}")
    if not changed:
        raise SystemExit("推进后状态无变化，异常！")

    print("\n演示完成 ✔  （存档可用 `python3 run.py --slot {}` 之后继续，或自行 load）".format(args.slot))
    return 0


if __name__ == "__main__":
    sys.exit(main())