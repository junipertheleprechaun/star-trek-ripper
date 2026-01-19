import cv2
from cv2.typing import MatLike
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


def extract_color(frame, color_ranges):
    """
    Extract colors from frame using multiple color ranges.

    Args:
        frame: Input image/frame
        color_ranges: Either a tuple (lower_bound, upper_bound) for single range,
                     or a list of tuples [(lower1, upper1), (lower2, upper2), ...]
                     for multiple ranges

    Returns:
        Combined mask of all color ranges
    """
    # Handle single range (backward compatible)
    if isinstance(color_ranges, tuple) and len(color_ranges) == 2:
        if not isinstance(color_ranges[0], (list, tuple)):
            color_ranges = [color_ranges]

    # Create combined mask
    combined_mask: MatLike = np.zeros(frame.shape[:2], dtype=np.uint8)

    for lower_bound, upper_bound in color_ranges:
        # Create mask for this color range
        mask = cv2.inRange(frame, lower_bound, upper_bound)

        # Combine with existing masks using OR operation
        if combined_mask is None:
            combined_mask = mask
        else:
            combined_mask = cv2.bitwise_or(combined_mask, mask)

    # Fill holes and remove noise
    kernel = np.ones((5, 5), np.uint8)
    combined_mask = cv2.morphologyEx(combined_mask, cv2.MORPH_CLOSE, kernel)

    return combined_mask


"""
def extract_color(frame, lower_bound, upper_bound):

    # Create mask for exact color range
    mask = cv2.inRange(frame, lower_bound, upper_bound)

    # Fill holes and remove noise
    kernel = np.ones((5, 5), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)  # Fill holes

    return mask
"""


def extract_first_peak_of_color(
    video_path, target_rgb, tolerance=10, chapter_start=None, display=False
):
    """
    Extract the first peak of multiple target colors from video.

    Args:
        video_path: Path to video file
        target_colors: Either a single RGB tuple (r, g, b) or a list of RGB tuples
                      [(r1, g1, b1), (r2, g2, b2), ...]
        tolerance: Color tolerance for matching
        chapter_start: Optional chapter to start from
        display: Whether to display frames during processing

    Returns:
        List containing [original_frame_at_peak, extracted_mask_at_peak]
    """
    frames_at_peak = [np.zeros((960, 540)), np.zeros((960, 540))]
    peak = 0
    has_peaked = False
    peak_min = 2500
    white_counts = []
    video = cv2.VideoCapture(video_path)

    if chapter_start is not None:
        start_time = get_chapter_start(video_path, chapter_start)
        video.set(cv2.CAP_PROP_POS_MSEC, start_time * 1000)

    # Handle single color (backward compatible)
    if isinstance(target_rgb, tuple) and len(target_rgb) == 3:
        target_rgb = [target_rgb]

    # Convert all RGB colors to BGR and create bounds
    color_ranges = []
    for target_rgb in target_rgb:
        target_bgr = np.array([target_rgb[2], target_rgb[1], target_rgb[0]])
        lower_bound = np.clip(target_bgr - tolerance, 0, 255)
        upper_bound = np.clip(target_bgr + tolerance, 0, 255)
        color_ranges.append((lower_bound, upper_bound))

    frame_count = 0
    levels = []
    while True:
        ret, frame = video.read()
        if not ret:
            break

        # Extract all target colors
        extracted = extract_color(frame, color_ranges)
        white_count = cv2.countNonZero(extracted)
        levels.append(white_count)
        white_counts.append(white_count)
        frame_count += 1

        if frame_count % 10 == 0 and display:
            cv2.imshow("extracted frame", cv2.resize(extracted, (960, 540)))
            cv2.imshow("base frame", cv2.resize(frame, (960, 540)))
            cv2.waitKey(1)

        if has_peaked == True and white_count < peak_min:
            break
        elif white_count > peak_min and white_count > peak:
            peak = white_count
            frames_at_peak = [frame, extracted]
            has_peaked = True

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    video.release()
    return frames_at_peak


def get_episode_info(filepath, display=False):
    font_colors = [(44, 102, 233), (36, 101, 166)]

    title_card = extract_first_peak_of_color(
        filepath,
        target_rgb=font_colors,  # (44, 102, 233),
        tolerance=10,
        chapter_start=2,
        display=display,
    )

    if display:
        cv2.imshow("title card", title_card[1])
        cv2.waitKey(0)

    allowed_chars = list(" ',.01ABCDEFGHIJLMNOPQRSTUVWYZabcdefghijklmnopqrstuvwxyzàé")
    text = pytesseract.image_to_string(title_card[1])
    filtered_text = "".join(
        char for char in text.replace("\n", " ") if char in allowed_chars
    ).strip()

    episodes: list = json.load(open("episodes.json"))

    matches = map(
        lambda e: (e, SequenceMatcher(None, filtered_text, e["title"]).ratio()),
        episodes,
    )
    best_match = max(matches, key=lambda e: e[1])

    if best_match[1] < 0.8:
        raise LookupError(
            f"title didn't meet confidence threshold. |{text}| -> |{filtered_text}| -> {best_match[0]['title']}"
        )
    return best_match[0]


if __name__ == "__main__":
    print(get_episode_info(sys.argv[1], display=True))
