# 晴空农场物语 — 版本与官方信息（VERSION_INFO）

> 验证等级：【已确认】= Apple iTunes Lookup API；【待验证】= 线索未核实；【阻塞】= 当前无法核实。
> 数据采集：2026-12-11（Asia/Shanghai）

## 1. 官方 iOS 版本【已确认】

来源：iTunes Lookup API（原始 JSON 存 `raw/`）

### 日区（JP）
| 字段 | 值 |
|---|---|
| 名称 | 大空ヘクタール農園 |
| App ID | 830201595 |
| Bundle ID | `com.kairosoft.gm103` |
| 版本 | **2.28** ✅（即计划书目标版本） |
| 最低 iOS | 11.0 |
| 体积 | 50,388,992 B（≈48.05 MiB） |
| 价格 | ¥800 |
| 开发者 | Kairosoft Co.,Ltd |
| 上架 | 2014-04-15 |
| 最近更新 | 2023-05-22 |
| 分级 | 4+ |
| 设备 | iosUniversal |
| 语言 | EN / JA / KO / ZH / ZH（两个 ZH） |
| 评分 | 3.9（69 条评价） |
| 商店页 | https://apps.apple.com/jp/app/id830201595 |

### 美区（US）
| 字段 | 值 |
|---|---|
| 名称 | Pocket Harvest |
| App ID | 876290893 |
| Bundle ID | `com.kairosoft.gm103E`（注意尾部 `E`，与日区不同） |
| 版本 | **2.28** ✅ |
| 最低 iOS | 11.0 |
| 体积 | 50,388,992 B（与日区报告值相同） |
| 价格 | $4.99 |
| 开发者 | Kairosoft Co.,Ltd |
| 上架 | 2014-06-02 |
| 最近更新 | 2023-05-16 |
| 语言 | EN / JA / KO / ZH / ZH |
| 商店页 | https://apps.apple.com/us/app/id876290893 |

### 地区覆盖【已确认】
- JP：有；US：有。
- **CN / HK / TW：无**（lookup resultCount=0）。
- 结论：中国大陆区 App Store **不提供**此游戏；需日区或美区 Apple ID 购买。

## 2. 目标版本 2.28 的状态

- 计划书 3.2 要求"优先使用官方版本 2.28"。
- **当前 JP 与 US 官方版本均为 2.28**，即 2.28 就是最新版，无需寻找历史版本。
- 最近一次更新停留在 2023-05，之后未再更新（至少截至 2026-12-11 的 API 数据）。

## 3. 语言说明

- `languageCodesISO2A` 返回 `['EN','JA','KO','ZH','ZH']`——两个 `ZH` 条目。
- iTunes API 的 ISO2 码无法区分简/繁；**疑为简体中文 + 繁體中文**，但【待验证】。
- 计划书 3.2 要求确认"简体中文是否存在"——**当前未能在商店页"信息"区核实**（apps.apple.com 出口不稳定）。标记为待验证。

## 4. 其他官方渠道（非 iOS，仅旁证）

| 渠道 | 信息 | 验证 |
|---|---|---|
| Steam | `https://store.steampowered.com/app/2019380/_Pocket_Harvest/`，标题"Pocket Harvest on Steam"，Publisher: Kairosoft Co.,Ltd | 【已确认】页面可达，为 Kairosoft 官方移植版（PC） |
| Xbox | 360 摘要提及"大空ヘクタール農園 を購入 \| XBOX" | 【待验证】 |
| 豆瓣 | `https://www.douban.com/game/26678928/`（晴空农场物语） | 【阻塞】登录墙 |

> 注意：Steam/Xbox 版**不是 iOS 版**，不能替代 iPhone 安装目标；仅说明该作仍有官方运营。

## 5. 仿冒/同名风险【重要】

- US 区存在「**Pocket Harvest: Cozy Farm**」（App ID `6831476445`，卖家 **David Liu**，2026-11 上架，免费）——**非 Kairosoft 官方**，为蹭名应用。
- 检索与下载时**必须**以 Bundle ID（`com.kairosoft.gm103` / `com.kairosoft.gm103E`）和卖家（Kairosoft Co.,Ltd）为准，避免误装。

## 6. 待办

- [ ] 真机安装（需日区/美区 Apple ID）并记录（见 INSTALL_TESTS）。
- [ ] 核实简体中文（两个 ZH 的具体含义）。
- [ ] 继续 IPA 来源检索（见 IPA_ANALYSIS / SOURCES）。