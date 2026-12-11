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

---

## 2026-12-10 收工记录（第 16 轮）

**里程碑：编译阶段全部通过，已进入 modpost 符号解析。**

```
CC [M] ... target_if_direct_buf_rx_main.o
CC [M] ... wmi_unified_dbr_tlv.o
CC [M] ... pld_common.o
CC [M] ... pld_ipci.o
        ↓
WARNING: modpost: "wiphy_new_nm"             [wlan.ko] undefined!
WARNING: modpost: "wiphy_register"           [wlan.ko] undefined!
WARNING: modpost: "cfg80211_vendor_cmd_reply" [wlan.ko] undefined!
```

根因：手机上 `cfg80211` 是**独立模块**，它的导出符号不在 `vmlinux.symvers` 里。只编 vmlinux
拿到的符号表不完整，必须编 kernel modules 才有完整 `Module.symvers`。

已改为 `make modules`，run `48555332875` 夜间运行（21:21 起，预计 22:30–23:00）。

### 下一轮（明天）优先级

1. 看 `48555332875` 是否产出 `wlan.ko`
2. 若仍有 undefined：对照手机 `/sys/module/*/holders` 与 525 条 CRC 表，确认缺的是哪个模块
3. 模块名对齐：`wlan.ko` → `qca_cld3_wcn7750.ko`（`MODNAME` 变量）
4. 跑 `kocrc.py` 做 CRC 判定 —— **这才是第一道真判据**

### 技术债

- [ ] 清理诊断性 include 补丁（全量 KCFLAGS -I），验证 profile 是否真的够用
- [ ] 修正 `wlan_hdd_tsf.c` 三处 `%d` → `%llu` 格式串
- [ ] 恢复严格编译检查（去掉 `-Wno-error=format`）
- [ ] 内核产物缓存（绑 ACK commit + config 哈希 + clang 版本 + 构建参数）

### 今日学到的判断方法

| 之前 | 之后 |
|---|---|
| 相信退出码 | 检查实际产物 |
| 补齐缺失文件 | 理解构建系统布局 |
| 猜测配置 | 用手机 config / 符号表反推 |
| 追求编译通过 | 区分正确性与兼容性 |


---

## 2026-12-11 项目结案

```
✅ qcacld-3.0 成功编译（19 轮构建）
✅ 产出 wlan.ko —— 339,043,280 字节
✅ CRC 自动化验证（tools/kocrc.py，525 条基准表）
✅ 确认与 Paimon 内核存在符号版本差异
❌ 未实现 Paimon 兼容
✅ 原厂驱动未被替换，手机 Wi-Fi 未受影响
🔒 项目停止，成果保留
```

### 最终判定

```
模块导入符号: 444   基准表: 525
一致: 196    CRC 不一致: 244    基准表外: 4
结论: FAIL —— 不可加载
```

不一致横跨 `cfg80211_*`、`skb_*`、`netdev`、乃至 `__arch_copy_from_user`。
`copy_from_user` 这种最稳定的基础符号都不一致，说明这不是个别结构体差异，而是
**整个类型信息与 Paimon 内核不一致** —— 根因是我们拿不到 Paimon 真实的构建配置
（`/proc/config.gz` 里写着 `# CONFIG_CFG80211 is not set`，手机上却跑着 cfg80211 模块）。

### 出口评估（均未执行）

| 出口 | 代价 |
|---|---|
| 自编 GKI 内核，模块与内核同源 | 放弃 Paimon，折腾与风险都大 |
| 等 Paimon 开源或公布 config | 不可控 |
| **停在这里**（当前选择） | 已证明「能编出来但装不上」 |

### 留下的资产

- `crc/onyx-kmi-crc.json`：525 条 symbol→CRC，本机 ABI 指纹（提取方法可复用于任何机型）
- `tools/kocrc.py`：模块 CRC 判定器，实测可用（原厂 ko 跑出 525/525 PASS）
- `.github/workflows/build.yml`：可从零复现整套交叉编译（ACK 6.6 + MiCode onyx-v-oss）
- 19 轮踩坑记录（见 `STATUS.md` 构建轮次表）

### 技术债（未偿还，随项目归档）

- [ ] 清理诊断性 include 补丁（全量 KCFLAGS -I）
- [ ] 修 `wlan_hdd_tsf.c` 三处 `%d` → `%llu`
- [ ] 恢复严格编译检查（去掉 `-Wno-error=format`、`KBUILD_MODPOST_WARN=1`）
- [ ] 内核产物缓存
- [ ] 模块名对齐 `qca_cld3_wcn7750.ko`（`MODNAME`）
