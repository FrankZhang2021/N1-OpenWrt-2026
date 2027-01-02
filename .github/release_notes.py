"""Stage N1 images with unique filenames and generate matching release notes."""

import hashlib
import os
import re
import shutil
import sys
import time
from pathlib import Path


# Map LuCI apps to their backend packages, excluding helpers and geodata.
CORE_PACKAGES = {
    "luci-app-passwall": {
        "xray-core": "Xray",
        "sing-box": "sing-box",
        "sing-box-tiny": "sing-box Tiny",
        "shadowsocks-rust-sslocal": "Shadowsocks Rust 客户端",
        "shadowsocks-rust-ssserver": "Shadowsocks Rust 服务端",
        "shadowsocksr-libev-ssr-local": "ShadowsocksR Local",
        "shadowsocksr-libev-ssr-redir": "ShadowsocksR Redir",
        "shadowsocksr-libev-ssr-server": "ShadowsocksR Server",
        "hysteria": "Hysteria",
        "naiveproxy": "NaiveProxy",
        "shadow-tls": "ShadowTLS",
    },
    "luci-app-mosdns": {"mosdns": "MosDNS"},
    "luci-app-adguardhome": {"adguardhome": "AdGuard Home"},
    "luci-app-pbr": {"pbr": "PBR"},
}


def format_version(version):
    return f"`{version}`" if version else "未提供"


def print_wireguard_versions(packages):
    components = {
        "luci-proto-wireguard": "LuCI 协议支持",
        "wireguard-tools": "命令行工具 `wg`",
    }
    if not components.keys() & packages.keys():
        return
    print("### WireGuard VPN\n")
    print("全新安装默认不创建隧道。可在 LuCI 的「网络 → 接口 → 添加新接口」中选择 WireGuard VPN。\n")
    print("| 组件 | 软件包 | 软件包版本 |")
    print("| --- | --- | --- |")
    for name, title in components.items():
        print(f"| {title} | `{name}` | {format_version(packages.get(name))} |")
    print()


def print_core_versions(packages, titles):
    plugins = [app for app in CORE_PACKAGES if app in packages]
    if not plugins:
        return
    print("### 后台核心程序\n")
    print("| 所属插件 | 核心程序 | 软件包 | 软件包版本 |")
    print("| --- | --- | --- | --- |")
    for app in plugins:
        title = titles.get(app, app.removeprefix("luci-app-"))
        cores = CORE_PACKAGES[app]
        matches = [name for name in cores if name in packages]
        if not matches:
            print(f"| {title} | 未识别到核心包 | — | 未提供 |")
        for name in matches:
            print(f"| {title} | {cores[name]} | `{name}` | {format_version(packages[name])} |")
    print()


def package_versions(rootfs):
    # ImmortalWrt may produce a profile-specific or target-wide manifest.
    prefix = rootfs.name.removesuffix("-targz-rootfs.tar.gz")
    for name in (prefix, prefix.removesuffix("-generic")):
        manifest = rootfs.with_name(name + ".manifest")
        if not manifest.is_file():
            continue
        packages = {}
        for line in manifest.read_text().splitlines():
            fields = line.split()
            if not fields or fields[0].startswith("#"):
                continue
            # Accept both "name - version" and "name version", including -rN.
            index = 2 if fields[1:2] == ["-"] else 1
            version = fields[index] if len(fields) > index else ""
            packages[fields[0]] = version if re.fullmatch(r"[\w.+:~-]+", version) else None
        if packages:
            return packages
    # Keep the image publishable if the upstream manifest layout changes.
    config = Path("openwrt/.config")
    if not config.is_file():
        raise SystemExit(f"No package manifest or build config for {rootfs}")
    print("本次未找到软件包清单，以下列表取自编译配置，无法确认版本号。\n")
    return dict.fromkeys(re.findall(r"^CONFIG_PACKAGE_([a-z0-9.+-]+)=y$", config.read_text(), re.M))


