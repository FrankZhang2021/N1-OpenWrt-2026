#!/bin/bash

set -e

# Adjust source code
patch -p1 -f < $(dirname "$0")/luci.patch


# Adjust packages

# N1 reaches the main router through lan. Only change the packaged PBR defaults.
PBR_CONFIG="feeds/packages/net/pbr/files/etc/config/pbr"
sed -i "/^config pbr /,/^$/ {
  s/option uplink_interface .*/option uplink_interface 'lan'/
  s/option enabled .*/option enabled '0'/
}" "$PBR_CONFIG"

# xray-core requires Go 1.27 or newer.
rm -rf feeds/packages/lang/golang
git clone https://github.com/sbwml/packages_lang_golang -b 27.x --depth=1 feeds/packages/lang/golang

# The replacement Go 1.27 feed provides golang/host without a version suffix.
AGH_MAKEFILE="feeds/packages/net/adguardhome/Makefile"
sed -i 's|^PKG_BUILD_DEPENDS:=golang1\.27/host$|PKG_BUILD_DEPENDS:=golang/host|' "$AGH_MAKEFILE"
grep -qx 'PKG_BUILD_DEPENDS:=golang/host' "$AGH_MAKEFILE" || {
  echo "Check AdGuard Home's Go build dependency against the 27.x feed" >&2
  exit 1
}

# Build LLVM from the Rust source tarball. Rust CI expires its binary artifacts.
RUST_MAKEFILE="feeds/packages/lang/rust/Makefile"
sed -i \
  -e 's/--set=llvm\.download-ci-llvm=true/--set=llvm.download-ci-llvm=false/' \
  -e 's/ llvm-tools / /g' \
  "$RUST_MAKEFILE"
grep -Fq -- '--set=llvm.download-ci-llvm=false' "$RUST_MAKEFILE" || {
  echo "Rust feed no longer has the expected LLVM configure option" >&2
  exit 1
}

# 移除 openwrt feeds 过时的luci版本
rm -rf feeds/luci/applications/luci-app-passwall
rm -rf feeds/luci/applications/luci-app-mosdns
rm -rf feeds/luci/applications/luci-app-device-gateway
rm -rf feeds/packages/net/v2ray-geodata
rm -rf feeds/packages/net/v2dat
rm -rf feeds/packages/net/mosdns

# 移除本地 package 中可能残留的主题和设置插件
rm -rf package/luci-theme-argon
rm -rf package/luci-app-argon-config
rm -rf package/mosdns
rm -rf package/v2ray-geodata
rm -rf package/v2dat

# Clone packages
git clone https://github.com/Openwrt-Passwall/openwrt-passwall --depth=1 clone/passwall
git clone https://github.com/sbwml/luci-app-mosdns -b v5 --depth=1 clone/mosdns
git clone https://github.com/huladabang/luci-app-device-gateway -b main --depth=1 clone/device-gateway
git clone https://github.com/sbwml/v2ray-geodata --depth=1 clone/v2ray-geodata
git clone https://github.com/jerrykuku/luci-theme-argon --depth=1 package/luci-theme-argon
git clone https://github.com/jerrykuku/luci-app-argon-config --depth=1 package/luci-app-argon-config

cp -rf clone/passwall/luci-app-passwall feeds/luci/applications/
cp -rf clone/mosdns/luci-app-mosdns feeds/luci/applications/
cp -rf clone/device-gateway feeds/luci/applications/luci-app-device-gateway
cp -rf clone/v2ray-geodata feeds/packages/net/
cp -rf clone/mosdns/mosdns feeds/packages/net/
cp -rf clone/mosdns/geo2txt feeds/packages/net/

if [ -d clone/mosdns/v2dat ]; then
  cp -rf clone/mosdns/v2dat feeds/packages/net/
else
  echo "INFO: v2dat package not found in clone/mosdns, skip copying"
fi

sed -i '/luci-app-attendedsysupgrade/d' feeds/luci/collections/luci/Makefile

# Clean packages
rm -rf clone
