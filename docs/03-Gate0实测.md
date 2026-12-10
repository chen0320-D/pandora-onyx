日期：2026-12-09
类型：实测
状态：Gate 0 已完成（未改分区、未 insmod、未新建接口）
关联：方案-onyx移植路线-20261209.md · Th0rgal/qualcomm-airdrop

# Gate 0 实测：onyx（WCN7750）原厂固件的 AWDL 可行性

工具：`tools/nl80211_safe_probe.py`（qualcomm-airdrop 原版，纯 socket 打 nl80211，不调用 NEW_INTERFACE）
执行环境：Linux chroot 内 root，共享宿主 netns，可直接访问 genl `nl80211`

## 1. 接口现状（`--mode list`，只读）

| ifindex | wdev | 名称 | iftype | MAC | 信道 |
|---|---|---|---|---|---|
| 24 | 1 | `wlan0` | 2 = STATION | d2:54:a2:cd:2b:2d | 2422 |
| 25 | 2 | `p2p0` | 2 = STATION | fa:79:13:27:bf:61 | — |
| 26 | 3 | `wifi-aware0` | **12 = NAN** | 4e:8e:19:0e:42:a9 | — |

**`wifi-aware0` 已存在且与 `wlan0` 并存** → 原厂固件允许 STA + NAN vdev 双开。这是正面信号（NDI 类 vdev 可用）。

## 2. 并发组合表（`iw list`，只读）

```
* #{ managed } <= 1, #{ NAN } <= 1,        total <= 2, #channels <= 2     ← STA+NAN 允许
* #{ managed } <= 1, #{ P2P-client, P2P-GO } <= 1, total <= 2 ...
* #{ managed } <= 1, #{ AP } <= 1,         total <= 2 ...
* #{ monitor } <= 2,                       total <= 2, #channels <= 2     ← monitor 独立
```

- STA + NAN：✅
- STA + monitor：❌ 未声明（AWDL 需要 NDI+monitor+STA 三并发，必须 patch 驱动扩表）
- 软件接口模式：`monitor`、`P2P-client`、`P2P-GO`、`NAN`、`EHT`

## 3. Action 帧发射（Gate 0(a)，`--mode action`，每档 1–2 帧）

发送 Apple AWDL PSF Action：DA=`00:25:00:ff:94:73`，SA=接口 MAC，`00:17:f2` vendor action

| 接口 | 信道 | 结果 | 含义 |
|---|---|---|---|
| `wlan0` | 5745 | **ERR 107 ENOTCONN** | host 侧拒绝 off-channel mgmt_tx |
| `wlan0` | 2422（当前信道） | **ERR 107 ENOTCONN** | 同信道也拒，不是信道问题 |
| `wlan0` + `--use-wdev` | 5745 | **ERR 107 ENOTCONN** | 换 wdev 寻址无效 |
| `wifi-aware0` | 5745 | **ERR 100 ENETDOWN**（接口未 up） | 未 up 时前置失败 |
| `wifi-aware0`（清理后的第二次） | 5745 | **ERR 95 ENOTSUP** | NAN vdev 不支持该 mgmt_tx 路径 |

dmesg 无 `mgmt_tx` 拒绝日志（只有 PowerDet 噪声）→ 拒绝发生在 host 的 `hdd_mgmt_tx` / cfg80211 检查层，没到固件。

## 4. 结论

- **0(a) 原厂驱动：不通。** 三个接口路径全部拒绝，且不是信道/寻址问题，是 host 侧的授权检查（qualcomm-airdrop 的补丁正是绕过这一点，改走 NDI self-peer + `WMI_VDEV_ADD_MAC_ADDR_TO_RX_FILTER_CMDID`）。
- **0(b) 部分通。** STA + NAN 双 vdev 已被固件接受（`wifi-aware0` 常驻）；但 STA + monitor 不在组合表内，需要 patch `policy_mgr`/`iface_combination` 扩表。
- **0(c) 未能测。** 前提 0(a) 不通。
- **这不是"判死"**：Gate 0 的意义是确认「有没有免编译的旁路」。答案是**没有旁路**——必须走 Gate 1/2（自编驱动 + patch），与 qualcomm-airdrop 在 Razr 上的路径完全一致。它们的 stock 固件同样拒绝 `00:17:f2` TX，靠 patch 后走 NDI self-peer 才成。

## 5. 下一步（需人决策）

1. 只验证 NDI 可用性：把 `wifi-aware0` up 后看能否 `ping6`（需 NAN 服务配合，风险中）
2. 直接进 Gate 1：PC 上按 §6 预算（10–12G）编 baseline `qca_cld3_wcn7750.ko`，先做**未修改**驱动的 rmmod/insmod 往返验证 + CRC 比对（不动功能，最安全的编译验证）
3. 等社区适配

风险提示：0(a) 的 ENOTCONN 在 patch 后是否变成固件层丢包，仍未知；这是 WCN7750 与 WCN7851 的差异所在。
