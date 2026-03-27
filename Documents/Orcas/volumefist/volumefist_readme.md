# VolumeFist ✊🔊

> Close your fist and move it up or down to control your system volume. No buttons, no keyboard.

## Setup

```bash
pip3 install opencv-python mediapipe numpy
python3 volumefist.py
```

## How it works

MediaPipe detects 21 landmarks on your hand. When all fingertips are close to the palm center, it counts as a fist. The Y coordinate of your fist on screen is then mapped to volume:

- Fist at top → 100%
- Fist at bottom → 0%

On Mac, volume is set via `osascript`. No extra libraries needed.

## Hardware concept

This mirrors analog-to-digital conversion (ADC). A potentiometer maps physical rotation to voltage — your fist maps physical height to a digital value (0–100). The webcam is your ADC, sampling position at ~30fps.

## Common fixes

| Problem | Fix |
|---------|-----|
| Volume doesn't change | System Settings → Privacy & Security → Accessibility → add Terminal |
| Fist not detected | Show open hand first so MediaPipe calibrates, then close fist |
| Volume won't go below ~40% | Adjust `bottom` value in the mapping section of the script |
