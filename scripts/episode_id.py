import cv2
import numpy as np
import subprocess
import json
import pytesseract
import sys
from difflib import SequenceMatcher

# import matplotlib.pyplot as plt


def get_chapter_start(video_path, chapter_num):
    """Get chapter start time in seconds"""
    cmd = [
        "ffprobe",
        "-i",
        video_path,
        "-print_format",
        "json",
        "-show_chapters",
        "-loglevel",
        "error",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    chapters = json.loads(result.stdout).get("chapters", [])
    return float(chapters[chapter_num - 1]["start_time"])


def extract_color(frame, lower_bound, upper_bound):

    # Create mask for exact color range
    mask = cv2.inRange(frame, lower_bound, upper_bound)

    # Fill holes and remove noise
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # Fill holes

    return mask


def extract_first_peak_of_color(
    video_path, target_rgb, tolerance=10, chapter_start=None
):
    frames_at_peak = [np.zeros((960, 540)), np.zeros((960, 540))]
    peak = 0
    has_peaked = False
    peak_min = 1000
    white_counts = []  # previously used to check for a peak threshold
    video = cv2.VideoCapture(video_path)

    if chapter_start is not None:
        start_time = get_chapter_start(video_path, chapter_start)
        video.set(cv2.CAP_PROP_POS_MSEC, start_time * 1000)
        # print(f"Starting from chapter {chapter_start} at {start_time}s")

    # Convert RGB to BGR and create bounds
    target_bgr = np.array([target_rgb[2], target_rgb[1], target_rgb[0]])
    lower_bound = np.clip(target_bgr - tolerance, 0, 255)
    upper_bound = np.clip(target_bgr + tolerance, 0, 255)

    while True:
        ret, frame = video.read()
        if not ret:
            break

        # frame = cv2.resize(frame, (960, 540))  # width, height
        extracted = extract_color(frame, lower_bound, upper_bound)
        white_count = cv2.countNonZero(extracted)
        white_counts.append(white_count)

        if has_peaked == True and white_count < peak_min:
            break
        elif white_count > peak_min and white_count > peak:
            peak = white_count
            frames_at_peak = [frame, extracted]
            has_peaked = True

        # cv2.imshow("Original", frame)
        # cv2.imshow("Extracted", extracted)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    video.release()
    # cv2.destroyAllWindows()
    return frames_at_peak


def get_episode_info(title):
    episodes: list = json.load(open("episodes.json"))

    best_match = max(
        episodes, key=lambda e: SequenceMatcher(None, title, e["title"]).ratio()
    )

    confidence_thresh = float(sys.argv[2]) if len(sys.argv) > 2 else 0.8
    if SequenceMatcher(None, title, best_match["title"]).ratio() < confidence_thresh:
        raise LookupError("no episode found")

    return best_match


# Example: Extract RGB(0, 255, 0) green with ±5 tolerance
title_card = extract_first_peak_of_color(
    sys.argv[1], target_rgb=(44, 102, 233), tolerance=20, chapter_start=2
)

"""
cv2.imshow("captured base", title_card[0])
cv2.imshow("captured extraction", title_card[1])
cv2.waitKey(0)
"""

allowed_chars = list(" ',.01ABCDEFGHIJLMNOPQRSTUVWYZabcdefghijklmnopqrstuvwxyzàé")
text = pytesseract.image_to_string(title_card[1])
filtered_text = "".join(
    char for char in text.replace("\n", " ") if char in allowed_chars
).strip()
try:
    episode = get_episode_info(filtered_text)
except:
    print(f'failed to find episode info for: "{filtered_text}"')
    quit()

output_dir = f"Season {str(episode['seasonNumber'])}"
output_file = f"Ep. {str(episode['episodeNumber']).rjust(2,'0')} - {episode['title']}"
output_path = f"{output_dir}/{output_file}"


print(output_path)

"""
plt.plot(data)
plt.xlabel("Index")
plt.ylabel("Value")
plt.title("My Data")
plt.grid(True)
plt.show()
"""
