# holley-7in-dash-layouts

Custom screen layouts for the Holley 7" Digital Dash (800 x 480), plus the small scripts used to
build them and pack them into a restore file the dash can load.

## What's here

- `layouts/one_screen/`: one cyan street screen (RPM bar, MPH, RPM, gear, boost, AFR, battery,
  coolant, oil pressure, E85 %, fan and fuel pump 2 lamps, MAT).
- `layouts/two_screen/`: the cyan screen plus a second screen on `Layout4.jpg`, one of the
  backgrounds built into the dash (not included here; `pack_restore.py` keeps it from your backup).
- `layouts/three_screen/`: the two screens above plus a third that expects `OriginalBlack.jpg`,
  which is the dash's built-in `Layout4.jpg` with its background painted black. It's Holley's
  artwork, so it isn't included: make your own copy from your backup's `Layout4.jpg` in any image
  editor and put it in the folder before running `pack_restore.py`, or change that screen's
  background in `Digital_Dash.conf` to `Layout4.jpg`.
- `pack_restore.py`: puts a layout folder into a copy of your own dash backup.
- `build_cyan.py`: rebuilds the one-screen layout from code (background image and conf).

Each folder holds a `Digital_Dash.conf` and its background image(s). The conf files have no
`[Sensors]` block, so your dash keeps its own sensor calibration.

## Load a layout

1. **Back up your own dash first** with the dash's own backup option, and keep that file safe.
   It is how you get back to where you started.
2. Make a restore file from your backup and a layout folder:

   ```
   python pack_restore.py my_dash_backup.tgz layouts/one_screen my_new_layout.tgz
   ```

   It copies everything from your backup, swaps in the layout's `Digital_Dash.conf`, adds the
   layout's `.jpg` files and checks the result.
3. Restore `my_new_layout.tgz` on the dash with its restore option.

Channel numbers and thresholds are set for one car's sensors (for example coolant warning at
215 F and red at 225 F). Check them against your own setup in the dash's editor.

## Rebuild the cyan screen

```
python -m pip install pillow
python build_cyan.py my_dash_backup.tgz out --font path/to/Inter-Bold.otf
```

Fonts are not included. The layout was drawn with [Inter](https://rsms.me/inter/) Bold (SIL Open
Font License); any bold font works.

## Disclaimer

Not made by or connected with Holley. This changes your dash's configuration; keep your own
backup. Use at your own risk.

## License

MIT. See LICENSE.
