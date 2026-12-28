# 项目简介
本固件适配斐讯 N1 旁路由模式，追求轻量，不具备 PPPoE、WiFi 相关功能。<br>
固件包含 Argon 主题、Argon 配置插件以及下列 luci-app：<br>
[luci-app-mosdns](https://github.com/sbwml/luci-app-mosdns)：DNS 分流与加速。<br>
[luci-app-adguardhome](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-adguardhome)：DNS 广告过滤与查询统计，预装核心，默认关闭。<br>
[luci-app-device-gateway](https://github.com/huladabang/luci-app-device-gateway)：按设备 MAC 分配固定 IPv4、网关和 DNS，入口为“网络 → 指定网关”。<br>
[luci-app-passwall](https://github.com/Openwrt-Passwall/openwrt-passwall)：传统代理工具。内存占用稍低、简单易用。<br>
[luci-app-arpbind](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-arpbind)：IP 与 MAC 地址绑定管理。<br>
[luci-app-ttyd](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-ttyd)：网页终端，可在浏览器中执行命令。<br>
[luci-app-nlbwmon](https://github.com/immortalwrt/luci/tree/openwrt-25.12/applications/luci-app-nlbwmon)：网络流量统计，可查看经过本机的设备流量。<br>

***
# 自动构建

每月 1 日 UTC 00:00（北京时间 08:00）自动运行，也可在 GitHub Actions 页面手动触发。构建成功后发布 `.img.xz` 固件，保留最近 10 个 Release。

***
# 网络与服务说明

默认 LAN 接口为 `eth0`，管理地址为 `192.168.3.2/24`，上游网关为 `192.168.3.1`，未配置独立 WAN 接口。使用其他网段时，请同步修改 N1 的地址、网关及客户端设置。<br>
本仓库仅覆盖 `/etc/config/network`，没有提供自定义 `/etc/config/dhcp` 或 `/etc/config/firewall`；以下说明基于当前上游源码与打包逻辑，最终配置还会受构建时的上游版本、插件及保留的旧配置影响。

## DHCP

当前源码没有显式关闭 LAN DHCP。ImmortalWrt 的[上游 DHCP 配置](https://github.com/immortalwrt/immortalwrt/blob/openwrt-25.12/package/network/services/dnsmasq/files/dhcp.conf)预设 LAN 地址池起始值为 100、数量为 150、租期为 12 小时；在本项目网段下对应 `192.168.3.100` 至 `192.168.3.249`。不能仅凭“旁路由固件”认定 DHCP 已关闭。<br>
若由主路由分配地址，请在 N1 的“网络 → 接口 → LAN → DHCP 服务器”中勾选“忽略此接口”，并确认 N1 不额外提供 DHCPv6/RA 服务。关闭 LAN DHCP 不等于关闭 dnsmasq 的 DNS 服务。<br>
需要经过 N1 的客户端，可手动将 IPv4 网关设为 `192.168.3.2`；也可由主路由通过 DHCP 选项 3 下发该网关，通过选项 6 下发 DNS 地址。N1 自身的网关仍为 `192.168.3.1`。若改由 N1 提供 DHCP，请先关闭主路由的 DHCP，避免重复分配。

## 按设备指定网关与 DNS

`luci-app-device-gateway` 与 MosDNS 一样，在构建时从上游源码获取并编入固件；同时预装同步脚本需要的 `flock`。上游 v1.0.0 仅提供 IPK，本项目通过 ImmortalWrt 25.12 构建系统生成对应的软件包格式。上游目前实测的是 ImmortalWrt 24.10，本项目的 25.12 运行效果仍需刷机后验证。<br>
在“网络 → 指定网关”中添加网关预设和设备规则。插件通过本机 dnsmasq 的 DHCPv4 标签下发固定 IP、网关（选项 3）及 DNS（选项 6），因此需要由 N1 实际提供 DHCPv4。若 DHCP 由主路由提供，应在主路由侧设置这些选项；仅将插件装在旁路由上，无法改变主路由下发的租约。<br>
设备使用 N1 的 MosDNS 时，可将其 DNS 指向 `192.168.3.2`，由 dnsmasq 转交 MosDNS；插件中的 DNS 字段填写 IPv4 地址。保存规则后，让客户端重新获取租约，并核对实际收到的地址、网关和 DNS。IPv6 默认路由仍由 RA 等机制管理。<br>
上游默认启用插件但不预设设备规则，具体网关和 DNS 需自行添加。

## DNS

默认网络文件没有填写上游 DNS；设置网关 `192.168.3.1` 不会自动将其设为 DNS。dnsmasq 的上游默认配置从 `/tmp/resolv.conf.d/resolv.conf.auto` 读取解析服务器，使用前应在 LAN 的自定义 DNS 中填写可用服务器，例如具备 DNS 服务的主路由 `192.168.3.1`。<br>
MosDNS 已安装，但[打包脚本调用的调整函数](https://github.com/unifreq/openwrt_packit/blob/master/public_funcs)会将其 `enabled`、`redirect` 设为 `0`，因此默认不会自动启用 DNS 分流。[当前 MosDNS 配置](https://github.com/sbwml/luci-app-mosdns/blob/v5/luci-app-mosdns/root/etc/config/mosdns)的监听端口为 `5335`。<br>
需要 DNS 分流时，在 MosDNS 页面配置上游并启用服务及 DNS 转发接管，使客户端请求经 N1 的 dnsmasq 转交 MosDNS；确认解析正常后，再将客户端 DNS 或主路由 DHCP 下发的 DNS 设为 `192.168.3.2`。同时使用 Passwall 时，应协调两者的 DNS 设置，避免重复接管或相互转发形成循环。仅修改客户端 DNS 不会让其他流量自动经过 N1。<br>
网络配置中的 `delegate '0'` 仅关闭该接口的 IPv6 前缀委派，不代表全面禁用 IPv6，也不保证 IPv6 流量经过 N1。

## AdGuard Home

固件从 ImmortalWrt 25.12 的软件源编译 [AdGuard Home 核心](https://github.com/immortalwrt/packages/tree/openwrt-25.12/net/adguardhome)和 LuCI 管理页面。全新安装时[默认关闭](https://github.com/immortalwrt/packages/blob/openwrt-25.12/net/adguardhome/files/adguardhome.conf)，无需另行下载核心。保留配置升级时，以原有设置为准。

如需同时使用 MosDNS 和 AdGuard Home，可按以下顺序配置。端口仅为示例，请先确认未被占用。

1. 启用 MosDNS，确认 `127.0.0.1:5335` 能独立解析域名。
2. 在“服务 → AdGuard Home”中启用服务，首次访问 `http://192.168.3.2:3000` 完成初始化。管理页面可保留 3000 端口，DNS 监听设为 `127.0.0.1:5354`，上游填 `127.0.0.1:5335`。
3. 确认过滤服务可用后，关闭 MosDNS 的自动接管，让 dnsmasq 保留 53 端口，仅向 `127.0.0.1#5354` 转发。检查 PassWall 的 DNS 设置，避免重复接管或将查询转回 dnsmasq。

此时查询路径为 `客户端 → dnsmasq → AdGuard Home → MosDNS → 上游 DNS`。停用 AdGuard Home 前，请先恢复 dnsmasq 的上游设置。

## 防火墙

本项目没有主动关闭防火墙，也没有添加自定义 LAN NAT 规则。[上游防火墙配置](https://github.com/immortalwrt/immortalwrt/blob/openwrt-25.12/package/network/config/firewall/files/firewall.config)允许 LAN 区域的输入、输出和转发，并在 WAN 区域配置地址伪装（masquerade）。<br>
由于 N1 使用单个 LAN 接口连接主路由，转发流量可能从同一 LAN 接口进入和离开；上游的 WAN 地址伪装不会因此自动作用于 LAN。是否需要额外的 LAN 地址伪装，应结合回程路径和代理模式确定。<br>
使用 Passwall 时应保留防火墙服务，由插件按配置管理透明代理规则。工作流向打包工具传入 `SW_FLOWOFFLOAD=0` 和 `SFE_FLOW=0`。实际生效规则可在设备上通过 `uci show firewall` 和 `nft list ruleset` 检查。

***
# 致谢
本项目基于 [ImmortalWrt-25.12](https://github.com/immortalwrt/immortalwrt/tree/openwrt-25.12) 源码编译，使用 flippy 的[脚本](https://github.com/unifreq/openwrt_packit)和 ophub 维护的[内核](https://github.com/ophub/kernel/releases/tag/kernel_stable)打包成完整固件，感谢开发者们的无私分享。<br>
flippy 固件的更多细节参考[恩山论坛帖子](https://www.right.com.cn/forum/thread-4076037-1-1.html)。
