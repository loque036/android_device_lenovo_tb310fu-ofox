#!/usr/bin/env python3
# fix018: make the decryption build fit without UPX on anything that boots
#
# Exact error (run10, fix017 without UPX): "error: +/src/out/target/product/tb310fu/boot.img too large
# (34891776 > 33484800)", 1,406,976 bytes over. Simulated on the run10 ramdisk (pigz -11, same
# mkbootfs): the steps below leave 172 KB free. Chosen by the user (2026-12-10, option A).
#  1. English only: the 27 other translations in gui/theme/common/languages are copied whatever
#     TW_EXTRA_LANGUAGES says (gui/libguitwrp_defaults.go copyTheme), about 520 KB gz.
#  2. Roboto instead of InterDisplay for the theme, splash and about page; the two InterDisplay
#     fonts (about 820 KB, both default fonts) are removed and dropped from the font list.
#  3. system/bin/snapuserd in the tree is byte-identical to first_stage_ramdisk/system/bin/snapuserd
#     (856 KB, 418 KB gz). Recovery's copy becomes a symlink to the first-stage copy, which stays a
#     real file because normal Android boot runs it from the first-stage ramdisk root.
#  4. TW_EXCLUDE_BASH := true: OrangeFox already deletes bash (fix006), but TWRP still copied its
#     libncurses, which nothing links now (149 KB gz).
#  5. UPX only for three large tools: update_engine_sideload, magiskboot, fastbootd (OrangeFox's
#     packer, limited by an allowlist; about 180 KB). init, recovery, adbd, the linker and every
#     service stay unpacked, so a UPX problem can only break that one tool, never booting.
import os, sys, glob

TAG = "(018)"
D = "/src/device/lenovo/tb310fu"
BC = os.path.join(D, "BoardConfig.mk")
VS = os.path.join(D, "vendorsetup.sh")
ROOT = os.path.join(D, "recovery/root")
GUI = "/src/bootable/recovery/gui/theme"
FOXSH = "/src/vendor/recovery/OrangeFox_vendor.sh"
UPX_ONLY = "update_engine_sideload magiskboot fastbootd"


def fail(msg):
    print(f"!!! PATCH FAILED: {TAG} {msg}")
    sys.exit(1)


changed = []
for p in (BC, VS, FOXSH, GUI):
    if not os.path.exists(p):
        fail(f"{p} missing")

# 1. languages
langs = glob.glob(os.path.join(GUI, "common/languages/*.xml"))
if not os.path.isfile(os.path.join(GUI, "common/languages/en.xml")):
    fail("en.xml missing")
extra = [l for l in langs if os.path.basename(l) != "en.xml"]
for l in extra:
    os.remove(l)
if extra:
    changed.append(f"removed {len(extra)} translations")

# 2. fonts
for rel, pairs in (
        ("portrait_hdpi/splash.xml", [("InterDisplay-Medium.ttf", "Roboto-Medium.ttf"), ("InterDisplay-Regular.ttf", "Roboto-Regular.ttf")]),
        ("portrait_hdpi/resources/images.xml", [("InterDisplay-Medium.ttf", "Roboto-Medium.ttf"), ("InterDisplay-Regular.ttf", "Roboto-Regular.ttf")]),
        ("portrait_hdpi/themes/font.xml", [('value="InterDisplay"', 'value="Roboto"')])):
    p = os.path.join(GUI, rel)
    s = open(p).read()
    n = s
    for a, b in pairs:
        n = n.replace(a, b)
    if n != s:
        open(p, "w").write(n)
        changed.append(rel)
