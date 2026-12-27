# Rust inside Python (wheel) — example

Python is the host. Rust is compiled with PyO3 and packaged by maturin
into a `.whl` containing a native extension module
(`rust_demo/_rust_demo.abi3.so` on Linux).

## Layout

- `src/lib.rs` — the Rust code exposed to Python (`sum_squares`)
- `python/rust_demo/__init__.py` — the Python-facing API
- `Cargo.toml` — Rust crate; `abi3-py38` targets CPython's stable ABI,
  so one wheel works on CPython 3.8+ for a given OS/architecture
- `pyproject.toml` — maturin build configuration
- `tests/` — Python tests against the installed wheel

## Build

```bash
python -m venv .venv
source .venv/bin/activate
pip install maturin
maturin develop --release   # build + install into the venv
python -c "from rust_demo import sum_squares; print(sum_squares(100))"
```

To produce a distributable wheel instead:

```bash
maturin build --release --out dist
pip install dist/*.whl
```

## Windows

The wheel must be built for Windows — a Linux wheel will not install
there. The resulting file is tagged `win_amd64` and contains
`rust_demo/_rust_demo.abi3.pyd` instead of a `.so`. Thanks to `abi3`,
that one wheel works on CPython 3.8+ (64-bit) on Windows.

**Native build on Windows** (the standard route for releases; also
what CI does on a `windows-latest` runner):

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install maturin
maturin build --release --out dist
pip install dist\rust_demo-0.1.0-cp38-abi3-win_amd64.whl
python -c "from rust_demo import sum_squares; print(sum_squares(100))"
```

This uses the MSVC Rust toolchain (`x86_64-pc-windows-msvc`, the
rustup default on Windows) and needs the Visual Studio C++ build
tools installed.

**Cross-build from Linux** (MinGW-w64 target; the
`generate-import-lib` PyO3 feature in `Cargo.toml` synthesizes the
`python3.dll` import library, so no Windows Python install is needed):

```bash
rustup target add x86_64-pc-windows-gnu
# plus a MinGW-w64 toolchain, e.g. on Debian/Ubuntu:
#   sudo apt install gcc-mingw-w64-x86-64
maturin build --release --target x86_64-pc-windows-gnu --out dist-win
```

Note: don't add `--zig` for this project — maturin's zig +
windows-gnu workaround generates a `.def` file using the full dotted
module name (`PyInit_rust_demo._rust_demo`), which fails to link for
mixed-layout projects like this one.

## The catches, concretely

- **Platform-specific wheels.** `abi3` removes the Python-version axis,
  but you still need a separate wheel per OS + CPU architecture
  (e.g. Linux x86_64, macOS arm64, Windows x86_64). For Linux
  distribution, build `manylinux` wheels in CI (e.g. with
  `PyO3/maturin-action`) rather than shipping a wheel built on one
  machine's glibc.
- **FFI overhead.** Keep calls coarse-grained: one Python call that
  hands Rust a whole batch of work. Chatty per-item calls can erase
  the speedup.
- **GIL.** Rust code holds Python's GIL unless it releases it
  (`py.allow_threads(...)` here). Only release it around work that
  doesn't touch Python objects.
- **Errors, not panics.** Return `PyResult` and map failures to Python
  exceptions; a Rust panic crossing the FFI boundary can abort the
  interpreter.
- **Async mismatch.** Tokio and `asyncio` don't share an event loop;
  bridging them needs extra machinery, so keep the boundary
  synchronous unless you really need otherwise.
