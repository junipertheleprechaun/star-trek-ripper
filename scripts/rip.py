import json
import os
import re
from typing import Dict, Any
import sys
import subprocess
import threading
from episode_id import get_episode_info


def parse_titles(output: str, disc_info) -> Dict[int, Dict[str, Any]]:
    titles = {}

    # Attribute ID to human-readable name mapping
    attr_map = {
        2: "title",
        8: "chapter_count",
        9: "duration",
        10: "size_readable",
        11: "size_bytes",
        16: "source_filename",
        25: "video_streams",
        26: "segment_list",
        27: "output_filename",
        28: "language_code",
        29: "language_name",
        30: "description",
        31: "info_header",
        33: "order_index",
    }

    # Pattern to match TINFO lines: TINFO:id,attr_id,code,"value"
    pattern = r'^TINFO:(\d+),(\d+),(\d+),"(.*)"$'

    for line in output.strip().split("\n"):
        match = re.match(pattern, line)
        if match:
            title_id = int(match.group(1))
            attr_id = int(match.group(2))
            code = int(match.group(3))
            value = match.group(4)

            # Initialize title dict if not exists
            if title_id not in titles:
                titles[title_id] = {"title_id": title_id, "disc": disc_info}

            # Get human-readable attribute name or use generic name
            attr_name = attr_map.get(attr_id, f"attr_{attr_id}")

            # Convert numeric values where appropriate
            if attr_id == 8:  # chapter_count
                value = int(value)
            elif attr_id == 11:  # size_bytes
                value = int(value)
            elif attr_id == 25:  # video_streams
                value = int(value)
            elif attr_id == 33:  # order_index
                value = int(value)

            titles[title_id][attr_name] = value

    return titles


def parse_disc_info(output: str):
    # Pattern to match CINFO lines: CINFO:attr_id,code,"value"
    title_match = re.search(r'^CINFO:32,0,"(.*)"', output, re.MULTILINE)
    if title_match == None:
        raise LookupError("no disc title found")
    disc_info = re.fullmatch(
        r"STAR TREK TNG S(?:EASON )?(\d+) D(?:ISC )?(\d+)", title_match[1]
    )
    if disc_info == None:
        raise ValueError(f"disc title ({title_match[1]}) didn't match pattern")

    return {
        "disc_title": title_match[1],
        "season_num": int(disc_info[1]),
        "disc_num": int(disc_info[2]),
    }


def include_title(title):
    split = title["duration"].split(":")
    if len(sys.argv) > 1 and int(sys.argv[1]) == title["title_id"]:
        # forced inclusion
        return True
    return split[0] == "0" and 40 < int(split[1]) < 50


def process_rip(
    encoded_path,
    rip_path,
):
    print(f"Processing rip at {rip_path}")
    episode_info = get_episode_info(encoded_path)
    print(f"episode info for {rip_path}:\n{json.dumps(episode_info, indent=4)}")
    output_title = f"Star Trek TNG - S{str(episode_info['seasonNumber']).rjust(2,'0')} E{str(episode_info['episodeNumber']).rjust(2,'0')} - {episode_info['title']}"
    output_path_base = (
        f"output/Season {str(episode_info['seasonNumber']).rjust(2,'0')}/{output_title}"
    )
    os.makedirs(os.path.dirname(output_path_base), exist_ok=True)
    print(f"outputting {rip_path} to {output_path_base}")

    if (
        os.path.exists(f"{output_path_base}.log")
        or os.path.exists(f"{output_path_base}.mkv")
        or os.path.exists(f"{output_path_base}.meta.json")
    ):
        raise Exception(f"output exists at {output_path_base}, erroring as a safety")

    os.rename(f"{rip_path}.log", f"{output_path_base}.log")
    os.rename(encoded_path, f"{output_path_base}.mkv")
    os.rename(f"{rip_path}.meta.json", f"{output_path_base}.meta.json")
    os.remove(rip_path)

    print(f"Processed rip at {rip_path}")


print("Fetching disc info")
disc_info_output = subprocess.run(
    "makemkvcon info disc:0 --robot".split(" "),
    capture_output=True,
    text=True,
).stdout

disc_info = parse_disc_info(disc_info_output)
titles = parse_titles(disc_info_output, disc_info)
filtered_titles = [title[1] for title in titles.items() if include_title(title[1])]

print(
    f"Extracting {len(filtered_titles)} titles from Season {disc_info['season_num']} Disc {disc_info['disc_num']}"
)
for title in filtered_titles:
    output_dir = f'rips/{disc_info["disc_title"]}'
    os.makedirs(output_dir, exist_ok=True)
    output_filepath = f"{output_dir}/{title['output_filename']}"
    with open(f"{output_filepath}.meta.json", "w") as f:
        json.dump(title, f)

    logfile = open(f"{output_filepath}.log", "a")
    if not os.path.exists(output_filepath):
        print(f"Starting rip for title {title['title_id']}")
        subprocess.run(
            ["makemkvcon", "mkv", "disc:0", str(title["title_id"]), output_dir],
            stdout=logfile,
            stderr=subprocess.STDOUT,
        ).check_returncode()
        print(f"Finished ripping title {title['title_id']}")
    else:
        print(f"Ripfile already exists, skipping")
        logfile.writelines(
            [
                s + "\n"
                for s in [
                    "-" * 10,
                    "ripfile already exists, skipping makemkv rip",
                    "-" * 10,
                ]
            ]
        )

    encoded_path = os.path.join(output_dir, f"encoded-{title['output_filename']}")
    if not os.path.exists(encoded_path):
        print(f"Starting encode for {output_filepath}")
        threading.Thread(
            target=lambda ep=encoded_path, op=output_filepath, lf=logfile: (
                subprocess.run(
                    ["scripts/encode.sh", op, ep],
                    stdout=lf,
                    stderr=subprocess.STDOUT,
                ).check_returncode(),
                lf.close(),
                print(f"Encoding finished for {op}"),
                process_rip(ep, op),
            )
        ).start()
    else:
        print(f"Encoded rip already exists, skipping")

        logfile.writelines(
            [
                s + "\n"
                for s in [
                    "-" * 10,
                    "encoded rip already exists, skipping ffmpeg encode",
                    "-" * 10,
                ]
            ]
        )

        threading.Thread(
            target=lambda ep=encoded_path, op=output_filepath, lf=logfile: (
                print(f"Encoding finished for {op}"),
                lf.close(),
                process_rip(ep, op),
            )
        ).start()
