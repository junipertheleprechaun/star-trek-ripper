#! /bin/sh

ffmpeg -init_hw_device qsv=hw -filter_hw_device hw \
    -hwaccel qsv -hwaccel_output_format qsv \
    -i "$1" \
    -map 0:v:0 -map 0:a:2 -map 0:s:0 \
    -vf "vpp_qsv=denoise=100" \
    -c:v av1_qsv -global_quality:v 25 -preset:v veryslow -look_ahead_depth:v 100 \
    -c:a copy \
    -c:s copy \
    "$2"
