# PolyAnalyzer CLI Usage

`poly` is the PolyAnalyzer batch CLI for scripted GPC, Mw, DSC, and IR analysis. It generates files and terminal output only; it does not open the desktop UI or preview images.

Rule: every desktop setting that matters for batch analysis should have a CLI argument. Saved Mw/DSC/IR Analysis Profiles under `setting/` can be loaded with `--setting`; explicit CLI arguments override the profile.

## Installation And Invocation

### Source Checkout

```bash
cd PolyAnalyzer
pip install -r python/requirements.txt
python3 python/cli.py --help
```

In source checkouts, replace `poly` in the examples with:

```bash
python3 python/cli.py
```

### Installed App Bundle

The CLI is bundled with the Tauri desktop installers, but it is not registered in the global `PATH`. Run it from the install directory or app resource directory:

| Platform | Typical path |
|----------|--------------|
| Windows | `C:\Program Files\PolyAnalyzer\poly.exe` or `poly.exe` under the user-selected install directory |
| macOS | `/Applications/PolyAnalyzer.app/Contents/MacOS/poly` |
| Linux deb | `/usr/lib/polyanalyzer/poly` or the package resource directory |
| Linux AppImage | `squashfs-root/usr/lib/polyanalyzer/poly` after extraction, or the runtime resource path inside the AppImage |

macOS example:

```bash
"/Applications/PolyAnalyzer.app/Contents/MacOS/poly" --help
```

## Common Output Options

Every business subcommand supports:

```bash
--json    # write machine-readable JSON to stdout; progress goes to stderr
--quiet   # suppress progress output
```

stdout and stderr use UTF-8 on every platform, including redirected pipes.

Exit codes:

| Code | Meaning |
|------|---------|
| `0` | Success |
| `1` | Analysis failed or output already exists |
| `2` | Invalid arguments |

## GPC Analysis

The input directory must contain `.rst` or `.xls`/`.xlsx` (GPC instrument Excel exports) files. Output is written to `GPC_output/` next to the data directory.

Excel exports are auto-detected: `LogM` columns paired with `MMD` (dw/dlogM) and `Cumulative` value columns are grouped by sample name — any number of samples/columns is supported. The Results summary sheet (Mw, Mn, Mz, Mz1, Mv, Mp, Mw/Mn) feeds the CSV summary. The GPC overlay plots logMW–dw/dlogM curves using the same units as the `.rst` version.

```bash
poly gpc --datadir ./datapath --output-name 20260328
```

Common usage:

```bash
poly gpc \
  --datadir ./datapath \
  --output-name batch-001 \
  --file HR-D901B.rst 20260709-GPC-PP样品.xls \
  --overwrite
```

Options:

| Option | Description |
|--------|-------------|
| `--file NAME ...` | Process only selected `.rst`/`.xls`/`.xlsx` files; repeatable |
| `--overwrite` | Replace existing output with the same name |
| `--no-csv` | Do not write the GPC CSV summary |
| `--no-image` | Do not write the PNG image |
| `--no-xlsx` | Do not write the XLSX peak data |

Output files:

- `GPC_output/{output-name}.csv`
- `GPC_output/{output-name}.png`
- `GPC_output/{output-name}.xlsx` (Excel input: one sheet per sample with LogM / MMD columns)

## Mw Analysis

The input directory must contain `.rst` or `.xls`/`.xlsx` files. Output is written to `Mw_output/` next to the data directory.

For Excel exports, each sample gets its own Mw distribution figure, saved as PNG named after the sample. The x-axis is molecular weight (10^LogM, log scale); the normalized curve and segment percentages use the same algorithm as the `.rst` version, and the stats table reads Mn/Mw/PDI from the Results summary sheet.

Dots in sample names are preserved: `sample.1` exports as `sample.1.png`. Within one analysis, names that collide across files, after invalid-character replacement, or through case or Unicode normalization receive `__2`, `__3`, and subsequent suffixes in processing order. This rule is shared by `.rst` and Excel inputs. Repeating the same input order updates the same outputs rather than accumulating suffixes.

```bash
poly mw --datadir ./datapath
```

Select files, segments, and styling:

```bash
poly mw \
  --datadir ./datapath \
  --file HR-D901B.rst \
  --segments 0,5000,10000,50000,100000,500000,1000000 \
  --bar-color '#002FA7' \
  --mw-color '#FF6A07' \
  --line-width 1.2
```

Define segments by continuous ranges:

```bash
poly mw \
  --datadir ./datapath \
  --ranges 0-5000,5000-10000,10000-50000,50000-100000
```

Load defaults from a setting file, then override selected values from the command line:

```bash
poly mw \
  --datadir ./datapath \
  --setting publication.json \
  --ranges 0-10000,10000-50000,50000-500000 \
  --no-table
```

Plot options:

