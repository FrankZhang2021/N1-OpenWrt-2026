#!/bin/bash

# Adjust source code
patch -p1 -f < $(dirname "$0")/luci.patch


# Adjust packages

# mosdns v5 on snapshots/openwrt-25.12 requires newer golang
rm -rf feeds/packages/lang/golang
git clone https://github.com/sbwml/packages_lang_golang -b 26.x --depth=1 feeds/packages/lang/golang

# Rust bootstrap may download LLVM and rust-dev from the Rust CI artifact
# server. These artifacts are not required for building the target firmware,
# so disable CI LLVM downloads and omit the optional llvm-tools component.
RUST_MAKEFILE="feeds/packages/lang/rust/Makefile"
RUST_BOOTSTRAP="feeds/packages/lang/rust/files/bootstrap.toml"
if [ -f "$RUST_MAKEFILE" ]; then
  sed -i 's/dist build-manifest rustc rust-std cargo llvm-tools rust-src/dist build-manifest rustc rust-std cargo rust-src/' "$RUST_MAKEFILE"
else
  echo "ERROR: Rust Makefile not found at $RUST_MAKEFILE"
  exit 1
fi

# The Rust package's source directory may provide bootstrap.toml below
# build_dir after package preparation rather than in the feeds Makefile.
# Inject the setting into every bootstrap.toml discovered in the Rust source.
# This also handles feed revisions that ship the file with a different name/layout.
RUST_SRC_DIR="feeds/packages/lang/rust"
find "$RUST_SRC_DIR" -type f \( -name 'bootstrap.toml' -o -name 'bootstrap.toml.template' \) -print0 |
while IFS= read -r -d '' file; do
  if grep -q '^\[llvm\]' "$file"; then
    sed -i '/^\[llvm\]/,/^\[/ s/^download-ci-llvm *=.*/download-ci-llvm = false/' "$file"
  else
    printf '\n[llvm]\ndownload-ci-llvm = false\n' >> "$file"
  fi
done

# 移除 openwrt feeds 过时的luci版本
rm -rf feeds/luci/applications/luci-app-passwall
rm -rf feeds/luci/applications/luci-app-mosdns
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
git clone https://github.com/sbwml/v2ray-geodata --depth=1 clone/v2ray-geodata
git clone https://github.com/jerrykuku/luci-theme-argon --depth=1 package/luci-theme-argon
git clone https://github.com/jerrykuku/luci-app-argon-config --depth=1 package/luci-app-argon-config

cp -rf clone/passwall/luci-app-passwall feeds/luci/applications/
cp -rf clone/mosdns/luci-app-mosdns feeds/luci/applications/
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
