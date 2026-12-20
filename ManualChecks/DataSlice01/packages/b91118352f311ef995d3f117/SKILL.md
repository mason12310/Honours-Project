# band_extract

从多波段 `RasterAsset` 中提取指定波段，输出与 `raster_calc` 对齐的单波段 `band_assets`。

## Design

- 输入是一个多波段 `RasterAsset`
- 用户显式提供 `band_map`，说明每个语义波段对应源影像中的哪个 band
- 输出为多个单波段 `RasterAsset`
- 输出结构中的 `band_assets` 可直接传给 `raster_calc`

## Why This Shape

- 当前 `RasterAsset` 没有稳定的光谱元数据，因此不适合自动猜 Red/NIR/SWIR
- 显式 `band_map` 比隐式推断更稳定，也更适合后续由大模型从对话里抽参
- 与 `raster_calc` 的输入契约直接对齐，后续 workflow 接线更自然

## Input Notes

- `band_map` 使用 1-based 波段号
- `raster_asset` 可显式传入，也可以由上游 workflow 通过 context 间接提供
- `output_dir` 可选；提供后会把每个提取出的波段写成单独 GeoTIFF

## Output Notes

- 输出类型是 `bands`
- 返回 `band_assets`，其中每个值都是单波段 `RasterAsset`
- 返回 `extracted_bands` 和 `band_map`