def main(output, rootfs):
    elapsed = int(time.time()) - int(os.environ["COMPILE_STARTED_AT"])
    if elapsed < 0:
        raise SystemExit("Compile start time is in the future")
    hours, remainder = divmod(elapsed, 3600)
    minutes, seconds = divmod(remainder, 60)

    prefix = "openwrt_s905d_n1_"
    images = sorted(output.glob(f"{prefix}*.img.xz"))
    if not images:
        raise SystemExit(f"No N1 image in {output}")

    # Reuse the compile timestamp even when packaging finishes after midnight.
    tag = os.environ["RELEASE_TAG"]
    if not re.fullmatch(r"OpenWrt_\d{8}_T\d{6}_B\d+_A\d+", tag):
        raise SystemExit(f"Unexpected release tag: {tag}")
    build = tag.removeprefix("OpenWrt_")
    staging = Path("release-images")
    staging.mkdir()

    print("## 斐讯 N1 · ImmortalWrt 25.12\n")
    print(f"**编译耗时** {hours} 小时 {minutes} 分 {seconds} 秒（从编译开始到镜像打包完成）\n")
    print("| 固件版本 | 内核版本 | 固件大小 | 镜像文件 |")
    print("| --- | --- | --- | --- |")
    checksums = []
    for image in images:
        suffix = image.name.removeprefix(prefix)
        version, sep, kernel = suffix.removesuffix(".img.xz").partition("_k")
        if not sep or not version or not kernel:
            raise SystemExit(f"Unexpected N1 image name: {image.name}")
        asset = staging / f"{prefix}{build}_{suffix}"
        shutil.copyfile(image, asset)
        size = asset.stat().st_size
        with asset.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        checksums.append(f"{digest}  {asset.name}")
        print(f"| {version} | {kernel} | {size / 1048576:.1f} MiB（{size:,} 字节） | `{asset.name}` |")

    print("\n### SHA-256 校验值\n")
    print("请在解压前校验下载的 `.img.xz` 文件。\n")
    print("```text")
    print("\n".join(checksums))
    print("```")

    print("\n## 首次使用\n")
    print("建议首次使用时全新刷写，登录后请立即修改默认密码。\n")
    print("- 管理地址为 `192.168.3.2`，默认网关为 `192.168.3.1`")
    print("- 默认账户为 `root`，密码为 `password`")

    print("\n## 内置组件\n")
    packages = package_versions(rootfs)
    print("后台核心程序与 LuCI 插件分别列出，版本号包含软件包修订号。\n")
    titles = {}
    for row in Path("README.md").read_text().splitlines():
        if row.startswith("| ") and "| `luci-" in row:
            title, package = row.split("|")[2:4]
            titles[package.strip(" `")] = title.strip().lstrip("[").split("](")[0]
    print_core_versions(packages, titles)
    if "luci-app-pbr" in packages and "pbr" in packages:
        print("全新安装默认关闭 PBR，IPv4 上行接口预设为 `lan`。可在「服务 → 策略路由」中配置。\n")
    print_wireguard_versions(packages)
    for label, prefix in (("LuCI 插件", "luci-app-"), ("主题", "luci-theme-")):
        names = sorted(p for p in packages if re.fullmatch(prefix + r"[\w.+-]+", p))
        if not names:
            raise SystemExit(f"No {prefix} packages found in manifest")
        print(f"### {label}（{len(names)} 个）\n")
        print("| 组件 | 软件包 | 软件包版本 |")
        print("| --- | --- | --- |")
        for name in names:
            title = titles.get(name, name.removeprefix(prefix))
            print(f"| {title} | `{name}` | {format_version(packages[name])} |")
        print()

    repo = f"https://github.com/{os.environ['GITHUB_REPOSITORY']}"
    sha = os.environ["GITHUB_SHA"]
    run = f"{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}/attempts/{os.environ['GITHUB_RUN_ATTEMPT']}"
    print(f"[配置指南]({repo}#readme) · [构建提交 `{sha[:7]}`]({repo}/commit/{sha}) · [本次构建记录]({run})")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
