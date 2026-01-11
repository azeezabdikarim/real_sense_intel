# RealSense-Hue Light Instrument

An interactive light controller using Intel RealSense depth camera and Philips Hue lights. Control your ambient lighting through natural hand gestures in 3D space - an expressive instrument exploring the feedback loop between gesture, light perception, and emotional response.

## Features

- **Hand tracking in 3D space**: MediaPipe tracks both hands with depth information
- **4 spatial dimensions**: x position, y position, depth, and hand openness (fist vs open palm)
- **Configurable mappings**: Map any spatial dimension to any color dimension (hue, saturation, brightness)
- **Low latency**: < 50ms end-to-end via Hue Entertainment API (UDP streaming)
- **Real-time visualization**: Debug window showing hand skeleton, metrics, and output color
- **Simple, fail-loud code**: Minimal error handling, issues are obvious

## Hardware Requirements

- Intel RealSense camera (D400 series or similar)
- Philips Hue bridge with Entertainment Area configured
- Philips Hue lights (4 lights in your entertainment area)

## Software Requirements

- Python 3.12 or earlier (required by hue-entertainment-pykit)
- macOS, Linux, or Windows

## Installation

1. **Create conda environment** (Python 3.12):
   ```bash
   conda create -n real_sense python=3.12
   conda activate real_sense
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Create config file**:
   ```bash
   cp config/config.example.yaml config/config.yaml
   ```

4. **Setup Hue bridge** (authenticate and save credentials):
   ```bash
   python scripts/setup_hue_bridge.py
   ```

   This will:
   - Discover your Hue bridge
   - Guide you through pairing (press bridge button)
   - List your entertainment areas
   - Save credentials to `config/hue_credentials.yaml`

## Running the Light Instrument

```bash
python main.py
```

The system will start:
- Camera capture at 30fps
- Hand tracking (both hands)
- Color mapping and streaming to lights
- Debug visualization window

**Controls:**
- Move your hand in 3D space to control light colors
- Try different gestures: fist vs open palm, lateral movement, depth changes
- Press `Ctrl+C` to exit

## Configuration

Edit `config/config.yaml` to customize:

### Spatial → Color Mappings

Map any of 4 spatial dimensions to any of 3 color dimensions:

```yaml
mapping:
  spatial_to_color:
    x: hue              # Left-right → color wheel
    y: saturation       # Up-down → color intensity
    depth: brightness   # Forward-back → luminance
    # openness: null    # Fist/open palm (unmapped)
```

**Example experiments:**
- Swap `depth: brightness` to `depth: hue` for depth-driven color changes
- Map `openness: saturation` to control intensity by opening/closing fist
- Try `x: brightness`, `y: hue`, `depth: saturation` for vertical color control

### Spatial Ranges

Adjust normalization ranges:

```yaml
spatial_ranges:
  x: [0, 640]         # Full frame width
  y: [0, 480]         # Full frame height
  depth: [0.3, 2.0]   # Meters (clamps outside range)
  openness: [0.0, 1.0]
```

### Color Ranges

Constrain output colors:

```yaml
color_ranges:
  hue: [0.0, 1.0]         # Full spectrum
  saturation: [0.5, 1.0]  # Only vivid colors
  brightness: [0.2, 1.0]  # Never fully dark
```

### Hand Tracking

```yaml
tracking:
  hand:
    active_hand: primary  # Options: left, right, primary
    min_detection_confidence: 0.5
    min_tracking_confidence: 0.5

  smoothing:
    enabled: true
    window_frames: 5  # Rolling average window
```

## Project Structure

```
real_sense_intel/
├── config/                  # Configuration files
├── realsense_hue/           # Main package
│   ├── camera/              # RealSense capture
│   ├── trackers/            # Hand tracking (MediaPipe)
│   ├── mappers/             # Spatial→color mapping
│   ├── hue/                 # Hue streaming & color conversion
│   └── visualization/       # Debug window
├── scripts/                 # Setup scripts
├── main.py                  # Main pipeline
└── README.md
```

## Troubleshooting

**Camera not found:**
- Check RealSense is connected
- May need sudo: `sudo python main.py`

**No hands detected:**
- Ensure good lighting
- Keep hand within 0.3-2.0m from camera
- Try adjusting `min_detection_confidence` in config

**High latency (> 50ms):**
- Close other applications
- Reduce smoothing window size
- Check network connection to Hue bridge

**Bridge connection fails:**
- Verify entertainment area exists (Hue app → Settings → Entertainment areas)
- Re-run `scripts/setup_hue_bridge.py`
- Check bridge IP hasn't changed

## Artistic Exploration

This is a creative tool for exploring the perceptual feedback loop:

**Gesture → Light → Perception → Emotional Response → Gesture**

Try:
- Playing music and moving hands in rhythm
- Exploring how different mappings feel (intuitive vs surprising)
- Recording gesture sequences for later analysis
- Finding natural vs counterintuitive control schemes

## Future Enhancements

Phase 1 MVP is complete. Potential Phase 2+ features:
- Multi-hand conductor mode (each hand controls different lights)
- Recording/playback of gesture sequences
- Music integration (audio-reactive mappings)
- Scene presets triggered by specific gestures
- Zone-based control (divide frame into regions)

## License

MIT

## Acknowledgments

- Intel RealSense SDK
- MediaPipe hand tracking
- hue-entertainment-pykit
- Philips Hue Entertainment API
