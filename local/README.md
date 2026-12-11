# 《晴空农场物语》本地版原型（PocketHarvest local prototype）

对应原版：**Kairosoft《大空ヘクタール農園》/《Pocket Harvest》**（iOS JP id830201595 / US id876290893，v2.28，买断制单机，¥800 / $4.99）。
本目录是**纯 Python 3.10 标准库**实现的离线可玩原型：还原其核心经营循环，带真实 `unittest` 测试与 JSON 本地存档。**零第三方依赖、零网络请求。**

---

## 1. 运行方法

```bash
cd local/

# 命令行演示（新农场→种收获→改良→买动物→建设施→接/交订单→推进天数→出售→存档→读档校验）
python3 run.py
python3 run.py --seed 7 --days 12 --slot myfarm   # 自定义种子/天数/存档槽

# 全部单元测试（64 个）
python3 -m unittest discover -s tests -t . -v
```

无需安装任何东西；`run.py` 与测试均可在任意工作目录下运行（内部按 `__file__` 定位 `data/` 与 `saves/`）。

## 2. 文件树

```
local/
├── README.md            本文件
├── run.py               命令行演示入口（13 步完整闭环 + 存/读档自检）
├── game/
│   ├── __init__.py      包说明
│   ├── models.py        FarmState 数据结构 + 错误类型层次（GameError 系）
│   ├── config.py        数值常量表 + data/*.json 加载与校验
│   ├── crops.py         种植/生长阶段/收获/品种改良/出售
│   ├── animals.py       购买/成熟/周期产出/出售名産品
│   ├── facilities.py    建造观光设施/吸引力/游客与消费收入
│   ├── economy.py       金钱记账/农场形象/出荷依頼生成·交付·过期
│   ├── day.py           Farm 主控类 + advance_day() 天数循环
│   └── save.py          SaveManager：JSON 存档（版本号/原子写/RNG 状态）
├── data/                静态数据表（可改数值做平衡，不用动代码）
│   ├── crops.json       4 种作物（生菜/番茄/草莓/玉米）
│   ├── animals.json     3 种动物（鸡/绵羊/奶牛）
│   ├── facilities.json  4 种设施（花坛/露营field/运动设施/热气球）
│   └── orders.json      出荷依頼模板
├── saves/               存档目录（*.json，运行演示后出现 demo.json）
└── tests/               unittest 测试（64 个，全部通过）
    ├── test_crops.py    test_animals.py   test_facilities.py
    ├── test_economy.py  test_dayloop.py   test_save.py
```

## 3. 实现系统 ↔ 原版对应

| 原版系统 | 本地实现 | 说明 |
|---|---|---|
| 田地与作物种植 | `crops.plant` + `FarmState.plots` | 8 块田地格，4 种作物，种子费/生长天数/基础售价/产量各异 |
| 作物多阶段生长 | `crops.growth_stage` | 按 `planted_day + grow_days` 判定成熟，映射 0..2 可视生长阶段 |
| 收获 | `crops.harvest` | 成熟后按作物 `yield` 入库，田地清空 |
| 品牌蔬菜/品质 | `variety_levels` + `QUALITY_PRICE_MULT` | 品质 Lv1–5，售价倍率 1.0/1.3/1.7/2.2/3.0；交付订单时优先扣低品质、保留品牌蔬菜 |
| 品种改良 | `crops.improve_variety` | 耗金钱（150×当前等级）提升该作物品种等级，影响之后收获品质 |
| 动物养殖 | `animals.buy/collect` | 鸡/绵羊/奶牛，成熟期后按周期（`produce_every`）产鸡蛋/羊毛/牛奶 |
| 名産品出售 | `animals.sell_product` | 按 `product_price` 出售库存 |
| 观光设施 | `facilities.build` | 露营 field/运动设施/热气球/花坛，各提供吸引力 |
| 游客/观光收入 | `facilities.compute_visitors/daily_income` | 游客 = 基础 2 + 吸引力×0.5 + 随机波动(0..3)；人均消费 = 10 + 形象×0.2 |
| 农场形象/品牌值 | `economy.add_image` | 0–100；收获+1、建设施+2、改良+2、完成订单+5；影响游客消费 |
| 商店出荷依頼（订单） | `economy.generate_order/deliver_order/expire_orders` | 按模板随机生成「指定作物+数量+报酬」，5 天有效期，最多同挂 3 单 |
| 天数推进 | `Farm.advance_day` | 一天结算：生长→动物产出→游客收入→订单过期/刷新，返回事件日志 |
| 金钱经济 | `economy.earn/spend` + `stats` | 统一记账入口，分类统计（种植/收获/销售额/游客收入/订单报酬等 10 项） |
| 即玩即存 | `save.SaveManager` | `saves/*.json`，含版本号、RNG 状态、原子写 |

**可玩闭环**（`run.py` 完整演示）：新农场 → 种植 → 推进天数 → 收获 → 品种改良 → 补种高品质作物 → 买动物 → 建设施 → 接订单/交订单 → 继续推进 → 出售 → 存档 → 读档（数据一致 + 确定性校验）。

## 4. 简化与桩（stub）说明

原版内容远多于本原型，以下为有意简化：

