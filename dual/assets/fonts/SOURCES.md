# Fonts for ミジ子の恋

These are **song-specific, renamed static subsets**, not copies of the earlier 夜纺 subsets. `manifest.json` records the SHA-256 and voice/display weight of every output. Rebuild with `python -B dual/fonts.py` from the song project root.

| Output | Source | Use |
| --- | --- | --- |
| `Title4.ttf` | [Shippori Mincho B1 ExtraBold, pinned upstream](https://github.com/fontdasu/ShipporiMincho/tree/63431fee6c2cfea772325d6251d2935b7cfa7c6d) | V4 title, 800 |
| `JP4.ttf`, `JP5.ttf`, `Title5.ttf` | [Noto Serif JP, pinned upstream](https://github.com/google/fonts/tree/8a7c74854f766ae441c7584925cc0ec626fc5aa6/ofl/notoserifjp) | Japanese: 650, 565; V5 title: 680 |
| `SC4.ttf`, `SC5.ttf` | Local `NotoSerifSC-VF.ttf`, SHA-256 `a4aed9985a5916fbf6690456f8732a9fccd517938e353165d4142b4f11a39280` | Simplified Chinese: 620, 580 |

See the three adjacent `OFL-*.txt` files. The SC notice preserves the Adobe copyright from the source font. Palatino Linotype and Georgia Italic are **not distributed**; the renderer reads installed system faces. Non-Latin markers in the romanization are explicitly drawn with the corresponding Japanese subset.
