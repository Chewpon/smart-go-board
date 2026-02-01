# Smart Go Board

An AI-powered tool that converts images of Go boards into SGF files and analyzes the best next moves using KataGo.

## Features
- **Image to SGF:** Upload a photo, get an SGF.
- **AI Analysis:** See Top-3 moves, win rates, and score leads.
- **Web Interface:** Simple, mobile-friendly UI.

## Installation

1. **Setup Environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Install PyTorch:**
   Follow instructions at [pytorch.org](https://pytorch.org/) to install the correct version for your system (CPU or CUDA).

3. **External Dependencies (Required):**
   This repository excludes large models and external libraries. You must set them up manually:

   *   **Image2SGF:**
       1.  Download or clone the `image2sgf` library.
       2.  Place it in a folder named `image2sgf_lib/` in the project root.
       3.  Ensure `board.pth` and `stone.pth` model files are inside `image2sgf_lib/`.

   *   **KataGo:**
       1.  Install KataGo (with CUDA support recommended) on your system.
       2.  Update `sgf_analyzer.py` variables (`KATAGO_BIN`, `MODEL_FILE`, `CONFIG_FILE`) to point to your KataGo installation.
       3.  (Default expects `../katago/katago-cuda`).

## Usage

1. **Start the Server:**
   ```bash
   python3 main.py
   ```

2. **Access the App:**
   Open your browser and go to `http://localhost:8000`

## Structure
- `main.py`: FastAPI backend.
- `image2sgf_lib/`: Computer Vision logic (PyTorch).
- `sgf_analyzer.py`: KataGo wrapper.
- `static/`: Frontend assets.
