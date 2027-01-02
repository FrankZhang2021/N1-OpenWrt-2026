# 斐讯 N1 旁路由固件 · ImmortalWrt 25.12

面向斐讯 N1（S905D）的轻量级旁路由固件。主路由负责宽带拨号和无线接入，N1 提供代理分流、WireGuard VPN、策略路由、DNS 过滤、按设备指定网关和流量统计。

[下载最新固件](https://github.com/FrankZhang2021/N1-OpenWrt-2026/releases/latest) · [查看编译记录](https://github.com/FrankZhang2021/N1-OpenWrt-2026/actions/workflows/armsr_armv8.yml) · [查看 N1 编译配置](armsr/armv8/N1/.config)

## 首次使用

建议首次使用时全新刷写。默认管理地址为 `192.168.3.2`，上游网关为 `192.168.3.1`。首次登录后请修改默认密码。若主路由已提供 DHCP，请先核对下方的 [DHCP 设置](#dhcp)，避免两台设备同时分配地址。

## 内置插件、网络协议与主题

当前配置包含 **9 个功能插件、2 个系统插件和 2 个主题**，另提供 [WireGuard VPN](#wireguard-vpn) 协议支持。每个版本的具体清单见对应的 [Release](https://github.com/FrankZhang2021/N1-OpenWrt-2026/releases)。

| 类别 | 组件 | 软件包 | 主要用途 |
| --- | --- | --- | --- |
| 功能插件 | [PassWall](https://github.com/Openwrt-Passwall/openwrt-passwall) | `luci-app-passwall` | 代理管理与流量分流 |
| 功能插件 | [PBR 策略路由](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-pbr) | `luci-app-pbr` | 按来源设备或目标地址选择出口，默认关闭 |
| 功能插件 | [MosDNS](https://github.com/sbwml/luci-app-mosdns) | `luci-app-mosdns` | DNS 分流与加速，默认关闭 |
| 功能插件 | [AdGuard Home](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-adguardhome) | `luci-app-adguardhome` | DNS 广告过滤与查询统计，核心已内置，默认关闭 |
| 功能插件 | [指定网关](https://github.com/huladabang/luci-app-device-gateway) | `luci-app-device-gateway` | 按 MAC 地址分配固定 IPv4、网关和 DNS，需由 N1 提供 DHCPv4 |
| 功能插件 | [ARP 绑定](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-arpbind) | `luci-app-arpbind` | 管理 IP 与 MAC 地址绑定 |
| 功能插件 | [ttyd](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ttyd) | `luci-app-ttyd` | 通过浏览器访问终端 |
| 功能插件 | [nlbwmon](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nlbwmon) | `luci-app-nlbwmon` | 按设备统计经过 N1 的流量 |
| 功能插件 | [Argon 配置](https://github.com/jerrykuku/luci-app-argon-config) | `luci-app-argon-config` | 调整 Argon 主题外观 |
| 系统插件 | 防火墙 | `luci-app-firewall` | 管理防火墙规则和端口转发 |
| 系统插件 | 软件包管理 | `luci-app-package-manager` | 安装、更新和卸载软件包 |
| 网络协议 | [WireGuard VPN](https://github.com/immortalwrt/luci/tree/openwrt-25.12/protocols/luci-proto-wireguard) | `luci-proto-wireguard` | 在 LuCI 中管理 WireGuard 接口和对端 |
| 主题 | [Argon](https://github.com/jerrykuku/luci-theme-argon) | `luci-theme-argon` | 搭配 Argon 配置插件使用 |
| 主题 | Bootstrap | `luci-theme-bootstrap` | LuCI 标准主题 |

后台核心和依赖不重复计入插件数量。需要同时启用广告过滤和 DNS 分流时，请参阅 [AdGuard Home 配置示例](#adguard-home)。

## 自动构建

GitHub Actions 每月 1 日 UTC 00:00（北京时间 08:00）定时构建，也支持手动触发。成功后自动发布 `.img.xz` 镜像，保留最近 10 个 Release。发布说明从镜像文件名提取固件和内核版本。

发布说明从本次构建的 `.manifest` 清单读取软件包名与版本号，保留 `-r1` 等打包修订号。后台核心程序、LuCI 插件和主题分表列出。缺少清单时，脚本会按编译配置列出组件，无法确认的版本标为“未提供”。

“WireGuard VPN”表单独列出 `luci-proto-wireguard` 和 `wireguard-tools` 的版本。打包时会用 Flippy 内核和模块替换原有模块，因此不展示原始清单中的 `kmod-wireguard` 版本。构建流程会检查根文件系统中的 `wg`、netifd 接口脚本和 LuCI 协议文件，并在镜像卸载前检查最终内核的 WireGuard 模块或内建支持。

“后台核心程序”表会逐项列出 PassWall 随固件打包的代理核心（如 Xray、sing-box 和 Shadowsocks Rust），以及 MosDNS（`mosdns`）、AdGuard Home（`adguardhome`）和 PBR（`pbr`）的后台程序。“LuCI 插件”表单独列出管理界面（包括 `luci-app-pbr`）的版本。表中版本对应构建时的软件包，刷机后手动更新或切换核心不会改变发布说明。

发布说明会显示编译耗时，从编译开始计至镜像打包完成，不含环境准备、依赖下载和上传时间。每个 `.img.xz` 文件都会列出压缩包大小（MiB 和字节数）及 SHA-256 校验值。请在解压前校验下载的文件。在 macOS 上可运行 `shasum -a 256 <文件名>`，在 Linux 上可运行 `sha256sum <文件名>`，将输出的 64 位十六进制值与发布说明中对应文件的校验值比对。

Release 名称、Git 标签和下载文件名共用同一个编译时间（北京时间，精确到秒）。以下示例表示 2026 年 12 月 28 日 23:04:27 开始编译，第 37 次运行的第 1 次尝试。

| 项目 | 命名示例 |
| --- | --- |
| Release 名称和 Git 标签 | `OpenWrt_20261228_T230427_B37_A1` |
| 固件文件名 | `openwrt_s905d_n1_20261228_T230427_B37_A1_R26.12.26_k6.12.123-flippy-95+o.img.xz` |

`T` 表示编译开始时间，`B` 表示工作流运行编号，`A` 表示该次运行的尝试次数。重新运行同一任务时，`B37` 保持不变，`A1` 递增为 `A2`。即使固件和内核版本相同，不同构建的镜像也能保存在同一目录中。

标签指向本仓库触发该次构建的提交。发布前会检查标签是否已存在，发布后会核对标签与提交是否一致。发布说明提供对应提交和本次运行记录的链接。

## 网络与服务说明

默认 LAN 接口为 `eth0`，管理地址为 `192.168.3.2/24`，上游网关为 `192.168.3.1`，未配置独立 WAN 接口。使用其他网段时，请同步修改 N1 的地址、网关及客户端设置。<br>
本仓库提供 `/etc/config/network` 并调整 PBR 的默认设置，未提供自定义 `/etc/config/dhcp` 或 `/etc/config/firewall`。最终配置还会受构建时的上游版本、插件及保留的旧配置影响。

### DHCP

当前源码没有显式关闭 LAN DHCP。ImmortalWrt 的[上游 DHCP 配置](https://github.com/immortalwrt/immortalwrt/blob/openwrt-25.12/package/network/services/dnsmasq/files/dhcp.conf)预设 LAN 地址池起始值为 100、数量为 150、租期为 12 小时；在本项目网段下对应 `192.168.3.100` 至 `192.168.3.249`。不能仅凭“旁路由固件”认定 DHCP 已关闭。<br>
若由主路由分配地址，请在 N1 的“网络 → 接口 → LAN → DHCP 服务器”中勾选“忽略此接口”，并确认 N1 不额外提供 DHCPv6/RA 服务。关闭 LAN DHCP 不等于关闭 dnsmasq 的 DNS 服务。<br>
需要经过 N1 的客户端，可手动将 IPv4 网关设为 `192.168.3.2`；也可由主路由通过 DHCP 选项 3 下发该网关，通过选项 6 下发 DNS 地址。N1 自身的网关仍为 `192.168.3.1`。若改由 N1 提供 DHCP，请先关闭主路由的 DHCP，避免重复分配。

### 按设备指定网关与 DNS

`luci-app-device-gateway` 与 MosDNS 一样，在构建时从上游源码获取并编入固件；同时预装同步脚本需要的 `flock`。上游 v1.0.0 仅提供 IPK，本项目通过 ImmortalWrt 25.12 构建系统生成对应的软件包格式。上游目前实测的是 ImmortalWrt 24.10，本项目的 25.12 运行效果仍需刷机后验证。<br>
在“网络 → 指定网关”中添加网关预设和设备规则。插件通过本机 dnsmasq 的 DHCPv4 标签下发固定 IP、网关（选项 3）及 DNS（选项 6），因此需要由 N1 实际提供 DHCPv4。若 DHCP 由主路由提供，应在主路由侧设置这些选项；仅将插件装在旁路由上，无法改变主路由下发的租约。<br>
设备使用 N1 的 MosDNS 时，可将其 DNS 指向 `192.168.3.2`，由 dnsmasq 转交 MosDNS；插件中的 DNS 字段填写 IPv4 地址。保存规则后，让客户端重新获取租约，并核对实际收到的地址、网关和 DNS。IPv6 默认路由仍由 RA 等机制管理。<br>
上游默认启用插件但不预设设备规则，具体网关和 DNS 需自行添加。

### DNS

默认网络文件没有填写上游 DNS；设置网关 `192.168.3.1` 不会自动将其设为 DNS。dnsmasq 的上游默认配置从 `/tmp/resolv.conf.d/resolv.conf.auto` 读取解析服务器，使用前应在 LAN 的自定义 DNS 中填写可用服务器，例如具备 DNS 服务的主路由 `192.168.3.1`。<br>
MosDNS 已安装，但[打包脚本调用的调整函数](https://github.com/unifreq/openwrt_packit/blob/master/public_funcs)会将其 `enabled`、`redirect` 设为 `0`，因此默认不会自动启用 DNS 分流。[当前 MosDNS 配置](https://github.com/sbwml/luci-app-mosdns/blob/v5/luci-app-mosdns/root/etc/config/mosdns)的监听端口为 `5335`。<br>
需要 DNS 分流时，在 MosDNS 页面配置上游并启用服务及 DNS 转发接管，使客户端请求经 N1 的 dnsmasq 转交 MosDNS；确认解析正常后，再将客户端 DNS 或主路由 DHCP 下发的 DNS 设为 `192.168.3.2`。同时使用 PassWall 时，应协调两者的 DNS 设置，避免重复接管或相互转发形成循环。仅修改客户端 DNS 不会让其他流量自动经过 N1。<br>
网络配置中的 `delegate '0'` 仅关闭该接口的 IPv6 前缀委派，不代表全面禁用 IPv6，也不保证 IPv6 流量经过 N1。

### AdGuard Home

固件从 ImmortalWrt 25.12 的软件源编译 [AdGuard Home 核心](https://github.com/immortalwrt/packages/tree/openwrt-25.12/net/adguardhome)和 LuCI 管理页面。全新安装时[默认关闭](https://github.com/immortalwrt/packages/blob/openwrt-25.12/net/adguardhome/files/adguardhome.conf)，无需另行下载核心。保留配置升级时，以原有设置为准。

如需同时使用 MosDNS 和 AdGuard Home，可按以下顺序配置。端口仅为示例，请先确认未被占用。

1. 启用 MosDNS，确认 `127.0.0.1:5335` 能独立解析域名。
2. 在“服务 → AdGuard Home”中启用服务，首次访问 `http://192.168.3.2:3000` 完成初始化。管理页面可保留 3000 端口，DNS 监听设为 `127.0.0.1:5354`，上游填 `127.0.0.1:5335`。
3. 确认过滤服务可用后，关闭 MosDNS 的自动接管，让 dnsmasq 保留 53 端口，仅向 `127.0.0.1#5354` 转发。检查 PassWall 的 DNS 设置，避免重复接管或将查询转回 dnsmasq。

此时查询路径为 `客户端 → dnsmasq → AdGuard Home → MosDNS → 上游 DNS`。停用 AdGuard Home 前，请先恢复 dnsmasq 的上游设置。

### WireGuard VPN

全新安装时不创建 WireGuard 接口，不预置密钥、对端、路由或防火墙规则。保留配置升级时，已有的隧道配置可能继续生效。

在 LuCI 的「网络 → 接口 → 添加新接口」中选择「WireGuard VPN」，按需配置接口、对端和允许的 IP 范围。启用前请核对路由和防火墙区域，避免与 PassWall 分流或现有 DNS 设置冲突。保存并应用后，可通过 SSH 运行 `wg show` 查看接口和最近一次握手时间。

### PBR 策略路由

固件内置 [PBR 服务](https://github.com/immortalwrt/packages/tree/openwrt-25.12/net/pbr)和 LuCI 管理页面。全新安装时 PBR 默认关闭，无活动策略。N1 通过单网口连接主路由，因此 PBR 的 IPv4 上行接口预设为逻辑接口 `lan`。保留配置升级或改用独立 WAN 时，请在「服务 → 策略路由 → 高级设置」中核对上行接口。

如需让一台设备使用 WireGuard，先确认设备的网关指向 N1，且隧道和防火墙转发已配置好。在 PassWall 访问控制中将该设备设为「不代理」，再在 PBR 中按设备的固定源 IP 选择 WireGuard 出口。避免为同一设备重复添加手动策略路由。启用后可用 `/etc/init.d/pbr status` 检查策略，并从该设备验证出口和局域网访问。

PBR 只处理经过 N1 的流量。按客户端 IPv4 地址匹配的策略不会自动覆盖 IPv6 或 MosDNS 从 N1 本机发出的上游查询。

### 防火墙

本项目没有主动关闭防火墙，也没有添加自定义 LAN NAT 规则。[上游防火墙配置](https://github.com/immortalwrt/immortalwrt/blob/openwrt-25.12/package/network/config/firewall/files/firewall.config)允许 LAN 区域的输入、输出和转发，并在 WAN 区域配置地址伪装（masquerade）。<br>
由于 N1 使用单个 LAN 接口连接主路由，转发流量可能从同一 LAN 接口进入和离开；上游的 WAN 地址伪装不会因此自动作用于 LAN。是否需要额外的 LAN 地址伪装，应结合回程路径和代理模式确定。<br>
使用 PassWall 时应保留防火墙服务，由插件按配置管理透明代理规则。工作流向打包工具传入 `SW_FLOWOFFLOAD=0` 和 `SFE_FLOW=0`。实际生效规则可在设备上通过 `uci show firewall` 和 `nft list ruleset` 检查。

## 致谢

本项目基于 [ImmortalWrt-25.12](https://github.com/immortalwrt/immortalwrt/tree/openwrt-25.12) 源码编译，使用 flippy 的[脚本](https://github.com/unifreq/openwrt_packit)和 ophub 维护的[内核](https://github.com/ophub/kernel/releases/tag/kernel_stable)打包成完整固件，感谢开发者们的无私分享。<br>
flippy 固件的更多细节参考[恩山论坛帖子](https://www.right.com.cn/forum/thread-4076037-1-1.html)。
