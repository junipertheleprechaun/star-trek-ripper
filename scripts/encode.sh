#! /bin/sh

ffmpeg -init_hw_device qsv=hw -filter_hw_device hw \
    -i "$1" \
    -map 0:v:0 -map 0:a:2 -map 0:s:0 \
    -vf "hwupload=extra_hw_frames=64,format=qsv,vpp_qsv=denoise=100" \
    -c:v av1_qsv -global_quality:v 25 -preset:v veryslow -look_ahead_depth:v 100 \
    -c:a copy \
    -c:s copy \
    "$2"
