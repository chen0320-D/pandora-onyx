# pandora-onyx

把 **原生 AirDrop（AWDL）** 移植到 **Redmi Turbo 4 Pro（onyx / SM8735 / WCN7750）** 的工程仓库。

所有工作都在 CI 上完成，**不修改手机任何分区**。产物只是一个 `.ko`，上机前会先做 CRC 比对与真机往返验证。

---

## 这台机器

| 项 | 值 |
|---|---|
| 型号 / 代号 | 25053RT47C / `onyx` |
| SoC | SM8735（骁龙 8s Gen 4），`ro.board.platform=sun` |
| 系统 | Android 17（SDK 37） |
| 内核 | `6.6.118-android15-8-Paimon-26Y10R02-nemo`（KMI `android15-8`，4K 页，`CONFIG_MODVERSIONS=y`，`CONFIG_CFI_CLANG=y`） |
| WLAN | `qca_cld3_wcn7750.ko`（qcacld-3.0），固件目录 `image/wcn7750/` |
| 关键能力 | NAN ✓ / NDI ✓ / monitor ✓ / EHT ✓ / **PASSTHRU ✗** |

## 两条路线

| 路线 | 做法 | 状态 |
|---|---|---|
| A：pandora 全量 | 换三星 S26U 固件 + PT 驱动 + LSPosed + 小米互传 | ❌ 阻断：三星固件内部是 **WCN7880**，与 WCN7750 不同代 |
| **B：stock 固件（当前）** | 原厂固件 + NDI/monitor 并发 + 硬件 ACK 过滤 | 🔄 进行中 |

路线 B 参考 [Th0rgal/qualcomm-airdrop](https://github.com/Th0rgal/qualcomm-airdrop)。本仓库只做**编译与验证**，不含任何厂商固件。

---

## 目录

| 路径 | 说明 |
|---|---|
| `STATUS.md` | **进度看板**：每一轮 CI 结果、当前卡点 |
| `docs/01-移植可行性分析.md` | pandora 包为什么装不上（逐项实测数据） |
| `docs/02-移植路线方案.md` | 两条路线对比、源码坐标、空间预算 |
| `docs/03-Gate0实测.md` | 原厂固件能不能发 AWDL 帧（实测结论） |
| `crc/onyx-kmi-crc.json` | 从原厂驱动 `__versions` 提取的 **525 条 symbol→CRC**，即本机内核的 ABI 指纹 |
| `tools/kocrc.py` | 用上面那张表判定编出来的 `.ko` 能否加载 |
| `.github/workflows/build.yml` | CI：ACK 6.6 + MiCode `onyx-v-oss` → 交叉编译 → CRC 判定 |
| `onyx.config` | 从手机 `/proc/config.gz` 导出的原样配置（保证 CFI / modversions 与真机一致） |

## 快速看结论

```bash
# 判定一个 .ko 能不能在本机加载
python3 tools/kocrc.py path/to/qca_cld3_wcn7750.ko crc/onyx-kmi-crc.json
```

输出 `PASS` 只代表 modversions 这一层过了，后面还有 vermagic KMI、CFI ABI、结构体布局、真机行为四层。

## 红线

- 不把厂商固件（如 `s26u-amss20.bin`）提交进仓库
- 产物 `.ko` 上机前必须：CRC 全绿 → `insmod` 不报 unknown symbol → `rmmod` 干净 → Wi-Fi 恢复正常
- 任何需要写分区的操作，一律不在本仓库范围内
