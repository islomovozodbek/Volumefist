import cv2
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python.vision import HandLandmarker, HandLandmarkerOptions, RunningMode
import numpy as np
import subprocess
import urllib.request
import os

# ─── CONFIG ────────────────────────────────────────────────────────────────────
MODEL_PATH = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
CAMERA_INDEX = 0
FIST_THRESHOLD = 0.12   # how curled fingers need to be to count as fist
# ───────────────────────────────────────────────────────────────────────────────

def download_model():
    if not os.path.exists(MODEL_PATH):
        print("[INFO] Downloading hand landmarker model (~25MB)...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[INFO] Model downloaded.")

def is_fist(lm):
    # measure average distance of fingertips from palm center
    # when fist is closed, fingertips are close to palm
    palm = np.array([lm[9].x, lm[9].y])
    tips = [lm[8], lm[12], lm[16], lm[20]]
    dists = [np.linalg.norm(np.array([t.x, t.y]) - palm) for t in tips]
    return sum(dists) / len(dists) < FIST_THRESHOLD

def set_volume_mac(volume):
    # volume is 0-100
    subprocess.run(
        ["osascript", "-e", f"set volume output volume {int(volume)}"],
        capture_output=True
    )

def get_volume_mac():
    result = subprocess.run(
        ["osascript", "-e", "output volume of (get volume settings)"],
        capture_output=True, text=True
    )
    try:
        return int(result.stdout.strip())
    except:
        return 50

def main():
    download_model()

    options = HandLandmarkerOptions(
        base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),
        running_mode=RunningMode.IMAGE,
        num_hands=1,
    )
    landmarker = HandLandmarker.create_from_options(options)

    cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("[ERROR] Camera not found.")
        return

    current_volume = get_volume_mac()
    print(f"[INFO] Starting volume: {current_volume}%")
    print("[INFO] Show a fist and move it up/down to control volume. Q to quit.\n")

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        result = landmarker.detect(mp_image)

        fist_detected = False

        if result.hand_landmarks:
            lm = result.hand_landmarks[0]

            # draw landmarks
            for lmk in lm:
                cx, cy = int(lmk.x * w), int(lmk.y * h)
                cv2.circle(frame, (cx, cy), 3, (180, 180, 180), -1)

            if is_fist(lm):
                fist_detected = True

                # fist position = wrist landmark (0), y coordinate
                fist_y = lm[9].y  # palm center, normalized 0-1

                # map to volume: top = 100, bottom = 0
                top = 0.1
                bottom = 0.7
                new_volume = (1 - (fist_y - top) / (bottom - top)) * 100
                new_volume = max(0, min(100, new_volume))  # clamp 0-100

                current_volume = new_volume
                set_volume_mac(current_volume)

                # draw fist indicator
                cx = int(lm[9].x * w)
                cy = int(lm[9].y * h)
                cv2.circle(frame, (cx, cy), 20, (0, 255, 100), 2)
                cv2.circle(frame, (cx, cy), 4, (0, 255, 100), -1)

        # volume bar on the right side
        bar_x = w - 40
        bar_top = 80
        bar_bot = h - 80
        bar_h = bar_bot - bar_top
        fill_h = int(bar_h * current_volume / 100)

        cv2.rectangle(frame, (bar_x, bar_top), (bar_x + 20, bar_bot), (60, 60, 60), -1)
        cv2.rectangle(frame, (bar_x, bar_bot - fill_h), (bar_x + 20, bar_bot),
                      (0, 255, 100), -1)
        cv2.putText(frame, f"{int(current_volume)}%", (bar_x - 10, bar_top - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 100), 1)

        # HUD
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 55), (15, 15, 15), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        cv2.putText(frame, "VolumeFist", (10, 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.65, (255, 200, 50), 2)

        status = "FIST - controlling volume" if fist_detected else "Open hand or no hand"
        status_color = (0, 255, 100) if fist_detected else (150, 150, 150)
        cv2.putText(frame, status, (10, 46),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, status_color, 1)

        cv2.imshow("VolumeFist", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    cap.release()
    cv2.destroyAllWindows()
    landmarker.close()
    print("[INFO] Exited cleanly.")

if __name__ == "__main__":
    main()
