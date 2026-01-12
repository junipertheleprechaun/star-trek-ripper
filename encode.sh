ffmpeg -i "$1".mkv -c:v av1_qsv -global_quality 25 -c:a copy -c:s copy "$1"-encoded.mkv
