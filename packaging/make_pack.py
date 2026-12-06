# Builds the friend pack: Desktop\OMD Map Builder Pack.zip (+ a copy in share\). One top folder:
#   OMD Map Builder Pack\
#     START HERE.html            the guide for people (maps, mods, install, remove)
#     Install.bat / Uninstall.bat
#     READ ME.txt
#     For your AI\               two AI guides + source (app, Map Maker, builder, base files, map generators, mod scripts)
#     Installer files\           what Install.bat puts in place (game files, the app, maps, Endless originals)
# The game part comes from tools\mapbuild\friendpack.py (the game as installed now); the app part as in
# make_friend_install.py. Docs come from tools\pack\. Log: notes\friend_pack.txt
import fnmatch, os, shutil, sys, time, zipfile
ROOT = os.path.join(os.path.expanduser("~"), "Documents", "Claud OMD")
T = os.path.join(ROOT, "tools")
sys.path.insert(0, os.path.join(T, "mapbuild"))
import friendpack as FP
GAME = r"C:\Program Files (x86)\Steam\steamapps\common\Orcs Must Die Deathtrap"
EXE = os.path.join(ROOT, "OMD Map Builder.exe")
DATA = os.path.join(os.environ.get("LOCALAPPDATA", ""), "OMD Map Builder")
MAPS = os.path.join(DATA, "maps")
PARKED = os.path.join(GAME, "OMDD", "JW_disabled_mods")
ENDLESS = os.path.join(T, "endless", "originals")
DOCS = os.path.join(T, "pack")
# maps that are gone from this app (renamed or deleted): the installer moves them out of the friend's maps folder too
RETIRED = {"Courtyard_Run", "New_VS_Map", "VS_Test", "dagens_VS", "Parking", "D_Day_Omaha"}
# the game's built maps and the asset index are NOT shipped: they hold whatever this PC built last. The installer
# clears old ones and the friend's own Build & install makes them from exactly the maps in his app.
NOT_SHIPPED = ("zz_JWMaps_P", "zz_JWMaps_Geo_P", "zz_JWRegistry_P")
# UE4SS's own sample/dev mods: none of ours use them (JWVersus makes its own cheat manager), so they stay out
UE4SS_SAMPLES = ("ActorDumperMod", "BPML_GenericFunctions", "BPModLoaderMod", "CheatManagerEnablerMod", "ConsoleCommandsMod",
                 "ConsoleEnablerMod", "LineTraceMod", "SplitScreenMod", "jsbLuaProfilerMod", "shared/jsbProfiler")
MODS_TXT = "; UE4SS mods. Our JW* mods are switched on by their enabled.txt.\r\n\r\n; Built-in keybinds, do not move up!\r\nKeybinds : 1\r\n"
GITHUB = "https://github.com/smygfet/omd-map-builder"
TOP = "OMD Map Builder Pack/"
INST = TOP + "Installer files/"
AI = TOP + "For your AI/"
OUTS = [os.path.join(os.path.expanduser("~"), "Desktop", "OMD Map Builder Pack.zip"), os.path.join(ROOT, "share", "OMD Map Builder Pack.zip")]
LOGF = open(os.path.join(ROOT, "notes", "friend_pack.txt"), "w", encoding="utf-8")
def log(m): LOGF.write(time.strftime("%H:%M:%S ") + str(m) + "\n"); LOGF.flush()

