I used `stapi.co` for episode info. In season one, they treat episode one as two parts, sort of. so episode two didn't exist and all the others were shifted by one spot. I fixed that in the local copy of the data

encoding with hardware accelerated AV1 (on my intel iGPU) is done with the command in scripts/encode.sh. Title 0 on season 2 disc 1 had some kind of color format change midway through that screwed with the chain if I was using software decode. I thought I _was_ doing hardware decode because I was trusting Claude :/

Also at disc 1 of season 2, the title format changed, so my regex got borked. The volume name stayed consistent though, so I just started using that instead.

That gives (to my eyes) indistinguishable quality, and compresses to 28% of the original file size

a list of allowed characters for OCR was compiled with: `cat episodes.json | jq -r '[.[].title] | add | split("") | unique | sort | join("")'`

in season two, they changed the font color for titles, so I had claude refactor some stuff to allow checking for multiple target colors

Some episodes failed OCR for various reasons, so I just named them manually. There weren't that many, so far only 3 in season 2.
