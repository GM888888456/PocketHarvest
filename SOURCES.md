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

**检索过程记录（真实执行；2026-12-11 智慧体权限开通后补充 archive.org/GitHub 复核）：**
- 使用名称：晴空农场物语 / Pocket Harvest / 大空ヘクタール農園 / Kairosoft Pocket Harvest / App Store ID 830201595 / 876290893 / Bundle `com.kairosoft.gm103`。
- 检索渠道与结果：
  - **archive.org**（现已可达）：搜 "Kairosoft" 命中 25 条，含其它开罗游戏 iOS IPA（`ios-ipa-com.kairosoft.gm25el` HSS Lite、`gm08el`、`gm29` 名門ポケット学院2、`gm85` お住まい夢物語等），**但搜 "gm103" / "com.kairosoft.gm103" / "Pocket Harvest" / "大空ヘクタール農園" 均 0 命中** → 存档站未收录本作。
  - **GitHub**（现已可达）：仓库搜索 "Pocket Harvest ipa"/"kairosoft ipa"/"gm103" 均 0（唯一命中为本项目自建仓库）；代码搜索 Bundle `com.kairosoft.gm103` 0 命中。Kairosoft 相关仓库多为 clone/解包（GameDevStory-Decomp 等），非本作 IPA。
  - 360/Bing（此前）：仅介绍页/攻略/Steam/豆瓣/Xbox，无 IPA 文件源。
- **结论：可达来源中无本作第三方 IPA。**

**获取本作的可行路径（无现成直链时）：**
1. 官方 JP/US App Store 购买后，用 **iMazing / Sideloadly / Appdb** 等工具凭已购 Apple ID 提取 IPA（带 FairPlay，多数开罗游戏可正常重签）。
2. 继续在不尽相同的 IPA 存档站检索（本环境出口有限）。

**结论：当前未找到任何 A/B/C 级 IPA 直链。** 阻塞原因：可达存档站未收录本作 + 未发现发布者。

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