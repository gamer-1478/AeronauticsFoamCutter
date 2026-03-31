# 4-Axis CNC Foam Cutter

A complete system for cutting foam wings with a hot wire CNC machine using 4 stepper motors.

## System Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     Electron Editor                          │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────┐  │
│  │ Wing Profile│  │  3D Preview │  │  Toolpath Generator │  │
│  │   Editor    │  │  (Three.js) │  │    & G-code Export  │  │
│  └─────────────┘  └─────────────┘  └─────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼ .cut file
┌─────────────────────────────────────────────────────────────┐
│                     Python Runner                            │
│            Serial communication & flow control               │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼ Serial (115200 baud)
┌─────────────────────────────────────────────────────────────┐
│                    Arduino Firmware                          │
│  ┌─────────┐  ┌─────────┐  ┌─────────┐  ┌─────────┐        │
│  │Motor 1  │  │Motor 2  │  │Motor 3  │  │Motor 4  │        │
│  │   X     │  │   Y     │  │   Z     │  │   A     │        │
│  │(H-Left) │  │(V-Left) │  │(V-Right)│  │(H-Right)│        │
│  └─────────┘  └─────────┘  └─────────┘  └─────────┘        │
└─────────────────────────────────────────────────────────────┘
```

## Hardware Setup

### Pin Connections (28BYJ-48 Stepper Motors)

| Motor | Function | IN1 | IN2 | IN3 | IN4 |
|-------|----------|-----|-----|-----|-----|
| 1 (X) | Horizontal Left | 13 | 12 | A0 | A1 |
| 2 (Y) | Vertical Left (Wire) | 11 | 10 | 9 | 8 |
| 3 (Z) | Vertical Right (Wire) | 7 | 6 | 5 | 4 |
| 4 (A) | Horizontal Right | A2 | A3 | A4 | A5 |

### Machine Layout

```
    Motor 1 (X)                     Motor 4 (A)
         │                               │
         ▼                               ▼
    ┌────────┐                     ┌────────┐
    │  LEFT  │                     │ RIGHT  │
    │ TOWER  │                     │ TOWER  │
    │        │  ◄── Hot Wire ──►   │        │
    │        │       ┌─────┐       │        │
    │        │       │FOAM │       │        │
    │        │       │BLOCK│       │        │
    │        │       └─────┘       │        │
    └────────┘                     └────────┘
         ▲                               ▲
         │                               │
    Motor 2 (Y)                     Motor 3 (Z)
```

## Installation

### 1. Arduino Firmware

1. Open `firmware/foam_cutter.ino` in Arduino IDE
2. Select your board (Arduino Uno or compatible)
3. Upload to the board

### 2. Python Runner

```bash
cd runner
pip install -r requirements.txt
```

### 3. Electron Editor

```bash
cd editor
npm install
npm start
```

## Usage

### Electron Editor

1. **Select Wing Profiles**: Choose from built-in airfoils (NACA 2412, Clark-Y, etc.) or import custom .dat files
2. **Set Dimensions**: Configure root/tip chord, span, sweep, and washout
3. **Configure Machine**: Set wire offset and steps/mm calibration
4. **Generate Toolpath**: Click "Generate Toolpath" to create G-code
5. **Export**: Save the .cut file

### Running a Cut

```bash
# Interactive mode
python runner/foam_cutter_runner.py -i

# Run a cut file
python runner/foam_cutter_runner.py path/to/wing.cut

# With specific port
python runner/foam_cutter_runner.py -p COM3 path/to/wing.cut

# Calibration mode
python runner/foam_cutter_runner.py -c
```

### G-code Commands

| Command | Description |
|---------|-------------|
| G0 X Y Z A | Rapid move |
| G1 X Y Z A F | Linear move with feedrate |
| G28 | Home all axes |
| G90 | Absolute positioning |
| G91 | Relative positioning |
| G92 X Y Z A | Set current position |
| M0 | Emergency stop |
| M1 | Reset emergency stop |
| M17 | Enable motors |
| M18 | Disable motors |
| M114 | Report position |
| M503 | Report settings |
| $X=n | Set steps/mm for axis |

## Built-in Wing Profiles

- **NACA 2412** - General purpose, good for trainers
- **NACA 4412** - Higher lift, good for slow flyers
- **Clark-Y** - Classic flat-bottom, easy to build
- **E387** - Low Reynolds number, great for gliders
- **S1223** - High lift for slow flight
- **AG35** - Symmetric, good for aerobatics

## Importing 3D Models

The editor supports importing STL and OBJ files for slicing:

1. Click Import (or Ctrl+I)
2. Select your 3D model file
3. Use the slicer to extract root and tip profiles
4. Apply slices to use as wing profiles

## Calibration

1. Run calibration mode: `python foam_cutter_runner.py -c`
2. For each axis, the machine will move a set distance
3. Measure the actual distance moved
4. Enter the measurement to calculate correct steps/mm

## Safety

- **Hot Wire Warning**: The cutting wire operates at high temperatures. Keep hands clear during operation.
- **Emergency Stop**: Press ESC in the editor or send M0 command to immediately stop all motion.
- **Fire Hazard**: Never leave the machine unattended while cutting.
- **Ventilation**: Foam cutting produces fumes. Ensure adequate ventilation.

## Troubleshooting

### Motors not moving
- Check motor connections match the pin configuration
- Verify power supply can provide enough current (500mA per motor)
- Try M17 command to enable motors

### Inaccurate cuts
- Recalibrate steps/mm for each axis
- Check for mechanical backlash
- Ensure foam block is properly secured

### Serial connection issues
- Check the correct COM port is selected
- Verify baud rate is 115200
- Try unplugging and reconnecting the Arduino

## File Structure

```
├── firmware/
│   └── foam_cutter.ino      # Arduino firmware
├── runner/
│   ├── foam_cutter_runner.py # Python serial runner
│   └── requirements.txt
├── editor/
│   ├── main.js              # Electron main process
│   ├── renderer.js          # UI and Three.js rendering
│   ├── slicer.js            # STL/OBJ slicing
│   ├── toolpath.js          # G-code generation
│   ├── index.html           # UI layout
│   ├── styles.css           # Styling
│   ├── package.json
│   └── profiles/
│       └── airfoils.json    # Built-in wing profiles
└── README.md
```

## License

MIT
