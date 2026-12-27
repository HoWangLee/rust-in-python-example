#!/usr/bin/env python3
"""One-run smoke test for the rust_demo Windows wheel.

Usage (in PowerShell, from the folder containing the .whl):

    py check_windows_wheel.py

It checks that this Python can use the wheel (Windows, 64-bit,
CPython 3.8+), installs the wheel into this Python, then verifies
sum_squares and benchmarks Rust against a pure-Python loop.

If anything fails, it prints a short report you can paste back
to Muse exactly as-is.
"""

import glob
import os
import platform
import struct
import subprocess
import sys

EXPECTED = 338350  # sum_squares(100)

INNER_TEST = r"""
import time
from rust_demo import sum_squares

assert sum_squares(0) == 0
assert sum_squares(10) == 385
result = sum_squares(100)
assert result == 338350, result
print(f"sum_squares(100) = {result}  OK")

n = 2_000_000
start = time.perf_counter()
rust_total = sum_squares(n)
rust_time = time.perf_counter() - start

start = time.perf_counter()
python_total = sum(i * i for i in range(1, n + 1))
python_time = time.perf_counter() - start

assert rust_total == python_total
print(f"n={n:,}: Rust {rust_time:.3f}s vs Python {python_time:.3f}s "
      f"({python_time / max(rust_time, 1e-9):.0f}x faster)")
"""


def report_and_exit(problem, hint):
    print("\n--- paste this back to Muse ---")
    print(f"Problem: {problem}")
    print(f"Python: {sys.version.split()[0]} ({platform.architecture()[0]}, "
          f"{platform.machine()}) at {sys.executable}")
    print(f"Platform: {platform.platform()}")
    print("--- end of report ---")
    print(f"\nLikely cause: {hint}")
    sys.exit(1)


def main():
    print(f"Python {sys.version.split()[0]} "
          f"({platform.architecture()[0]}, {platform.machine()})")
    print(f"Executable: {sys.executable}\n")

    if sys.platform != "win32":
        report_and_exit(
            f"this is not Windows (sys.platform={sys.platform!r})",
            "run this with your Windows Python, e.g. `py check_windows_wheel.py`.",
        )
    if struct.calcsize("P") * 8 != 64:
        report_and_exit(
            "this Python is 32-bit",
            "the wheel is win_amd64; install 64-bit CPython from python.org "
            "and re-run with `py -3-64 check_windows_wheel.py`.",
        )
    if platform.machine().upper() not in ("AMD64", "X86_64"):
        report_and_exit(
            f"unexpected CPU architecture: {platform.machine()}",
            "this wheel targets x86-64 Windows; ARM64 Windows needs its own "
            "win_arm64 wheel, which Muse can build.",
        )
    if sys.version_info < (3, 8):
        report_and_exit(
            "Python is older than 3.8",
            "the abi3 wheel needs CPython 3.8 or newer.",
        )

    if len(sys.argv) > 1:
        wheel = sys.argv[1]
    else:
        here = os.path.dirname(os.path.abspath(__file__))
        candidates = sorted(
            glob.glob(os.path.join(here, "rust_demo-*-win_amd64.whl"))
            + glob.glob("rust_demo-*-win_amd64.whl")
        )
        if not candidates:
            report_and_exit(
                "no rust_demo-*-win_amd64.whl found next to this script",
                "put check_windows_wheel.py in the same folder as the "
                "Windows wheel, or pass the wheel path as an argument.",
            )
        wheel = candidates[-1]

    print(f"Installing {os.path.basename(wheel)} ...")
    install = subprocess.run(
        [sys.executable, "-m", "pip", "install", "--force-reinstall", wheel],
        capture_output=True, text=True,
    )
    if install.returncode != 0:
        print(install.stdout[-2000:])
        print(install.stderr[-2000:])
        report_and_exit(
            "pip install failed (output above)",
            "'not a supported wheel on this platform' usually means a "
            "32-bit or ARM64 Python; a permissions error usually means "
            "using a venv (`py -m venv .venv`) will fix it.",
        )

    print("Importing and testing in a fresh interpreter ...\n")
    test = subprocess.run(
        [sys.executable, "-c", INNER_TEST],
        capture_output=True, text=True,
    )
    print(test.stdout, end="")
    if test.returncode != 0:
        print(test.stderr[-2000:])
        report_and_exit(
            "import/test failed (output above)",
            "'DLL load failed' would point at the cross-built .pyd itself; "
            "that is Muse's bug to fix, not your setup.",
        )

    print("\nAll good: the Windows wheel installs, imports, and computes "
          "correctly on this machine.")


if __name__ == "__main__":
    main()
