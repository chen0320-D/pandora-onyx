# pandora-onyx

onyx（Redmi Turbo 4 Pro，SM8735 / WCN7750）的原厂固件 AWDL 驱动编译流水线。

## 目的

在 CI 上交叉编译 `qcacld-3.0`，产物用手机原厂驱动的 `__versions` 基准表做 CRC 比对。
**不修改任何分区，不涉及固件替换。**

## 参数

| 项 | 值 |
|---|---|
| 目标机 | Redmi Turbo 4 Pro `onyx` / SM8735 / WCN7750 |
| 系统 | Android 17 (SDK 37) |
| 内核 | 6.6.118-android15-8（自编译，KMI = android15-8） |
| 驱动源码 | `MiCode/vendor_qcom_opensource_wlan` @ `onyx-v-oss` |
| 内核树 | ACK `android15-6.6-2026-01`，clang `r510928` |

## 基准表

`crc/onyx-kmi-crc.json` 是从本机 `/vendor_dlkm/lib/modules/qca_cld3_wcn7750.ko`
的 `__versions` 段提取的 525 条 symbol→CRC，等于本机内核的 ABI 指纹。
`tools/kocrc.py` 用它判定编出来的模块能否加载。

## 红线

- 不要把三星 `s26u-amss20.bin` 或任何厂商固件推进仓库（闭源、不可再分发）
- 产物 `.ko` 上机前必须 CRC 全绿 + 真机 rmmod/insmod 往返验证
