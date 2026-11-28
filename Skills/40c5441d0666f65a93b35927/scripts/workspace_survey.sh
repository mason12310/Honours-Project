#!/usr/bin/env bash
set -euo pipefail

echo "=== PACKAGE.XML FILES ==="
find . -name package.xml | sort

echo
echo "=== COLCON LIST ==="
if command -v colcon >/dev/null 2>&1; then
  colcon list || true
else
  echo "colcon not found"
fi

echo
echo "=== CMAKE / PYTHON PACKAGE FILES ==="
find . \( -name CMakeLists.txt -o -name setup.py -o -name setup.cfg \) | sort

echo
echo "=== LAUNCH FILES ==="
find . \( -path "*/launch/*" -o -name "*.launch.py" -o -name "*.launch.xml" -o -name "*.launch.yaml" \) | sort

echo
echo "=== CONFIG / PARAM FILES ==="
find . \( -path "*/config/*" -o -path "*/params/*" -o -name "*.yaml" \) | sort

echo
echo "=== URDF / XACRO ==="
find . \( -name "*.urdf" -o -name "*.xacro" \) | sort

echo
echo "=== RVIZ / MAPS / BT / BAGS ==="
find . \( -name "*.rviz" -o -name "*.pgm" -o -name "*.png" -o -name "*.xml" -o -name "*.db3" -o -name "metadata.yaml" \) | sort
