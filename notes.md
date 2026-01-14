I used `stapi.co` for episode info. In season one, they treat episode one as two parts, sort of. so episode two didn't exist and all the others were shifted by one spot. I fixed that in the local copy of the data

encoding with hardware accelerated AV1 (on my intel iGPU) is done with: `ffmpeg -i input.mkv -c:v av1_qsv -global_quality 25 -c:a copy -c:s copy encoded.mkv`

That gives (to my eyes) indistinguishable quality, and compresses to 28% of the original file size

a list of allowed characters for OCR was compiled with: `cat episodes.json | jq -r '[.[].title] | add | split("") | unique | sort | join("")'`
