import uvicorn
from src.app import app
from src.config import ensure_dirs

if __name__ == "__main__":
    ensure_dirs()
    uvicorn.run(app, host="0.0.0.0", port=8000)