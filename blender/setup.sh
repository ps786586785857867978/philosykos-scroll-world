#!/bin/bash
# One-time setup: Blender as a Python module, and the small C helpers.
set -e; cd "$(dirname "$0")"
python3.13 -m venv venv
venv/bin/pip install -q bpy==5.3.1 numpy opencv-python-headless OpenEXR pillow
cd scan/lab
for n in gather5 dof lut; do gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC $n.c -o $n.so -lm; done
mkdir -p ../raw ../pic ../master2 ../release/grove
echo ready