APP_PS1 = r'''
# ---------- OMD Map Builder (the app) ----------
$appDir = Join-Path $env:LOCALAPPDATA "Programs\OMD Map Builder"
New-Item -ItemType Directory -Force -Path $appDir | Out-Null
$exe = Join-Path $appDir "OMD Map Builder.exe"
Copy-Item (Join-Path $here "app\OMD Map Builder.exe") $exe -Force
$maps = Join-Path $env:LOCALAPPDATA "OMD Map Builder\maps"
New-Item -ItemType Directory -Force -Path $maps | Out-Null
# maps that were removed or renamed: out of the way (into maps\removed, nothing is deleted)
$old = Join-Path $maps "removed"; New-Item -ItemType Directory -Force -Path $old | Out-Null
$nr = 0
Get-Content (Join-Path $here "app\retired.txt") -ErrorAction SilentlyContinue | ForEach-Object {
  $f = Join-Path $maps ($_.Trim() + ".omdmap.json")
  if ($_.Trim() -and (Test-Path $f)) { Move-Item $f (Join-Path $old ($_.Trim() + "_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".omdmap.json")) -Force; $nr++ }
}
if ($nr) { Write-Host "  $nr old maps moved to maps\removed." -ForegroundColor DarkGray }
$nm = 0
Get-ChildItem (Join-Path $here "app\maps") -File -ErrorAction SilentlyContinue | ForEach-Object {
  $dst = Join-Path $maps $_.Name
  if (-not (Test-Path $dst)) { Copy-Item $_.FullName $dst; $nm++ }     # never overwrite maps already there
}
# Endless mode: the original wave scripts the app needs to change the last wave (it looks in Documents\Claud OMD\tools\endless)
$eo = Join-Path $env:USERPROFILE "Documents\Claud OMD\tools\endless\originals"
if (Test-Path (Join-Path $here "app\endless_originals")) {
  New-Item -ItemType Directory -Force -Path $eo | Out-Null
  Copy-Item (Join-Path $here "app\endless_originals\*") $eo -Force
}
$ws = New-Object -ComObject WScript.Shell
foreach ($lnk in @((Join-Path ([Environment]::GetFolderPath("Desktop")) "OMD Map Builder.lnk"),
                   (Join-Path ([Environment]::GetFolderPath("Programs")) "OMD Map Builder.lnk"))) {
  $s = $ws.CreateShortcut($lnk); $s.TargetPath = $exe; $s.WorkingDirectory = $appDir; $s.IconLocation = "$exe,0"; $s.Save()
}
Write-Host ""
Write-Host "  OMD Map Builder is installed ($nm new maps)." -ForegroundColor Green
Write-Host "  Now open it from the desktop and press Build & install:" -ForegroundColor Green
Write-Host "  that puts the maps (and the new traps' trap-book entries) into the game." -ForegroundColor Green
Write-Host ""
'''
APP_UNINSTALL = r'''
# ---------- OMD Map Builder (the app); your own maps in %LOCALAPPDATA%\OMD Map Builder are kept ----------
Remove-Item (Join-Path $env:LOCALAPPDATA "Programs\OMD Map Builder") -Recurse -Force -ErrorAction SilentlyContinue
foreach ($lnk in @((Join-Path ([Environment]::GetFolderPath("Desktop")) "OMD Map Builder.lnk"),
                   (Join-Path ([Environment]::GetFolderPath("Programs")) "OMD Map Builder.lnk"))) { Remove-Item $lnk -Force -ErrorAction SilentlyContinue }
Write-Host "OMD Map Builder removed (your maps are still in %LOCALAPPDATA%\OMD Map Builder\maps)." -ForegroundColor Green
'''
BANNER = r'''
Write-Host ""
Write-Host "   ===============================================" -ForegroundColor DarkCyan
Write-Host "        OMD Map Builder  -  installing" -ForegroundColor Cyan
Write-Host "   ===============================================" -ForegroundColor DarkCyan
Write-Host ""
'''
INSTALL_BAT = '@echo off\r\ntitle OMD Map Builder - install\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Installer files\\install.ps1"\r\npause\r\n'
UNINSTALL_BAT = '@echo off\r\ntitle OMD Map Builder - remove\r\npowershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Installer files\\uninstall.ps1"\r\npause\r\n'
README = """OMD Map Builder - custom maps, versus mode and new traps for Orcs Must Die! Deathtrap

Open "START HERE.html" (double-click it) for the full guide with pictures of the maps.

Quick start:
  1. Close the game.
  2. Double-click Install.bat.
  3. Open OMD Map Builder from the desktop and press Build & install.
  4. Start the game.

To remove everything: close the game and double-click Uninstall.bat.

Working with an AI assistant? Give it the folder "For your AI".

Source code and build steps: https://github.com/smygfet/omd-map-builder (MIT licence)

Credits: Orcs Must Die! Deathtrap is made by Robot Entertainment, and all credit for the game goes to them.
This is a fan-made mod, not affiliated with or endorsed by Robot Entertainment.
Uses UE4SS (github.com/UE4SS-RE/RE-UE4SS), retoc and repak by trumank, Recast, and NavKit by the Glacier modding team.
"""
SOURCE_TXT = """The full source code, with build steps, is on GitHub:
https://github.com/smygfet/omd-map-builder

This folder has the same scripts, so an AI assistant can read them offline. The helper programs (retoc, repak,
navbuild, navtool) and the base files taken from the game are not included here: BUILDING.md on GitHub says where
each one comes from.
"""
SKIP_DIRS = {"__pycache__", "pak", "pak_before_v7", "pak_before_icon", "pak_icon", "pak_v7", "regtmp", "disabled", "zen_in_v7", "originals"}
SRC_EXT = (".py", ".lua", ".md", ".txt", ".json", ".png", ".ico", ".html", ".cpp", ".z")   # no programs, no game files