| Option | Description |
|--------|-------------|
| `--setting NAME` | Load an Mw setting file from `setting/`; CLI arguments override it |
| `--segments 0,5000,...` | Increasing molecular-weight segment positions |
| `--ranges 0-5000,5000-10000` | Define continuous ranges; equivalent to boundaries `0,5000,10000` |
| `--no-image` | Do not write PNG images |
| `--draw-bar` / `--no-bar` | Draw or hide bars |
| `--draw-mw-curve` / `--no-mw-curve` | Draw or hide the Mw curve |
| `--draw-table` / `--no-table` | Draw or hide the data table |
| `--bar-color COLOR` | Bar color |
| `--mw-color COLOR` | Mw curve color |
| `--bar-width N` | Bar width multiplier |
| `--line-width N` | Curve line width |
| `--axis-width N` | Axis line width |
| `--title-font-size N` | Title font size |
| `--axis-font-size N` | Axis label font size |
| `--transparent-background` | Transparent background, default |
| `--opaque-background` | Opaque background |

Output files:

- `Mw_output/{sample-name}.png`

## DSC Analysis

The input directory must contain `.txt` files. Output is written to `DSC_Cycle/` and `DSC_Pic/` next to the data directory.

```bash
poly dsc --datadir ./datapath
```

Peak orientation and centering:

```bash
poly dsc \
  --datadir ./datapath \
  --setting defaultDSCSetting.ini \
  --peaks-upward \
  --center-peak \
  --left-length 1.9 \
  --right-length 1.9
```

Options:

| Option | Description |
|--------|-------------|
| `--setting NAME` | Load a DSC setting file from `setting/`; CLI arguments override it |
| `--peaks-upward` | Orient peaks upward |
| `--center-peak` | Center plots around detected peaks |
| `--left-length N` | Left trim length for each cycle |
| `--right-length N` | Right trim length for each cycle |
| `--no-segment-data` | Do not save segment CSV files |
| `--no-segment-plots` | Do not draw per-cycle images |
| `--no-cycle` | Do not draw cycle overlay plots |
| `--no-cycle-image` | Do not save cycle overlay images |
| `--curve-color COLOR` | Curve color |
| `--line-width N` | Curve line width |
| `--axis-width N` | Axis line width |
| `--title-font-size N` | Title font size |
| `--axis-font-size N` | Axis label font size |

Output files:

- `DSC_Cycle/Cycle*/{sample-name}.csv`
- `DSC_Cycle/Cycle*/result.png`
- `DSC_Pic/{sample-name}/Cycle *.png`

## IR Analysis

The input directory must contain `.dpt` files. Output is committed to `IR_output/` under PolyAnalyzer's writable data root.

```bash
poly ir --datadir ../IR
```

Select files and normalization options:

```bash
poly ir \
  --datadir ../IR \
  --file 26-17.dpt 26-9.dpt \
  --setting defaultIRSetting.ini \
  --normalization-peak 1450 \
  --curve-color '#D62728'
```

Common options:

| Option | Meaning |
|--------|---------|
| `--file NAME ...` | Process only selected `.dpt` files; repeatable |
| `--setting NAME` | Load an IR Analysis Profile |
| `--overlay` / `--no-overlay` | Enable or disable the overlay plot |
| `--normalize-overlay` / `--no-normalize-overlay` | Enable or disable peak normalization |
| `--normalization-peak N` | Peak position from 400 to 4000 cm⁻¹ |
| `--curve-color COLOR` | Individual plot and first overlay curve color |

Outputs:

- `IR_output/individual/{sample}.png`
- `IR_output/dpt_overlay.png` when overlays are enabled
- `IR_output/manifest.json`

## Clean Output Directories

`clean` removes the known GPC, Mw, and DSC output directories next to `--datadir`, plus `IR_output/` under PolyAnalyzer's writable data root. It requires explicit `--yes` confirmation.

```bash
poly clean --datadir ./datapath --yes
```

## Settings Management

Analysis Profiles are stored by analyzer under `setting/profiles/{mw,dsc,ir}/` in the source checkout or install data directory.

```bash
poly settings list --type mw
poly settings show --type mw --name defaultSetting.ini
poly settings show --type dsc --name defaultDSCSetting.ini --json
```

Save a setting:

```bash
poly settings save \
  --type mw \
  --name publication.json \
  --set bar_color='"#002FA7"' \
  --set line_width=1.2 \
  --set draw_table=true
```

Save from a JSON file:

```bash
poly settings save --type dsc --name dsc-blue.json --from-json ./dsc-blue.json
```

Delete a setting:

```bash
poly settings delete --type mw --name publication.json
```

## JSON Output Example

```bash
poly mw --datadir ./datapath --file HR-D901B.rst --json --quiet
```

Output:

```json
{
  "success": true,
  "message": "Mw analysis complete",
  "output_dir": "/path/to/Mw_output",
  "files": ["HR-D901B.rst"]
}
```

## FAQ

**Why does `poly` not work from any terminal after installation?**  
This version does not register a global `PATH` entry. Use the full path to the bundled CLI.

**What if output already exists?**  
Use `--overwrite` for GPC outputs with the same name. Mw updates existing figures under the naming rule above, while keeping samples within the same analysis separate. DSC overwrites files by sample name.

**Does the CLI open the graphical app?**  
No. It processes data, writes files, and prints result paths.
