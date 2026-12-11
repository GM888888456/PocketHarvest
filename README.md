# 晴空农场物语（Pocket Harvest / 大空ヘクタール農園）— 项目说明

> 项目代号：PocketHarvest-iOS
> 阶段：阶段一调查完成（可执行部分）；真机/自签测试 BLOCKED。

## 一句话现状

官方 iOS 版**存在且目标版本 2.28 即当前最新版**（JP ¥800 / US $4.99，iOS 11.0+，Kairosoft 官方）；**CN/HK/TW 区无售**；IPA 来源**未找到**，自签评估 BLOCKED。

## 关键数据（已确认，来源 iTunes Lookup API）

| 项 | 日区 | 美区 |
|---|---|---|
| App ID | 830201595 | 876290893 |
| 名称 | 大空ヘクタール農園 | Pocket Harvest |
| Bundle ID | `com.kairosoft.gm103` | `com.kairosoft.gm103E` |
| 版本 | **2.28** | **2.28** |
| 最低 iOS | 11.0 | 11.0 |
| 体积 | 50,388,992 B | 50,388,992 B |
| 价格 | ¥800 | $4.99 |
| 开发者 | Kairosoft Co.,Ltd | Kairosoft Co.,Ltd |
| 上架/更新 | 2014-04-15 / 2023-05-22 | 2014-06-02 / 2023-05-16 |
| 语言 | EN/JA/KO/ZH/ZH | EN/JA/KO/ZH/ZH |

## 重要提醒

- **目标版本 2.28 = 当前官方版**，无需历史版本。
- **仿冒警告**：US 区「Pocket Harvest: Cozy Farm」（id 6831476445，David Liu）非官方，勿装。
- Steam 有官方 PC 移植版（app 2019380），但**非 iOS**，不能替代 iPhone 目标。

## 文件导航

- `VERSION_INFO.md` — 版本与官方信息
- `SOURCES.md` — 来源清单（A–E 分级）
- `IPA_ANALYSIS.md` — IPA 检查（现状：未取得 IPA）
- `INSTALL_TESTS.md` — 安装/运行测试记录
- `SAVE_ANALYSIS.md` — 存档机制分析
- `ISSUES.md` — 问题清单与阻塞项
- `raw/` — 原始证据（API JSON、搜索快照、Steam 页面）

## 阶段一结论

1. 计划书 3.1/3.2：官方版本确认完成，**2.28 即当前版**。
2. 计划书 3.3（第三方 IPA 搜索）：**已执行检索，未找到 A/B/C 级 IPA**，阻塞于网络出口。
3. 计划书 3.4（IPA 检查）：BLOCKED（无文件）。
4. 计划书 3.5（自签安装）：BLOCKED（无 IPA + 无真机）。
5. 计划书 3.6（存档保护）：NOT TESTED。

## 下一步

- 真机 + 日区/美区 Apple ID → 官方安装测试。
- 可达 archive.org/GitHub 后继续 IPA 检索。
- 核实简体中文。