from argostranslate import package

package.update_package_index()
available_packages = package.get_available_packages()

# 找 English -> Chinese 的包
pkg = next(
    p for p in available_packages
    if p.from_code == "en" and p.to_code in ("zh", "zh_cn", "zh-CN", "zh_Hans")
)

download_path = pkg.download()
package.install_from_path(download_path)

print("✅ Argos package installed:", pkg)