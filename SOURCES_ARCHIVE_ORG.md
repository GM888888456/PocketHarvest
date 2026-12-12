# 晴空农场物语 — archive.org 砸壳原版包（子代理 pocketharvest-ipa 发现，2026-12-12）

## 核心更正
前轮 SOURCES.md 记"archive.org 搜 Pocket Harvest 0 命中"系**漏检**：带引号 `advancedsearch.php?q="pocket harvest"` 命中 8 条，含 **6 个 iOS 砸壳 IPA**。

## 6 个砸壳原版包（archive.org，uploader: iklassika.info@gmail.com，2026-09-27/28）
全部美区原版 `com.kairosoft.gm103E`，FairPlay cryptid=0（已砸壳，可直接重签），含 iTunesMetadata.plist 购买收据：

| 版本 | identifier 格式 | 架构 | 备注 |
|---|---|---|---|
| v1.0.0 | Pocket_Harvest_..._v1.0.0_ios4.3_armv7 | armv7(32位) | 现代设备无解 |
| v1.0.1 | ..._v1.0.1_ios4.3_armv7 | armv7(32位) | 现代设备无解 |
| v1.0.5 | ..._v1.0.5_ios6.0_universal | universal | fat header 被砸壳工具写坏 |
| v1.0.6 | ..._v1.0.6_ios6.0_universal | universal | 同上 |
| **v2.0.0** | `Pocket_Harvest_2.0.0_ios_7.0_20260928_205251_c993a2` | universal(含真arm64) | **Unity IL2CPP 2016 构建；推荐** |
| v2.0.1 | ..._v2.0.1_ios7.0_armv7 | armv7(32位)+Rasticrac裁切 | 不推荐 |

- 直链格式：`https://archive.org/download/<identifier>/<file>`
- v2.0.0 SHA256 `3797046e...43453`（详见 /data/ios-build/pocketharvest_ipa_findings.md）
- ⚠️ archive.org 描述"64-bit: No"系误标（1.0.5/1.0.6/2.0.0 实测含真 arm64）
- ⚠️ 无日区 gm103 包；均非 v2.28

## fat header 修复（关键技术）
1.0.5/1.0.6/2.0.0 三个 universal 包 fat header 被当年砸壳工具写坏（arm64 条目 cputype=0xE 无效、offset=0），真 arm64 切片在文件尾部。**原样包 iOS 11+ 装不上**（无可执行架构）。已生成仅改 16 字节 header 的 **fatfix 版**（两切片与原包逐字节一致，非魔改）：`/data/ipa/PocketHarvest_v2.0.0_universal_fatfix.ipa`

## 引擎结论
- v1.x = 开罗自研引擎（nib + bgm_XX.m4a + .crc）
- v2.0.0 = **Unity IL2CPP**（2016-03-10 构建，iOS 9.2 SDK）

## v2.28（最新原版）唯一路径
ipatool 官方提取（JP/US 在售 v2.28）：
```
ipatool auth signin -u <日/美区AppleID>
ipatool download -b com.kairosoft.gm103E --country us -o PocketHarvest_2.28_us.ipa
# 或日区: -b com.kairosoft.gm103 --country jp
```

## 排除
Pocket Harvest: Cozy Farm（id6831476445, David Liu，仿冒）；2 个 Android APK；kirsoyc 视频集。
