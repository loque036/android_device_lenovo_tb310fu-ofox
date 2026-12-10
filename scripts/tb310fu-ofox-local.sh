#!/bin/bash
# tb310fu OrangeFox: apply all numbered fixes to /src (run inside the build container)
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix001.py || echo "!!! PATCH FAILED: (001)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix002.py || echo "!!! PATCH FAILED: (002)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix003.py || echo "!!! PATCH FAILED: (003)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix004.py || echo "!!! PATCH FAILED: (004)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix005.py || echo "!!! PATCH FAILED: (005)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix006.py || echo "!!! PATCH FAILED: (006)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix007.py || echo "!!! PATCH FAILED: (007)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix008.py || echo "!!! PATCH FAILED: (008)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix010.py || echo "!!! PATCH FAILED: (010)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix011.py || echo "!!! PATCH FAILED: (011)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix012.py || echo "!!! PATCH FAILED: (012)"
PYTHONDONTWRITEBYTECODE=1 python3 /jobs/tb310fu/overlay/fix013.py || echo "!!! PATCH FAILED: (013)"
