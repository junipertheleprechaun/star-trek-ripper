find "$1" -type f -name "*.mkv" | while read -r file; do
    filename=$(basename "$file" .mkv)
    echo "Processing: $file -> Title: \"$filename\""
    mkvpropedit "$file" --edit info --set "title=$filename" --delete-track-statistics-tags
done
