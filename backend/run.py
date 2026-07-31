import uvicorn
import os

if __name__ == "__main__":
    # Change to the backend directory to ensure relative paths (like the SQLite DB) work correctly
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        reload_excludes=["*.db", "*.db-wal", "*.db-shm"],
    )
