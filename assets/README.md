# TokenTill logo

The ivory receipt frames a single T. The dark space inside the letter connects the receipt to the slot in the till.

Mint (`#76E4C5`) and navy (`#111923`) match the dashboard. The receipt uses warm ivory (`#FFF8E5`) so it stands out even when the logo is small.

Keep the negative space around the register. The drawer is heavier than the paper, so the mark sits slightly above the mathematical center.

Use the [SVG](tokentill.svg) as the source. Check the letter, slot and drawer at 32 pixels after editing. Regenerate the desktop assets from the repository root with librsvg and ImageMagick:

```sh
rsvg-convert assets/tokentill.svg -o assets/tokentill.png
magick assets/tokentill.png -define icon:auto-resize=256,128,64,48,32,24,16 assets/tokentill.ico
```
