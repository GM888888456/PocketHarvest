# 晴空农场物语 — 来源清单（SOURCES）

> 分级（计划书 3.3）：A=官方且可验证；B=授权且来源明确；C=第三方存档部分可验证；D=仅网页介绍；E=来源不明/疑似伪造。
> 本轮**未取得任何 IPA**；官方商店为 A 级（安装渠道，非可重签名 IPA）。

## 1. 官方安装渠道（A 级，非可重签名 IPA）

| 来源 | 说明 | 验证 |
|---|---|---|
| https://apps.apple.com/jp/app/id830201595 | 日区 App Store，¥800 | 【已确认】API |
| https://apps.apple.com/us/app/id876290893 | 美区 App Store，$4.99 | 【已确认】API |
| iTunes Lookup JSON | `raw/itunes_lookup_830201595_jp.json`、`raw/itunes_lookup_876290893_us.json` 等 | 【已确认】原始数据留存 |

> 计划书 2.3 原则同样适用：商店包可能带 FairPlay，**不视为可重签名 IPA**。

## 2. 可重签名 IPA 来源（计划书 3.3 重点）

| 等级 | 来源 | 状态 |
|---|---|---|
| — | 官方历史 IPA（Kairosoft 提供） | **未发现** |
| — | 开发者授权 IPA | **未发现** |
| — | 来源可验证的第三方 IPA | **未发现** |

**检索过程记录（真实执行）：**
- 使用名称：晴空农场物语 / Pocket Harvest / 大空ヘクタール農園 / Kairosoft Pocket Harvest / App Store ID 830201595 / 876290893。
- 检索渠道：360 搜索（间歇可用）、Bing（结果降级）、DuckDuckGo（不可达）、archive.org（不可达）、GitHub（不可达）。
- 结果：
  - 360/Bing 仅返回介绍页、攻略、Steam/豆瓣/Xbox 页面，**无实际 IPA 文件下载源**。
  - 多个"下载站"页面为 APK/攻略聚合，**非 iOS IPA**。
  - archive.org / GitHub（常见 IPA 存档聚集地）当前网络**不可达**，无法进一步检索。

**结论：当前未找到任何 A/B/C 级 IPA 来源。** 阻塞原因：网络出口受限 + 未发现发布者。

## 3. 第三方网页来源（D 级，仅介绍）

| 来源 | 内容 | 验证 |
|---|---|---|
| 七麦数据（qimai.cn） | 大空ヘクタール農園 应用信息页（360 摘要，2020-12） | 【阻塞】页面为 JS 壳，未取得内容 |
| 豆瓣 `game/26678928` | 晴空农场物语条目 | 【阻塞】登录墙 |
| Steam `app/2019380` | Pocket Harvest（PC 官方移植） | 【已确认】可达，非 iOS |
| Xbox 商店 | 360 摘要提及 | 【待验证】 |
| 360 搜索快照 | `raw/so360_ph_ipa_*.html` | 【已确认】留存 |

## 4. 排除项（防混淆）

| 名称 | 排除原因 |
|---|---|
| Pocket Harvest: Cozy Farm（id 6831476445，David Liu） | 蹭名仿冒，非 Kairosoft |
| 各类"晴空农场物语"下载站 APK | Android 包，非 IPA；且来源不明 |
| Big Farm / Family Farm Seaside 等 | 无关农场游戏 |

## 5. 来源可信度小结

- 官方 iOS 安装渠道：**A 级（已确认，JP+US）**。
- 可重签名 IPA：**无（0 个来源）**。
- 第三方介绍：D 级为主。
- **未将任何下载按钮当作有效 IPA**（计划书特别指令 5）。
- **未把 APK 改名为 IPA**（计划书 3.4 禁止项）。