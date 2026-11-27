# PolyAnalyzer 2.4.6

[中文](README.md)

v2.4.6: Fix missing boundary slices in Mw analysis. Ranges include the lower bound and exclude the upper bound.

PolyAnalyzer is a Tauri v2, React, and Python sidecar desktop application for polymer characterization data.

## Features

| Module | Input | Main outputs |
|--------|-------|--------------|
| GPC | `.rst` / `.xls` / `.xlsx` | Molecular-weight summary, chromatogram, and peak data |
| Mw | `.rst` / `.xls` / `.xlsx` | Molecular-weight distribution plots and interval statistics |
| DSC | `.txt` | Segmented data, segment plots, and cycle comparisons |
| IR | `.dpt` | Red individual spectra, optional peak-normalized overlay, and manifest |

v2.4.1 highlights:

- GPC/Mw accept instrument Excel exports (`.xls`/`.xlsx`), auto-detecting `LogM`/`MMD`/`Cumulative` column groups and the Results summary sheet for any number of samples; units match the `.rst` version
- Engine warmup banner: the plotting engine warms up in the background after launch, with a global notice that disappears when ready
- Built-in bilingual "Manual" window (opened from the Help panel, with a jumpable table of contents)

v2.4.2 fixes:

- GPC multi-file analysis: the summary CSV now covers every input file (previously only the last file's data was kept)
- Mw interval distribution table: the missing last interval is restored, and labels align with their percentages
- Mw Analysis Profiles: segment positions (segmentpos) are saved and restored when switching profiles
- Manual window: the language toggle now switches back and forth
- Corrupted Analysis Profiles are preserved and reported instead of silently overwriting the default profile; setting writes are now atomic
- Output cleanup now targets the same directories as the analyzers when the data directory is a symlink
- Fixed Mw stats-table values for multiple samples, unified the DSC palette with GPC, and standardized log-file naming

v2.4.4 fixes:

- The Windows desktop sidecar now uses UTF-8 for stdin, stdout, and stderr, preventing `invalid utf-8 sequence` errors from Chinese paths, filenames, warmup notifications, or logs
- The packaged `poly` CLI now emits UTF-8 through redirected Windows pipes, keeping Chinese JSON, progress, and error output reliably machine-readable

v2.4.5 fixes:

- Mw exports preserve dots in sample names, preventing `sample.1` and `sample.2` from collapsing into the same filename
- Duplicate names across inputs, sanitized-name collisions, and case or Unicode differences receive unique suffixes within one analysis; repeating the same input order updates the same outputs
- Added seven regression tests using real figure exports and updated the bilingual CLI and built-in manual

The React frontend communicates with the Python sidecar over stdin/stdout JSON-RPC. Progress notifications include an analyzer and request ID so tab activity remains isolated.

## Quick Start

### Requirements

- Node.js 20+
- pnpm 9+
- Stable Rust toolchain
- Python 3.11+
- [Tauri v2 system prerequisites](https://v2.tauri.app/start/prerequisites/) for the host platform

### Run from source

```bash
git clone https://github.com/FrankLaurance/PolyAnalyzer.git
cd PolyAnalyzer

python3 -m venv .venv
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

python -m pip install -r python/requirements.txt
python -m pip install -r python/requirements-build.txt
pnpm install

python python/build_sidecar.py
pnpm tauri dev
```

`python/build_sidecar.py` creates the platform-specific `polyanalyzer-engine` and `poly` sidecars required by Tauri. Build the sidecars before starting or packaging the desktop app.

## Validation

```bash
python -m unittest discover -s python/tests -p "test_*.py"
pnpm test
pnpm build
python python/build_sidecar.py
python python/smoke_binaries.py
cargo check --manifest-path src-tauri/Cargo.toml
cargo test --manifest-path src-tauri/Cargo.toml
```

## Packaging

```bash
python python/build_sidecar.py
pnpm tauri build
```

`bundle.targets` is set to `all`, producing formats supported by the current host: MSI/NSIS on Windows, deb/AppImage on Linux, and app/dmg on macOS.

## Version Synchronization

```bash
./release.sh 2.4.6
```

The script synchronizes version fields only. It does not create a commit, Git tag, or GitHub Release. It updates:

- `package.json`
- `src-tauri/tauri.conf.json`
- `src-tauri/Cargo.toml`
- `src-tauri/Cargo.lock`
- `python/analyzer/base.py`

For tag builds, GitHub Actions removes the leading `v` from `vX.Y.Z` and runs this script before tests and packaging.

## Command Line

Use the Python CLI directly from a source checkout:

```bash
python python/cli.py --help
```

The CLI covers GPC, Mw, DSC, and IR. See [CLI_USAGE_EN.md](CLI_USAGE_EN.md) or [CLI_USAGE.md](CLI_USAGE.md) for the complete command reference.

The desktop app and CLI share Analysis Profiles under `setting/profiles/{mw,dsc,ir}/`. Legacy defaults migrate automatically; the desktop keeps a localStorage cache and synchronizes named profiles after connecting to the sidecar.

## Output Locations

- GPC: `GPC_output/` next to the selected data directory
- Mw: `Mw_output/` next to the selected data directory
- DSC: `DSC_Cycle/` and `DSC_Pic/` next to the selected data directory
- IR: `IR_output/` under the writable application data root

In development, the writable data root is the repository. Packaged applications use the operating system's PolyAnalyzer user-data directory.

## Project Layout

```text
src/                    React frontend
src-tauri/              Tauri/Rust application and capabilities
python/                 JSON-RPC sidecar, analyzers, and CLI
python/tests/           Python unittest suite
.github/workflows/      Multi-platform build and release workflow
release.sh              Version synchronization script
```

See the in-app "Manual" window (source: [public/manual.html](public/manual.html)) for user instructions and [DEV_TOOLS.md](DEV_TOOLS.md) for development setup.

## License

[MIT](LICENSE)
