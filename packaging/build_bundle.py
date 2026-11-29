# Build the player's bundle: dist/nx2android/ with nx2android.exe (the app, and the Python the pipeline runs the engine's tools with), the committed
# nxnative/ tree beside it (the engine the port builds from), and the install guide. Zipped as dist/nx2android-<version>-<os>-<cpu>.zip (windows-x64, macos-arm64, linux-x64, linux-arm64; the Linux zip runs on glibc 2.39, Ubuntu 24.04, or later - a current Linux build machine, an older one needs an older system to stay that).
#   python packaging/build_bundle.py [--only <title ID> --name <name>]      (--only: a single-game edition: only that game's profile is in the bundle, an ONLY_GAME file makes the app
#                                          refuse any other title, and --name is the executable's and the folder's name, ievcr for INAZUMA ELEVEN: Victory Road, so ievcr.exe;
#                                          with PySide6 and PyInstaller installed: pip install -r requirements.txt pyinstaller, and on Windows PyInstaller's
#                                          bootloader compiled on this PC: python packaging/build_bootloader.py)
# The bundle holds no toolchain: the Setup tab downloads NDK r27c, the .NET SDK 10 and platform-tools from their makers, or the player installs them (packaging/INSTALL.md).
import argparse, hashlib, os, platform, re, shutil, subprocess, sys, tempfile, urllib.request, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Mesa's Turnip (MIT) as K11MCH1's Adreno Tools package, the build the Adreno 660 and 830 ports were tested with: pinned by its SHA-256
TURNIP = ('https://github.com/K11MCH1/AdrenoToolsDrivers/releases/download/v26.0.0-rc08/Turnip_v26.0.0_R8.zip', 'e634db0f929e2205e95511c769071817d0390180ec72c8e690bc76375e813715')
DIST, WORK = ROOT / 'dist', ROOT / 'build/pyinstaller'
PLATFORM = {'win32': 'windows', 'darwin': 'macos'}.get(sys.platform, 'linux') + '-' + ('arm64' if platform.machine().lower() in ('arm64', 'aarch64') else 'x64')


def tracked(prefix):
    return [p for p in subprocess.run(['git', '-C', str(ROOT), 'ls-files', '-z', prefix], capture_output=True, text=True, check=True).stdout.split('\0') if p]


