"""Build native TokenTill downloads. Run from the checkout root."""
import json
import os
import platform
import plistlib
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def run(*args, **kwargs):
    subprocess.run(args, check=True, **kwargs)


VERSION = re.search(r'version: "(\d+\.\d+\.\d+)"', Path("package.blood").read_text())[1]
OUT = Path("dist") / VERSION
OS = platform.system()
ARCH = "arm64" if platform.machine().lower() in ("aarch64", "arm64") else "amd64"


def notices(folder):
    folder.mkdir(parents=True)
    shutil.copyfile("LICENSE", folder / "LICENSE")
    shutil.copyfile("THIRD-PARTY-NOTICES.md", folder / "THIRD-PARTY-NOTICES.md")
    blood = Path(shutil.which("blood")).resolve().parent
    if OS == "Windows":
        blood = blood.parent
    for name in ("LICENSE", "THIRD-PARTY-NOTICES.md", "UNICODE-LICENSE.txt"):
        shutil.copyfile(blood / name, folder / f"Blood-{name}")


def build(entry, target):
    run("blood", "build", entry, "-o", target)
    if OS == "Darwin":
        intel = target.with_suffix(".intel")
        run("blood", "build", entry, "--target", "x86_64-apple-darwin", "-o", intel)
        run("lipo", "-create", target, intel, "-output", target)
        intel.unlink()
        archs = subprocess.check_output(["lipo", "-archs", target], text=True)
        if set(archs.split()) != {"arm64", "x86_64"}:
            raise RuntimeError(f"Expected a universal executable, found {archs}")
        run("codesign", "--force", "--sign", "-", target)
    elif OS == "Linux":
        # Resolve the renderer from the download, never a build machine directory.
        run("patchelf", "--set-rpath", "$ORIGIN/lib", target)
        libs = subprocess.check_output(["ldd", target], text=True)
        if "not found" in libs or str(target.parent / "lib/libwgpu_native.so") not in libs:
            raise RuntimeError(libs)


def profile(home):
    env = dict(os.environ, HOME=home, USERPROFILE=home, XDG_CACHE_HOME=home,
               TOKENTILL_NO_UPDATE_CHECK="1")
    for key in ("OPENCODE_DATA_DIR", "XDG_DATA_HOME", "CLAUDE_CONFIG_DIR", "CODEX_HOME", "GEMINI_CLI_HOME"):
        env.pop(key, None)
    if OS == "Windows":
        del env["HOME"]
    return env


def smoke_test(archive, work):
    folder = work / "extracted"
    shutil.unpack_archive(archive, folder)
    cli = folder / ("tokentill.exe" if OS == "Windows" else "tokentill")
    with tempfile.TemporaryDirectory() as home:
        if OS == "Darwin":
            cli.chmod(0o755)  # Python's zip extractor ignores the Unix mode.
        output = subprocess.check_output([cli, "--json", "--fresh"], env=profile(home), timeout=30)
        if json.loads(output)["messages"] != 0 or not (Path(home) / "tokentill").is_dir():
            raise RuntimeError("Unexpected report or cache location in empty profile")


def mac_app(root, licenses):
    contents = root / "TokenTill.app/Contents"
    (contents / "MacOS").mkdir(parents=True)
    shutil.copytree(licenses, contents / "Resources/Licenses")
    icons = root / "TokenTill.iconset"
    icons.mkdir()
    for size in (16, 32, 128, 256, 512):
        for scale, suffix in ((1, ""), (2, "@2x")):
            dest = icons / f"icon_{size}x{size}{suffix}.png"
            run("sips", "-Z", str(size * scale), "assets/tokentill.png", "--out", dest,
                stdout=subprocess.DEVNULL)
    run("iconutil", "-c", "icns", icons, "-o", contents / "Resources/TokenTill.icns")
    info = dict(CFBundlePackageType="APPL", CFBundleExecutable="TokenTill",
                CFBundleIconFile="TokenTill.icns",
                CFBundleName="TokenTill", CFBundleIdentifier="io.github.brokedevcoding.tokentill",
                CFBundleShortVersionString=VERSION, CFBundleVersion=VERSION,
                LSMinimumSystemVersion="15.0", NSHighResolutionCapable=True)
    (contents / "Info.plist").write_bytes(plistlib.dumps(info))
    build("tokentill.gui.main", contents / "MacOS/TokenTill")
    run("codesign", "--force", "--sign", "-", contents.parent)
    run("codesign", "--verify", "--strict", "--deep", contents.parent)
    run("ditto", "-c", "-k", "--keepParent", contents.parent,
        OUT / f"TokenTill-Desktop-{VERSION}-macOS-universal.zip")


