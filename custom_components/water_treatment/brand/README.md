# Water Treatment brand

`icon.svg` is the source of the NikaS filter pictogram. `icon.png` and `icon@2x.png` are the 256 × 256 and 512 × 512 RGBA exports.
The white filter contour and blue tile remain visible on light and dark surfaces.
The Home Assistant sidebar uses the native `mdi:filter-outline` glyph.

## Raster export

With `sharp` available to Node.js, run from the repository root:

```javascript
const sharp = require("sharp");
const brand = "custom_components/water_treatment/brand";
async function exportIcons() {
  for (const [name, size] of [["icon.png", 256], ["icon@2x.png", 512]]) {
    await sharp(brand + "/icon.svg")
      .resize(size, size)
      .ensureAlpha()
      .png({ compressionLevel: 9, adaptiveFiltering: false, palette: false })
      .toFile(brand + "/" + name);
  }
}
exportIcons().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
```

Keep transparent corners and four RGBA channels. Export from the SVG whenever
the source changes; do not edit the PNG independently.
