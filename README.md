# Chess Master Robot

An autonomous, vision-powered chess-playing robotic system built using a **DoBot Magician** robotic arm, **OpenCV** for computer vision state detection, and the **Stockfish** chess engine.


![video_playing_chess](./docs/chess_video.gif)


---

##  Key Features
- **Computer Vision Pipeline:** Captures physical board states and applies **perspective warping** to isolate the 8x8 grid regardless of camera angle.
- **Dynamic Change Detection:** Compares pixel intensity deltas before and after a human move to automatically detect which square a piece moved from and to.
- **AI Game Logic:** Powered by `python-chess` and the **Stockfish Engine** to calculate optimal tactical counter-moves in real time.
- **Hardware Automation:** Coordinates the Dobot Magician arm using an IPC file-handshake mechanism to safely execute moves, pick up pieces using a suction tool, and handle piece captures.

---

## System Architecture & Workflow


This project features a decoupled architectural design split into two concurrent processes since they don't run with the same version of python that communicate via a lightweight **File-based Inter-Process Communication (IPC)** mechanism (`next_move.txt`).

1. **The Vision Brain (`chess_vision.py`):** Monitors the human player, processes the board image, detects the move, updates the virtual chess board, and invokes Stockfish. It writes the computer's counter-move into a synchronized text file.
2. **The Hardware Controller (`robot_control.py`):** Monitors the sync file, reads the calculated coordinates, translates algebraic chess notation (e.g., `e2e4`) into Cartesian steps `(X, Y, Z)`, and drives the physical arm.



---


## Computer Vision Pipeline

The vision subsystem processes board alterations dynamically to deduce the player's actions without relying on expensive sensory pieces.

### 1. Grid Calibration & Perspective Warping
Upon initialization, the region of interest (ROI) containing the 8x8 chessboard matrix is captured and mapped via 4-point perspective coordinates to generate a flattened, normalized view.


<img src="./docs/echiquier_avec_grille.jpg" width="400" alt="Grid Mapping Calibration">

### 2. State Differencing Mechanics
When the human user plays a turn, the system captures a frame **before** and **after** the movement. 

| Frame T-1 (Before Move) | Frame T (After Move) |
| :---: | :---: |
| <img src="./docs/avant.jpg" width="400" alt="Before state"> | <img src="./docs/apres.jpg" width="400" alt="After state">|

### 3. Binary Threshold & Move Extraction
By calculating the absolute pixel variance between states ($| \text{Frame}_{T-1} - \text{Frame}_T |$), a thresholded mask isolates the dynamic changes. The cells with the highest delta scores identify the piece's departure and arrival squares, which are then fed into the Stockfish engine core.

 <img src="./docs/diff_seuil.jpg" width="400" alt="Binary Mask Change Map">


## Installation & Setup

### 1. Prerequisites
- Windows OS (Required for DoBot native DLL libraries).
- Two separate Python environments :
    - [Python 3.5.0](https://www.python.org/downloads/release/python-350/) to run the legacy hardware controller (`robot_control.py`) .
    - A recent version of python to run (`chess_vision.py`) in my case I used [python 3.13.3](https://www.python.org/downloads/release/python-3133/)
    - A recent version of Python ([python 3.13.3](https://www.python.org/downloads/release/python-3133/) used in this setup) to run the AI and vision system (`chess_vision.py`).

- A USB connection to the DoBot Magician.

### 2. Clone and Install Dependencies
```bash
git clone [https://github.com/YOUR_USERNAME/chess-master-robot.git](https://github.com/YOUR_USERNAME/chess-master-robot.git)
cd chess-master-robot
pip install -r requirements.txt
```
### 3. Dependencies Installation
In your modern Python(3.13) environment terminal, install the required packages:
```bash
pip install opencv-python numpy python-chess
```

### 4. Setup the Chess Engine
1. Download the [Stockfish executable](https://stockfishchess.org/download/) for Windows.

2. Place the executable file inside the engine/ directory.



## How to Run
To run the system, open two terminal windows side by side to support the parallel execution architecture:

**1.Terminal 1(py 3.5) Run the Robot controller:**
```bash
python src/robot_control.py
```
Select Mode 5 (File Monitor Mode) from the menu. The robot will now standby and wait for incoming instructions.

**2. Terminal 2 (py 3.13) Run the Vision script :**
```bash
python src/chess_vision.py
```

**3. Play your chess move on the physical board, focus the OpenCV camera viewport, and hit SPACE. The vision subsystem processes the move, contacts Stockfish, writes the response to next_move.txt, and the physical arm completes its move sequence automatically.**



## Credits & Acknowledgments
The low-level DoBotArm.py API wrapper and driver integrations are built upon the initial starter repository [StarterGuide-Dobot-Magician-with-Python](https://github.com/SERLatBTH/StarterGuide-Dobot-Magician-with-Python).