def add_tools(dest):
    """tools/dotnet (the SDK the port builds with, from Microsoft) and tools/turnip (the driver the profile asks for on an Adreno 6xx): porter/toolchain.py finds both there"""
    home = Path(tempfile.mkdtemp(prefix='nx2a_tools_'))
    try:
        subprocess.run([sys.executable, '-m', 'porter', 'tools', '--download', '--only', 'dotnet', '--progress', 'lines'], cwd=ROOT, env=dict(os.environ, NX2A_HOME=str(home)), check=True)
        dest.mkdir(parents=True, exist_ok=True); shutil.move(str(home / 'toolchains/dotnet'), str(dest / 'dotnet'))
        url, sha = TURNIP; z = home / 'turnip.zip'
        with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'nx2android'}), timeout=120) as r, open(z, 'wb') as f: shutil.copyfileobj(r, f)
        if hashlib.sha256(z.read_bytes()).hexdigest() != sha: sys.exit(f'{url}: not the pinned file')
        (dest / 'turnip').mkdir(exist_ok=True)
        with zipfile.ZipFile(z) as zf: zf.extractall(dest / 'turnip')
        (dest / 'README.txt').write_text('dotnet/: the .NET SDK, from Microsoft (MIT license, https://github.com/dotnet/core/blob/main/license-information.md).\n'
            'turnip/: Mesa\'s Turnip Vulkan driver (MIT license), as packed by https://github.com/K11MCH1/AdrenoToolsDrivers.\n'
            'The Android NDK and platform-tools are not here: they are Google\'s, under their terms (https://developer.android.com/studio/terms), and the app downloads them from Google.\n', encoding='utf-8')
    finally: shutil.rmtree(home, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--only', metavar='TITLE_ID'); ap.add_argument('--name', default='nx2android'); ap.add_argument('--with-tools', action='store_true', help='put the .NET SDK (MIT) and Mesa\'s Turnip (MIT) in tools/; the NDK and platform-tools stay out (Google\'s terms): the app offers to download them'); a = ap.parse_args()
    if a.only and not re.fullmatch(r'[0-9A-Fa-f]{16}', a.only): sys.exit('--only: a 16-digit title ID')
    only = a.only.upper() if a.only else None
    if not re.fullmatch(r'[A-Za-z0-9_-]+', a.name): sys.exit('--name: letters, digits, _ and - only')
    APP = DIST / a.name
    os.environ['NX2A_EXE_NAME'] = a.name   # packaging/nx2android.spec
    if os.name == 'nt':   # the prebuilt launcher is flagged by Windows antivirus engines only
        sys.path.insert(0, str(ROOT / 'packaging'))
        import build_bootloader
        if not build_bootloader.is_local(): sys.exit('PyInstaller has its prebuilt bootloader, which antivirus engines flag: run python packaging/build_bootloader.py first')
    subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--distpath', str(DIST), '--workpath', str(WORK), str(ROOT / 'packaging/nx2android.spec')], check=True)
    files = tracked('nxnative')   # the committed engine and profiles only: no local builds, keys or game files
    if only:   # a single-game edition: no other game's profile (a profile folder is nxnative/dm/games/<title ID>/)
        if not (ROOT / f'nxnative/dm/games/{only}/android.tsv').is_file(): sys.exit(f'--only {only}: no Android profile in nxnative/dm/games')
        files = [f for f in files if (not re.match(r'nxnative/dm/games/[0-9A-F]{16}/', f) or f.startswith(f'nxnative/dm/games/{only}/')) and not f.startswith('nxnative/docs/images/')]   # (nor the pictures of the other games)
    for f in files:
        d = APP / f; d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / f, d)
    docs = (('packaging/INSTALL.md', 'INSTALL.md'), ('nxnative/LICENSE', 'LICENSE')) if only else (('packaging/INSTALL.md', 'INSTALL.md'), ('README.md', 'README.md'), ('docs/ARCHITECTURE.md', 'docs/ARCHITECTURE.md'), ('docs/DEVELOPMENT_GUIDE.md', 'docs/DEVELOPMENT_GUIDE.md'), ('nxnative/LICENSE', 'LICENSE'))
    for src, dst in docs:
        (APP / dst).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(ROOT / src, APP / dst)
    if a.with_tools: add_tools(APP / 'tools')
    if only: (APP / 'ONLY_GAME').write_text(only + '\n', encoding='utf-8')   # porter/paths.py locked_game
    else: shutil.copytree(ROOT / 'docs/images', APP / 'docs/images', dirs_exist_ok=True)   # the README's games table (other games' pictures stay out of a single-game edition)
    ver = subprocess.run(['git', '-C', str(ROOT), 'describe', '--always', '--dirty'], capture_output=True, text=True).stdout.strip() or 'dev'
    (APP / 'VERSION').write_text(ver + '\n', encoding='utf-8')   # which commit the bundle was built from
    z = DIST / f'{a.name}-{ver}-{PLATFORM}.zip'; z.unlink(missing_ok=True)
    if sys.platform == 'darwin': subprocess.run(['ditto', '-c', '-k', '--keepParent', str(APP), str(z)], check=True)   # keeps the Qt frameworks' symlinks, which zipfile copies as files
    else: shutil.make_archive(str(z.with_suffix('')), 'zip', DIST, a.name)
    print(f'{APP} ({len(files)} nxnative files)\n{z} ({z.stat().st_size / 2**20:.0f} MB)')


if __name__ == '__main__':
    main()
