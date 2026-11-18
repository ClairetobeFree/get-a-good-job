"""启动入口：python run.py [--port 8765]。Electron 会传入端口；PyInstaller 打包也以此为入口。"""
import argparse

import uvicorn

from app.main import app

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    uvicorn.run(app, host="127.0.0.1", port=args.port, log_level="info")
