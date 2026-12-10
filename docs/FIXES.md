# Fixes

Applied in order by `scripts/tb310fu-ofox-local.sh` on top of the OrangeFox `fox_12.1` tree. Each
script is idempotent and explains in its header what was wrong and why the change fixes it.

| Fix | What | Why (what went wrong) | First build |
|---|---|---|---|
| [001](../overlay/fix001.py) | Import killzsh/twrp_tb310fu (`d5efdc8`) as `device/lenovo/tb310fu`, codename `m9` → `tb310fu` | fox_12.1 has no TB310FU tree: `lunch twrp_tb310fu-eng` → "Cannot locate config makefile" | run01 |
| [002](../overlay/fix002.py) | Kernel and dtb from stock S000909 `boot.img` | The tree's kernel is from S000906; with recovery-as-boot it also boots Android, so it should match the S000909 vendor | run01 |