try:
    if not os.path.exists(EXE): raise RuntimeError("no app exe at " + EXE)
    for f in ("START HERE.html", "AI guide - making maps.md", "AI guide - how it all works.md"):
        if not os.path.exists(os.path.join(DOCS, f)): raise RuntimeError("missing " + f + " in tools\\pack")
    tmp = os.path.join(ROOT, "share", "_friendpack_tmp.zip")
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    FP.make(GAME, tmp, log=log)
    out = OUTS[1] + ".tmp"; n = 0
    with zipfile.ZipFile(tmp) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        def add(path, arc):
            global n
            z.write(path, arc); n += 1
        # the installer part (the friend pack's game files and scripts, extended with the app)
        for it in zin.infolist():
            data = zin.read(it.filename)
            if it.filename in ("install.bat", "uninstall.bat", "READ ME.txt"): continue
            if any(os.path.basename(it.filename).startswith(p + ".") for p in NOT_SHIPPED): log("not shipped: " + it.filename); continue
            if any(it.filename.startswith("game/OMDD/Binaries/Win64/Mods/" + m + "/") for m in UE4SS_SAMPLES): continue
            if it.filename == "game/OMDD/Binaries/Win64/Mods/mods.txt": data = MODS_TXT.encode("utf-8")
            if it.filename == "install.ps1":
                s = data.decode("utf-8")
                s = s.replace('$ErrorActionPreference = "Stop"', '$ErrorActionPreference = "Stop"' + BANNER, 1)
                s = s.replace('Write-Host "Done. Start the game and join the host\'s game from the Steam invite." -ForegroundColor Green',
                              'Write-Host "  Game files installed." -ForegroundColor Green')
                data = (s + APP_PS1).encode("utf-8")
            elif it.filename == "uninstall.ps1":
                data = (data.decode("utf-8") + APP_UNINSTALL).encode("utf-8")
            zi = zipfile.ZipInfo(INST + it.filename, it.date_time); zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, data); n += 1
        if os.path.isdir(PARKED):
            for f in sorted(os.listdir(PARKED)):
                if f.startswith("zz_JW"): add(os.path.join(PARKED, f), INST + "game/OMDD/JW_disabled_mods/" + f); log("parked pak: " + f)
        add(EXE, INST + "app/OMD Map Builder.exe")
        for f in sorted(os.listdir(MAPS)):
            fp = os.path.join(MAPS, f)
            if os.path.isfile(fp) and f.endswith(".omdmap.json"): add(fp, INST + "app/maps/" + f); log("map: " + f)
        active = {f[:-len(".omdmap.json")] for f in os.listdir(MAPS) if f.endswith(".omdmap.json")}
        rem = os.path.join(MAPS, "removed")
        gone = set(RETIRED) | ({f[:-len(".omdmap.json")] for f in os.listdir(rem) if f.endswith(".omdmap.json")} if os.path.isdir(rem) else set())
        # every retired id, minus maps that are live, minus timestamped backups (Name_183218)
        gone = sorted(g for g in gone if g not in active and (g in RETIRED or not g.split("_")[-1].isdigit()))
        z.writestr(INST + "app/retired.txt", "\n".join(gone) + "\n"); log("retired: " + ", ".join(gone))
        for f in sorted(os.listdir(ENDLESS)):
            add(os.path.join(ENDLESS, f), INST + "app/endless_originals/" + f)
        # top level
        z.writestr(TOP + "Install.bat", INSTALL_BAT); z.writestr(TOP + "Uninstall.bat", UNINSTALL_BAT); z.writestr(TOP + "READ ME.txt", README)
        add(os.path.join(DOCS, "START HERE.html"), TOP + "START HERE.html")
        # for the AI: guides + source
        for f in ("AI guide - making maps.md", "AI guide - how it all works.md"): add(os.path.join(DOCS, f), AI + f)
        def tree(src, arc, exts=SRC_EXT):
            k = 0
            for dp, dn, fn in os.walk(src):
                dn[:] = [d for d in dn if d not in SKIP_DIRS]
                for f in fn:
                    if not f.lower().endswith(exts) or f.startswith("zz_JWRegistry") or ".orig." in f: continue
                    fp = os.path.join(dp, f)
                    add(fp, arc + os.path.relpath(fp, src).replace("\\", "/")); k += 1
            return k
        log("source exe_src: %d" % tree(os.path.join(T, "exe_src"), AI + "source/tools/exe_src/"))
        log("source mapbuild: %d" % tree(os.path.join(T, "mapbuild"), AI + "source/tools/mapbuild/"))
        z.writestr(AI + "source/Source code on GitHub.txt", SOURCE_TXT)
        log("source mapgen: %d" % tree(os.path.join(DOCS, "mapgen"), AI + "source/mapgen/"))
        for name, folder in (("guardian-archer", "trap"), ("trap-barricade", "trapbarricade"), ("giant-flip", "giantflip"), ("endless", "endless")):
            p = os.path.join(T, folder)
            if os.path.isdir(p): log("source mods/%s: %d" % (name, tree(p, AI + "source/mods/%s/" % name, (".py", ".lua", ".md", ".txt", ".png"))))
    os.remove(tmp)
    if os.path.exists(OUTS[1]): os.remove(OUTS[1])
    os.rename(out, OUTS[1])
    shutil.copyfile(OUTS[1], OUTS[0])
    log("DONE %d files, %.1f MB -> %s and %s" % (n, os.path.getsize(OUTS[1]) / 1e6, OUTS[0], OUTS[1]))
except Exception as e:
    import traceback; log("FAILED %r\n%s" % (e, traceback.format_exc()))