# fix024: the "Inter Display" list items must stay. OrangeFox's size reduction deletes every
# font3..font9 line plus the 2 lines after it in customization.xml; for font7 those 2 lines are the
# data line and this list item. Without the item, it deleted the closing </listbox> instead, the XML
# broke, and the font sub-pages (and their back actions) were never loaded (run16 user report).
# Earlier fix018 versions removed the item, so put it back where it is missing.
cust = os.path.join(GUI, "portrait_hdpi/pages/customization.xml")
s = open(cust).read()
for var in ("theme_font_tmp", "theme_sec_font_tmp"):
    bad = ('<font resource="font7" spacing="%fileselector_spacing%" color="%text%" />\n'
           '\t\t\t\t<data name="' + var + '"/>\n\t\t\t</listbox>')
    good = bad.replace('/>\n\t\t\t</listbox>', '/>\n\t\t\t\t<listitem name="Inter Display">InterDisplay</listitem>\n\t\t\t</listbox>')
    if bad in s:
        s = s.replace(bad, good)
        changed.append("font list restored (" + var + ")")
open(cust, "w").write(s)
for f in glob.glob(os.path.join(GUI, "common/fonts/InterDisplay-*.ttf")):
    os.remove(f)
    changed.append("rm " + os.path.basename(f))
left = [l for l in open(os.path.join(GUI, "portrait_hdpi/resources/images.xml")).read().split("\n") if "InterDisplay" in l]
left += [p for p in glob.glob(os.path.join(GUI, "**/*.xml"), recursive=True)
         if "InterDisplay" in open(p, errors="ignore").read().replace('<listitem name="Inter Display">InterDisplay</listitem>', "")]  # fix024: list items stay (OrangeFox deletes them with the font7 lines)
if left:
    fail(f"InterDisplay still referenced: {left[:3]}")

# 3. snapuserd
first = os.path.join(ROOT, "first_stage_ramdisk/system/bin/snapuserd")
rec = os.path.join(ROOT, "system/bin/snapuserd")
TARGET = "/first_stage_ramdisk/system/bin/snapuserd"
if not os.path.isfile(first):
    fail("first_stage_ramdisk/system/bin/snapuserd missing")
if os.path.islink(rec):
    if os.readlink(rec) != TARGET:
        fail(f"unexpected snapuserd link {os.readlink(rec)}")
else:
    if not os.path.isfile(rec) or open(rec, "rb").read() != open(first, "rb").read():
        fail("recovery snapuserd is not identical to the first-stage one; not linking")
    os.remove(rec)
    os.symlink(TARGET, rec)
    changed.append("snapuserd symlink")

# 4. TW_EXCLUDE_BASH
bc = open(BC).read()
if "TW_EXCLUDE_BASH := true" not in bc:
    with open(BC, "a") as f:
        f.write("\n# fix018: bash is removed by OrangeFox anyway; this also drops its unused libncurses\nTW_EXCLUDE_BASH := true\n")
    changed.append("TW_EXCLUDE_BASH")

# 5. UPX allowlist
OLD = "\t\t\tfor i in $bins\n\t\t\tdo\n"
NEW = OLD + ("\t\t\t\t# fix018 (tb310fu): only pack the tools in TB310FU_UPX_ONLY, never init/recovery/adbd\n"
             "\t\t\t\tif [ -n \"$TB310FU_UPX_ONLY\" ] && ! echo \" $TB310FU_UPX_ONLY \" | grep -q \" $i \"; then continue; fi\n")
fs = open(FOXSH).read()
if "fix018 (tb310fu)" not in fs:
    if fs.count(OLD) != 1:
        fail(f"compress_some_executables loop not found as expected ({fs.count(OLD)})")
    open(FOXSH, "w").write(fs.replace(OLD, NEW))
    changed.append("UPX allowlist")
VS_BODY = ("# fix018: UPX only for three large tools (overrides fix017's 0)\n"
           "export FOX_COMPRESS_EXECUTABLES=\"/sbin /system/bin\"\n"
           f"export TB310FU_UPX_ONLY=\"{UPX_ONLY}\"\n")
vs = open(VS).read()
if VS_BODY not in vs:
    with open(VS, "a") as f:
        f.write("\n" + VS_BODY)
    changed.append("vendorsetup UPX vars")

print(f"{TAG}: " + (", ".join(changed) if changed else "already"))