def linux_app(root, licenses):
    app = root / "usr/lib/tokentill"
    app.mkdir(parents=True)
    shutil.copytree(licenses, root / "usr/share/doc/tokentill-desktop")
    shutil.copytree(licenses.parent / "lib", app / "lib")
    build("tokentill.gui.main", app / "tokentill-gui")
    desktop = root / "usr/share/applications/tokentill.desktop"
    desktop.parent.mkdir(parents=True)
    (root / "usr/share/pixmaps").mkdir()
    shutil.copyfile("assets/tokentill.png", root / "usr/share/pixmaps/tokentill.png")
    desktop.write_text("""[Desktop Entry]
Type=Application
Name=TokenTill
Comment=Keep tabs on your AI spending.
Exec=/usr/lib/tokentill/tokentill-gui
Icon=tokentill
Terminal=false
Categories=Utility;
""")
    run("desktop-file-validate", desktop)
    (root / "DEBIAN").mkdir()
    (root / "DEBIAN/control").write_text(f"""Package: tokentill-desktop
Version: {VERSION}
Architecture: {ARCH}
Maintainer: Eric Van Johnson <89408+ericvanjohnson@users.noreply.github.com>
Depends: libc6 (>= 2.39), libgcc-s1, libvulkan1, libwayland-client0, libxcb1, libxcb-randr0, libxkbcommon0, libfreetype6, libharfbuzz0b, libfontconfig1, libdbus-1-3
Recommends: curl, xdg-utils
Description: TokenTill desktop dashboard for local AI spending
""")
    run("dpkg-deb", "--root-owner-group", "--build", root,
        OUT / f"TokenTill-Desktop-{VERSION}-linux-{ARCH}.deb")
    with tempfile.TemporaryDirectory() as home:
        proc = subprocess.Popen([app / "tokentill-gui"], env=profile(home))
        try:
            deadline = time.monotonic() + 20
            while proc.poll() is None and time.monotonic() < deadline:
                if any(Path(home).rglob("day.json")):
                    break
                time.sleep(0.1)
            else:
                raise RuntimeError("Desktop failed to open and scan under Xvfb")
        finally:
            proc.terminate()
            proc.wait(timeout=10)


def windows_app(root, licenses):
    shutil.copytree(licenses, root / "licenses")
    exe = root / "TokenTill-Desktop.exe"
    build("tokentill.gui.main", exe)
    run(os.environ.get("RCEDIT", "rcedit.exe"), exe, "--set-icon", "assets/tokentill.ico")
    # Keep Blood's CRT entry point but suppress the console window on launch.
    run("editbin", "/nologo", "/subsystem:windows", exe)
    headers = subprocess.check_output(["dumpbin", "/headers", exe], text=True)
    if "subsystem (Windows GUI)" not in headers:
        raise RuntimeError("Expected a windowed executable")
    shutil.make_archive(str(OUT / f"TokenTill-Desktop-{VERSION}-windows-amd64"), "zip", root)


def package(work):
    OUT.mkdir(parents=True, exist_ok=True)
    cli = work / "cli"
    licenses = cli / "licenses"
    notices(licenses)
    if OS == "Linux":
        (cli / "lib").mkdir()
        shutil.copyfile("/usr/local/lib/libwgpu_native.so", cli / "lib/libwgpu_native.so")
    exe = cli / ("tokentill.exe" if OS == "Windows" else "tokentill")
    build("tokentill.main", exe)
    suffix = "macOS-universal" if OS == "Darwin" else f"{OS.lower()}-{ARCH}"
    kind = "gztar" if OS == "Linux" else "zip"
    archive = shutil.make_archive(str(OUT / f"tokentill-cli-{VERSION}-{suffix}"), kind, cli)
    smoke_test(archive, work)
    desktop = {"Darwin": mac_app, "Linux": linux_app, "Windows": windows_app}
    desktop[OS](work / "desktop", licenses)


if __name__ == "__main__":
    if f'const VERSION: str = "{VERSION}"' not in Path("updates.blood").read_text():
        raise RuntimeError("Update VERSION in updates.blood to match package.blood")
    with tempfile.TemporaryDirectory() as tmp:
        package(Path(tmp).resolve())
