"""
EchoLive Backend Server Entry Point

Run with: python run.py
Or with uvicorn: uvicorn app.main:app --reload
"""

import uvicorn
from app.core import get_settings


def main():
    """Start the EchoLive backend server."""
    settings = get_settings()
    
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level="info"
    )


if __name__ == "__main__":
    main()
