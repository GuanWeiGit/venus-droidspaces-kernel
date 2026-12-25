# venus-droidspaces-kernel

小米 11（`venus` / M2011K2C / SM8350）**Droidspaces 容器支持（含 Docker）** 内核的 GitHub Actions 云端构建仓库。

- 目标 ROM：官方 MIUI 14 `V14.0.8.0.TKBCNXM`（Android 13），原厂内核 `5.4.147-qgki-g369674717ad3`
- 内核源码：`C-L-Org/android_kernel_xiaomi_sm8350_miyume` @ `c1957e488b`（5.4.302，`venus_defconfig`，已在 venus 上验证可用的 AnyKernel3 基线）
- 工具链：ZyCromerZ Clang 14.0.6 + LLD（与 venus-kernel-finasu CI 一致）
- Root：**不内置 KernelSU/FinaSU**（`CONFIG_KSU=n`），保留手机现有 Magisk（AnyKernel3 替换 kernel 时保留 Magisk 修补后的 ramdisk）
- 产物：`AnyKernel3` 卡刷包 + 裸 `Image` / `Image.gz` / `kernel.config` / `Module.symvers` / CRC 门禁报告

## 补丁

| 文件 | 作用 |
|---|---|
| `patches/001-GKI-5.4-sysvipc-kabi.patch` | 把 `task_struct.sysvsem/sysvshm` 移入 `ANDROID_KABI_RESERVE(6/7/8)`（改编自 Droidspaces-OSS 官方 `001.GKI-below-6.12-fix_sysvipc_kabi_6_7_8.patch`） |
| `patches/002-GKI-5.4-posix-mqueue-kabi.patch` | 把 `user_struct.mq_bytes` 移入 `ANDROID_KABI_RESERVE(1)`（官方 `002.5.10_or_lower_...` 的本树适配版） |
| `patches/003-venus_defconfig-droidspaces.patch` | `venus_defconfig`：关闭 `KSU*`，打开 Droidspaces GKI 安全清单 |

## 配置门禁（CI 强制）

- 必须 `=y`：`SYSVIPC` `POSIX_MQUEUE` `IPC_NS` `PID_NS` `USER_NS` `DEVTMPFS` `NETFILTER_XT_MATCH_ADDRTYPE` `IP6_NF_NAT` `IP6_NF_TARGET_MASQUERADE` `MACVLAN` `NETFILTER_XT_TARGET_LOG` `NETFILTER_XT_MATCH_RECENT` `IP_SET` `IP_SET_HASH_IP` `IP_SET_HASH_NET` `NETFILTER_XT_SET` `TMPFS_POSIX_ACL` `TMPFS_XATTR` `MODVERSIONS` `MODULE_UNLOAD` `PREEMPT` `SMP`
- 必须关闭：`CFS_BANDWIDTH` `CGROUP_PIDS`（GKI 上会破坏 kABI 且无补丁可救）、`CGROUP_DEVICE`、`KSU` `KSU_SUSFS`
- `scripts/crcgate.py`：用本机原厂 223 个 vendor 模块（`/vendor/lib/modules/5.4-gki/*.ko`）`__versions` 段的 3440 个 `(符号, CRC)` 与本次构建的 `Module.symvers` 逐一比对；任何 CRC 变化或符号丢失 → `kABI BROKEN`，CI 失败

## 刷入（手机端自行执行）

1. 备份已存于本机 `backup_images/`（boot_a/b、vendor_boot_a/b、dtbo_a/b，SHA256 已与设备分区核对一致）
2. TWRP / OrangeFox 或 Kernel Flasher 类 App 刷入 `venus-Droidspaces-*.zip`（AnyKernel3）
3. 回退：`fastboot flash boot_a backup_images/boot_a.img`
