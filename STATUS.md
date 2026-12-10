# STATUS · 进度看板

最后更新：2026-12-10

## 一句话

从「装不上官方模块」走到「CI 上能编出 qcacld 的中间产物」，正在逐个还原 Android vendor 构建目录布局。

---

## BOSS 表

| 关卡 | 内容 | 状态 |
|---|---|---|
| 01 | 磁盘空间（30 GiB 准入线） | ✅ 通过（清理后 43G） |
| 02 | GitHub Actions `ls` 误判 + 管道吞退出码 | ✅ 用 `pipefail` + 存在性检查解决 |
| 03 | `MODPOST` 空跑（`CONFIG_QCA_CLD_WLAN` 未开） | ✅ 命令行传 `=m` 解决 |
| 03.5 | googlesource HTTP 503 | ✅ 四次重试 |
| 04 | `net/cnss2.h` 找不到 | ✅ 软链 `platform/inc/*.h` |
| 04.5 | `ce_api.h` / 公共层目录 `cmn` | 🔄 软链 `qcacld-3.0/cmn` → `qca-wifi-host-cmn` |
| 04.6 | `platform` 软链名（必须叫 `platform`） | 🔄 已修，等验证 |
| 05 | 未解析符号（运行时由手机已加载 cnss 模块提供） | ⏳ |
| 06 | CRC / ABI 四层校验 | ⏳ |
| FINAL | 真机 insmod / rmmod / Wi-Fi 恢复 | 🔒 |

---

## 构建轮次记录

| 轮 | run | 结果 | 卡点 | 修复 |
|---|---|---|---|---|
| 1 | 48458508200 | ❌ | `+archive` 拉 clang 返回 400 | 改 sparse checkout + `android15-release` 分支 |
| 2 | 48459642130 | ❌ | 外部模块 `M=/abs` 构建，Kbuild 找不到 configs | 软链进内核树 + `M=drivers/staging/...` |
| 3 | 48462023334 | ❌ | `Module.symvers` 缺失，`MODPOST` 跳过链接 | 改真编 vmlinux |
| 4 | 48464152590 | 取消 | `maximize-build-space` 把 `/` 压到 2G | 移除，改手动清理 + 30 GiB 校验 |
| 5 | 48466818861 | ❌ | `vmlinux.symvers` ≠ `Module.symvers` | `cp vmlinux.symvers Module.symvers` |
| 6 | 48470587505 | ❌ | 空跑 `MODPOST`（`CONFIG_QCA_CLD_WLAN` 未开） | 传 `CONFIG_QCA_CLD_WLAN=m` |
| 7 | 48478460883 | ❌ | `net/cnss2.h` 缺失 | 软链 `platform/inc/*.h` → `include/net/` |
| 8 | 48486712630 | ❌ | googlesource 503 | clone 加四次重试 |
| 9 | 48488055534 | ❌ | `ce_api.h` 缺失 | 补 `qcacld-3.0/cmn` 软链 |
| 10 | 48494630306 | 取消 | 发现 `platform` 软链名写错 | 改名 `platform` 后重跑 |
| 11 | 48495869075 | 🔄 | —— | —— |

---

## 已验证的事实

- 内核能编：用手机 `/proc/config.gz` 编出 `vmlinux`（173 MB）与 `vmlinux.symvers`（16,590 行）
- 磁盘够：清理后 43 GiB 可用，编完 vmlinux 还剩 36 GiB
- clang：ACK `android15-6.6` 要求 `r510928`，只存在于 `android15-release` 分支
- 手机已加载 `cnss_utils` / `cnss_prealloc` / `icnss2`，且 holders 里有 `qca_cld3_wcn7750`
- 基准表含 52 个 `cnss*/icnss*` 符号 → 运行时符号由已加载模块提供，不必重编整套 CNSS

## 未验证 / 风险

- `dataipa` 不在 MiCode 仓库里，是否被配置依赖尚未确认
- 编译期 `undefined!` 与运行期符号解析是两件事，不能混为一谈
- `CONFIG_CFI_CLANG=y`：配置一致 ≠ CFI ABI 一致
- 产出的 `.ko` 名字（`wlan.ko` vs `qca_cld3_wcn7750.ko`）可能需要 `MODNAME` 指定
