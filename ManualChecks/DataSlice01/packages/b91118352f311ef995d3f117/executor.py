from __future__ import annotations

from pathlib import Path
from typing import Any

from autoplanner.models import RasterAsset


CANONICAL_BAND_ALIASES = {
    "red": "Red",
    "r": "Red",
    "nir": "NIR",
    "nearinfrared": "NIR",
    "near_infrared": "NIR",
    "swir": "SWIR",
    "swir1": "SWIR1",
    "swir2": "SWIR2",
    "green": "Green",
    "g": "Green",
    "blue": "Blue",
    "b": "Blue",
    "coastal": "Coastal",
    "pan": "Pan",
    "thermal": "Thermal",
    "tir": "Thermal",
}


def execute(context, payload):
    source_asset = _resolve_source_raster_asset(payload, context)
    band_map = _normalize_band_map(payload)
    output_dir = _resolve_output_dir(payload.get("output_dir"))

    extracted_assets: dict[str, dict[str, Any]] = {}
    extracted_indices: dict[str, int] = {}

    for band_name, band_index in band_map.items():
        band_asset = _extract_band_asset(source_asset, band_name, band_index, output_dir)
        extracted_assets[band_name] = band_asset.to_dict()
        extracted_indices[band_name] = band_index

    result = {
        "source_raster": {
            "path": source_asset.path,
            "count": source_asset.count,
            "crs": source_asset.crs,
            "shape": source_asset.shape,
        },
        "band_map": extracted_indices,
        "extracted_bands": list(extracted_assets.keys()),
        "band_assets": extracted_assets,
        "status": "completed",
    }

    context.put("bands", result)
    context.put("band_assets", extracted_assets)
    context.log(
        f"band_extract extracted={list(extracted_assets.keys())} source_bands={source_asset.count}"
    )
    return result


def _resolve_source_raster_asset(payload: dict[str, Any], context) -> RasterAsset:
    raster_asset = payload.get("raster_asset")
    if raster_asset is None:
        dataset_info = context.get("dataset_preprocessed") or context.get("dataset")
        if isinstance(dataset_info, dict):
            raster_asset = dataset_info.get("raster_asset")

    if not isinstance(raster_asset, dict):
        raise ValueError("band_extract requires a 'raster_asset' object or a dataset in context with raster_asset")
    if raster_asset.get("kind") != "raster":
        raise ValueError("band_extract input raster_asset must describe a raster asset")
    return RasterAsset.from_dict(raster_asset)


def _normalize_band_map(payload: dict[str, Any]) -> dict[str, int]:
    band_map = payload.get("band_map")
    if not isinstance(band_map, dict) or not band_map:
        raise ValueError("band_extract requires a non-empty 'band_map' object")

    normalized: dict[str, int] = {}
    for key, value in band_map.items():
        band_name = _canonical_band_name(key)
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError(f"band_extract band index for '{key}' must be an integer")
        if value <= 0:
            raise ValueError(f"band_extract band index for '{key}' must be >= 1")
        normalized[band_name] = value
    return normalized


def _resolve_output_dir(value: Any) -> Path | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError("band_extract 'output_dir' must be a non-empty string when provided")
    output_dir = Path(value).expanduser().resolve(strict=False)
    output_dir.mkdir(parents=True, exist_ok=True)
    return output_dir


def _extract_band_asset(
    source_asset: RasterAsset,
    band_name: str,
    band_index: int,
    output_dir: Path | None,
) -> RasterAsset:
    if getattr(source_asset.array, "ndim", None) != 3:
        raise ValueError("band_extract source raster asset must have a 3D raster array")
    if band_index > source_asset.count:
        raise ValueError(
            f"band_extract requested band {band_index} for '{band_name}', but source raster only has {source_asset.count} bands"
        )

    band_array = source_asset.array[band_index - 1]
    band_path = _resolve_band_output_path(source_asset.path, band_name, output_dir)

    band_asset = RasterAsset(
        kind="raster",
        path=str(band_path),
        array=band_array.reshape((1, band_array.shape[0], band_array.shape[1])),
        shape=(1, band_array.shape[0], band_array.shape[1]),
        height=source_asset.height,
        width=source_asset.width,
        count=1,
        crs=source_asset.crs,
        transform=source_asset.transform,
        bounds=source_asset.bounds,
        dtype=source_asset.dtype,
        nodata=source_asset.nodata,
        driver=source_asset.driver,
    )

    if output_dir is not None:
        _write_band_asset(Path(band_asset.path), band_asset)

    return band_asset


def _resolve_band_output_path(source_path: str, band_name: str, output_dir: Path | None) -> str:
    source_stem = Path(source_path).stem or "raster"
    filename = f"{source_stem}_{band_name}.tif"
    if output_dir is None:
        return f"memory://band_extract/{filename}"
    return str(output_dir / filename)


def _write_band_asset(output_path: Path, band_asset: RasterAsset) -> None:
    try:
        import rasterio
    except ImportError as exc:
        raise RuntimeError("band_extract output writing requires rasterio") from exc

    nodata = band_asset.nodata if band_asset.nodata is not None else -9999.0
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(
        output_path,
        "w",
        driver="GTiff",
        width=band_asset.width,
        height=band_asset.height,
        count=1,
        dtype=band_asset.dtype,
        crs=band_asset.crs,
        transform=band_asset.transform,
        nodata=nodata,
    ) as dst:
        dst.write(band_asset.array[0].filled(nodata), 1)


def _canonical_band_name(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("band names must be non-empty strings")

    raw = value.strip()
    normalized_key = raw.lower().replace("-", "").replace(" ", "").replace("_", "")
    if normalized_key in CANONICAL_BAND_ALIASES:
        return CANONICAL_BAND_ALIASES[normalized_key]
    return raw
