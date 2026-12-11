# 晴空农场物语 — IPA 检查（IPA_ANALYSIS）

> 状态：**BLOCKED —— 未取得任何 IPA 文件**，无法执行计划书 3.4 的检查项。
> 本文件记录：检查清单（供未来使用）、当前阻塞原因、禁止事项执行情况。

## 1. IPA 检查清单（计划书 3.4，待取得 IPA 后逐项执行）

| # | 检查项 | 方法 | 状态 |
|---|---|---|---|
| 1 | IPA 文件是否真实 | 文件头/zip 结构 | BLOCKED（无文件） |
| 2 | 能否正常解压 | `unzip -t` | BLOCKED |
| 3 | Payload 目录是否存在 | 解压后目录树 | BLOCKED |
| 4 | Bundle ID 是否正确 | `Info.plist` → `CFBundleIdentifier`，应为 `com.kairosoft.gm103`（JP）或 `com.kairosoft.gm103E`（US） | BLOCKED |
| 5 | 可执行文件是否存在 | `Payload/*.app/<exec>` | BLOCKED |
| 6 | 架构是否支持目标设备 | `lipo -archs` / `file`，需含 arm64（现代 iPhone） | BLOCKED |
| 7 | 最低 iOS 是否符合 | `Info.plist` → `MinimumOSVersion`，官方为 11.0 | BLOCKED |
| 8 | 资源是否完整 | 资源目录抽查 | BLOCKED |
| 9 | 是否缺失 Framework | `Frameworks/` 目录 | BLOCKED |
| 10 | 是否存在签名限制 | `codesign -d` / 描述文件 | BLOCKED |
| 11 | 是否存在 DRM/FairPlay | 加密标志 / `LC_ENCRYPTION_INFO` | BLOCKED |

## 2. 当前阻塞原因

1. **无 IPA 文件**：所有公开检索渠道（360/Bing 可用但无文件源；archive.org/GitHub 不可达）均未提供可下载 IPA。
2. **网络出口受限**：常见 IPA 存档站（archive.org、GitHub、各类 IPA repo）不可达或降级。
3. **官方不提供历史 IPA 下载**：Kairosoft 无公开 IPA 分发渠道。

## 3. 禁止事项执行情况（计划书 3.4 / 特别指令）

- [x] 未把 Android APK 改名为 IPA。
- [x] 未把 APK 转换失败伪装成移植完成。
- [x] 未删除关键文件后宣称 IPA 完整。
- [x] 未把无法运行的安装包当作交付成果。
- [x] 未将第三方下载按钮当作有效 IPA。

## 4. 预期架构判断（桌面推断，待验证）

- 官方版本 2.28、最低 iOS 11.0、2023 年更新 → 大概率为 **arm64（可能含 arm64e）** 的 64 位应用，**应能在现代 iPhone 运行**。
- 但**未经真机/文件验证**，不得当作结论。
- 若未来取得旧历史版本（2014–2015），需警惕 **armv7 32 位**包无法在 iOS 11+ 设备运行（同亡灵杀手问题）。

## 5. 下一步

- [ ] 在可达 archive.org / GitHub / IPA 存档站的网络环境中继续检索 2.28 官方 IPA 或历史版本。
- [ ] 取得后按上表逐项检查并记录 SHA-256、大小、来源。
- [ ] 检查通过后再进入自签安装测试（Sideloadly 等）。