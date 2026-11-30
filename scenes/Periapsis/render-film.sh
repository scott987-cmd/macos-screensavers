#!/bin/bash
# render-film.sh render_directory output.mp4
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
assets="$1"
output="$2"
mkdir -p "$assets"
prefix="$(brew --prefix libpng)"
c++ -std=c++20 -O3 -I"$prefix/include" -L"$prefix/lib" "$src/kerr.cpp" -lpng -o "$assets/kerr"
"$assets/kerr" --check
"$assets/kerr" --pass-check
python3 "$src/disk_flow.py" "$assets/disk-flow.bin"
blender -b -t 8 -P "$src/shipyard.py" -- "$assets" cabin
blender -b -t 8 -P "$src/shipyard.py" -- "$assets" ship 32
"$assets/kerr" 2560 1600 "$assets" movie 960 | ffmpeg -hide_banner -loglevel error -f rawvideo -pixel_format rgb24 -video_size 2560x1600 -framerate 24 -i pipe:0 -vf 'scale=out_color_matrix=bt709:out_range=tv' -c:v libx264 -preset fast -threads 5 -crf 16 -pix_fmt yuv420p -color_primaries bt709 -color_trc iec61966-2-1 -colorspace bt709 -movflags +faststart "$output"
"$assets/kerr" 1920 1200 "$assets" plunge 384 | ffmpeg -hide_banner -loglevel error -f rawvideo -pixel_format rgb24 -video_size 1920x1200 -framerate 24 -i pipe:0 -vf 'scale=out_color_matrix=bt709:out_range=tv' -c:v libx264 -preset fast -threads 5 -crf 17 -pix_fmt yuv420p -color_primaries bt709 -color_trc iec61966-2-1 -colorspace bt709 -movflags +faststart "$assets/Infall.mp4"
"$assets/kerr" 3840 2400 "$assets" .28 "$assets/Exterior.ppm"
"$assets/kerr" 3840 2400 "$assets" .46 "$assets/Rim.ppm"
"$assets/kerr" 3840 2400 "$assets" p.39 "$assets/Cabin.ppm"
