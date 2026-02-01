import os
import sys
import io
import uvicorn
from fastapi import FastAPI, File, UploadFile, Depends, HTTPException, Form
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from typing import Optional
from PIL import Image

# Add image2sgf_lib to path
sys.path.append(os.path.join(os.path.dirname(__file__), "image2sgf_lib"))

try:
    from img2sgf.model import get_board_model, get_stone_model
    from img2sgf.tools import get_board_image, classifier_board, get_sgf
    
    # Initialize models
    print("Loading AI models...")
    BOARD_MODEL_PATH = os.path.join("image2sgf_lib", "board.pth")
    STONE_MODEL_PATH = os.path.join("image2sgf_lib", "stone.pth")
    
    board_model = get_board_model(BOARD_MODEL_PATH)
    board_model.eval()
    stone_model = get_stone_model(STONE_MODEL_PATH)
    stone_model.eval()
    print("AI models loaded successfully.")
    
except Exception as e:
    print(f"Error loading models: {e}")
    board_model = None
    stone_model = None

# Local imports
import auth_utils
from session_manager import verify_session, create_session, SessionData

app = FastAPI(title="Smart Go Board")

# CORS (Allow all for local dev)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static Files
if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

import sgf_analyzer

# Auth credentials
USERNAME, PASSWORD = auth_utils.get_credentials()

@app.get("/")
async def read_root():
    # Serve index.html if it exists
    if os.path.exists("static/index.html"):
        return FileResponse("static/index.html")
    return {"message": "Smart Go Board API is running. Static files not found."}

@app.post("/login")
async def login(data: dict):
    """Simple session-based login"""
    u = data.get("username")
    p = data.get("password")
    if u == USERNAME and p == PASSWORD:
        token = create_session(u)
        return {"token": token}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/verify_token")
async def verify_token_endpoint(token: str = Depends(verify_session)):
    """Check if token is valid"""
    return {"status": "valid"}

@app.post("/img2sgf")
async def img2sgf_endpoint(
    file: UploadFile = File(...),
    player: Optional[str] = Form(None),
    token: str = Depends(verify_session)
):
    """
    Upload an image (JPG/PNG) and get an SGF.
    """
    if board_model is None or stone_model is None:
        raise HTTPException(status_code=500, detail="AI models not loaded.")

    try:
        # Read image
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
        
        # 1. Detect Board
        try:
            _img, _, scores = get_board_image(board_model, image)
            
            # Retry logic if confidence is low (mimics img2sgf.py)
            if min(scores) < 0.7:
                try:
                    _img0, boxes0, scores0 = get_board_image(board_model, _img)
                    if sum(scores0) > sum(scores):
                        _img = _img0
                except Exception as retry_err:
                    print(f"Retry detection failed (using original): {retry_err}")
        except Exception as detection_err:
            print(f"Board detection failed, trying direct classification: {detection_err}")
            # FALLBACK: If board detection fails, assume the image is already a cropped board
            from img2sgf.tools import DEFAULT_IMAGE_SIZE
            _img = image.resize((DEFAULT_IMAGE_SIZE, DEFAULT_IMAGE_SIZE), Image.LANCZOS)
        
        # 2. Classify Stones
        board = classifier_board(stone_model, _img)
        
        # 3. Generate SGF
        sgf_game = get_sgf(board)
        sgf_string = sgf_game.serialise().decode("utf-8")
        
        # 4. Analyze with KataGo
        try:
            top_moves = sgf_analyzer.get_top_moves(sgf_string, top_n=3, player=player)
            print(f"Top moves retrieved: {len(top_moves)}")
        except Exception as e:
            print(f"KataGo analysis failed: {e}")
            top_moves = []
        
        return {"sgf": sgf_string, "analysis": top_moves}

    except Exception as e:
        print(f"Error processing image: {e}")
        return JSONResponse(status_code=500, content={"error": str(e)})

if __name__ == "__main__":
    # Check for ngrok
    from dotenv import load_dotenv
    load_dotenv()
    
    if os.getenv("NGROK_AUTH_TOKEN"):
        try:
            from pyngrok import ngrok, conf
            conf.get_default().auth_token = os.getenv("NGROK_AUTH_TOKEN")
            public_url = ngrok.connect(8000).public_url
            print(f" * ngrok tunnel available at: {public_url}")
        except Exception as e:
            print(f" * ngrok error: {e}")

    uvicorn.run(app, host="0.0.0.0", port=8000)
