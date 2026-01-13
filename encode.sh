ffmpeg -i title_t04.mkv \
    -map 0:v:0 -map 0:a:0 -map 0:s:0 \
    -c:a libopus -b:a 320k -application:a audio \
    -c:v av1_qsv -global_quality:v 30 -preset:v veryslow -look_ahead_depth:v 100 \
    -c:s copy \
    engsub-encoded-30-lookahead100-audiocompress-libopus.mkv