- **数值为自拟**：原版具体作物价格/生长天数/设施吸引力未从游戏内实测提取，`data/*.json` 中的数值是按同类型游戏节奏自拟的平衡起点，改 JSON 即可调参。
- **生长为"天数计数"模型**：原版有季节/肥料/缺水等修正因子，本地版只有 `planted_day + grow_days`；`growth_stage` 的 3 阶段是展示用映射。
- **动物无健康/挤奶小游戏**：产出是纯日程表（`mature_days`/`produce_every`），无互动事件。
- **订单无讨价还价/连续委托链**：模板随机生成，固定报酬倍率，过期无惩罚（仅撤单）。
- **未实现的原版系统（桩之外，直接缺席）**：比赛/竞赛(contest)、角色/好感度、地图扩张与地块解锁、季节活动、BGM 关卡片、成就/图鉴、教程关。这些都不影响核心经营闭环，留待扩展。
- **单机无账号**：原版可绑 Kairosoft 账号/云存档，本地版只有本地文件存档。
- **游客为聚合数值**：原版游客是地图上的实体小人（有行走/消费动画），本地版是每日一个聚合数字。

## 5. 存档说明

- **位置**：`local/saves/<槽名>.json`（默认槽 `demo`，`run.py --slot` 可改）。
- **格式**（带版本号，`SAVE_VERSION = 1` 定义于 `game/config.py`）：

```json
{
  "version": 1,
  "saved_at": "2026-12-11T23:34:28",
  "seed": 20261211,
  "rng_state": [3, [625个整数], null],
  "state": { "money": ..., "day": ..., "plots": [...], "orders": [...], ... }
}
```

- **特性**：
  - 写入用 `tmp + os.replace` **原子替换**，中断不会损坏旧档；
  - 读档时校验版本号，不匹配/损坏/缺失均抛 `SaveError`（测试覆盖）；
  - **保存 `random.Random` 的完整状态**：读档后继续推进，与不中断的推进结果逐字段一致（`test_rng_continuity_after_load` 与 `run.py` 第 13 步均验证）；
  - `FarmState.from_dict` 对缺失字段取默认值，为将来加字段留了向前兼容余地。

## 6. 确定性设计（可测的关键）

所有随机事件（游客波动、订单生成）**只**经由注入的 `farm.rng = random.Random(seed)`：

- 同种子 + 同操作序列 ⇒ 逐字段可重放（`test_same_seed_same_script_same_result`）；
- 种植/收获/建造/交付等操作**不消耗** RNG，只有 `advance_day()` 消耗 ⇒ 重放逻辑简单；
- RNG 状态随存档序列化 ⇒ 跨会话确定性（见上节）。

## 7. 移植到 iOS / HTML5 的路径

| 层 | 现状 | 移植建议 |
|---|---|---|
| 数据表 | `data/*.json` | **原样复用**：iOS 用 `Codable`/`JSONDecoder`，HTML5 用 `fetch`/`import` 直接加载 |
| 数值常量 | `config.py` | 照抄为 Swift `enum Constants` / JS `const` 模块；建议顺手把常量也搬进 JSON，做到"改数据不改代码" |
| 状态模型 | `FarmState`（纯 dict/list/int） | 1:1 映射为 Swift `struct`（`Codable`）或 JS 普通对象；存档 JSON **格式不变**，可跨端互通 |
| 玩法规则 | `crops/animals/facilities/economy/day` 五个纯函数模块 | 逐函数直译：都是"读状态→判条件→改状态→返回结果"的纯逻辑，无 I/O、无平台依赖，是最容易移植的部分 |
| RNG | `random.Random(seed)` + `getstate/setstate` | Python Mersenne Twister 状态在 JS 无原生等价物。两个选择：① 换 **alea.js / mulberry32 + 自定义 state 对象**，存档里存自定义状态（推荐，跨端一致）；② 在 JS 里实现 MT19937 序列化（工作量大，不值得）。移植时把 RNG 状态字段改成可序列化结构即可，本原型的"状态外置"设计已为此铺路 |
| 天数循环 | `advance_day()` 返回事件列表 | 直接对应前端的"日结算动画/日志队列"：事件列表就是 UI 消息源 |
| 存档 | `saves/*.json` + 原子写 | iOS：写入沙盒 `Documents/saves/`（对应原版 SAVE_ANALYSIS.md 待确认项，可先按此假设做真机验证）；HTML5：`localStorage`（小档）或 File System Access API（大档/多槽） |
| UI | `status()` 多行文本 | 换成 SwiftUI/UIKit 网格田地 + sprite，或 HTML5 canvas/DOM；逻辑层不用动 |

工程量评估：逻辑层约占原版开发量的小头（本原型 ~700 行已覆盖），移植主要工作在渲染、动画与存档接入沙盒。

## 8. 与原版差异摘要

| 维度 | 原版（iOS v2.28） | 本地版 |
|---|---|---|
| 商业形态 | 付费买断制单机（¥800/$4.99），含 IAP 无 | 免费离线原型 |
| 规模 | 多地图、可扩张农场、季节活动、contest 比赛、角色系统 | 单农场 8 地、无 contest/角色/季节 |
| 游客 | 实体小人 AI 游走消费 | 每日聚合游客数 |
| 品质 | 品牌蔬菜培育链（评选/包装/销售） | 品种等级 Lv1–5 + 售价倍率 |
| 存档 | 沙盒内自动档，真机行为待验证（见 SAVE_ANALYSIS.md） | 显式 `saves/*.json`，带版本号与 RNG 状态 |
| 平台 | iOS 11+（JP/US 区上架，CN 区无） | Python 3.10+，任意平台 |

本地版目标不是复刻内容量，而是**验证经营循环与存档机制**：种植→收获→改良→养殖→观光→订单→天数推进→存读档，每一环都有测试兜底（64 个用例）。