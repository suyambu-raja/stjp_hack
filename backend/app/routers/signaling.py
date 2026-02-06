import json
import asyncio
import aiohttp
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, status
from app.services.firebase_admin_service import get_current_user_ws

router = APIRouter()

GO_SERVICE_URL = "ws://localhost:8081/ws"

@router.websocket("/ws/signaling")
async def websocket_signaling(
    websocket: WebSocket, 
    token: str = Query(...),
    room_name: str = Query("default")
):
    """
    Signaling Proxy:
    1. Authenticates User via Firebase
    2. Connects to Go Media Service
    3. Proxies messages between Client and Go Service
    4. Logs session to Firestore
    """
    user = await get_current_user_ws(websocket, token)
    if not user:
        print("❌ Unauthorized Signaling Attempt")
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    user_id = user['uid']
    print(f"✅ Signaling: User {user_id} joined room '{room_name}'")

    # TODO: Log JOIN event to Firestore here
    # firestore_db.collection('sessions').add({...})

    # Connect to Go Media Service (Pion)
    try:
        async with aiohttp.ClientSession() as session:
            async with session.ws_connect(GO_SERVICE_URL) as go_ws:
                
                # Producer: Client -> Go
                async def forward_to_go():
                    try:
                        while True:
                            data = await websocket.receive_text()
                            # You could validate or log message here
                            # print(f"-> Sending to Go: {data[:50]}...")
                            await go_ws.send_str(data)
                    except WebSocketDisconnect:
                        print("Client disconnected")
                    except Exception as e:
                        print(f"Error forwarding to Go: {e}")

                # Consumer: Go -> Client
                async def forward_to_client():
                    try:
                        async for msg in go_ws:
                            if msg.type == aiohttp.WSMsgType.TEXT:
                                # print(f"<- Received from Go: {msg.data[:50]}...")
                                await websocket.send_text(msg.data)
                            elif msg.type == aiohttp.WSMsgType.CLOSED:
                                break
                            elif msg.type == aiohttp.WSMsgType.ERROR:
                                break
                    except Exception as e:
                        print(f"Error forwarding to Client: {e}")

                # Run both tasks
                done, pending = await asyncio.wait(
                    [forward_to_go(), forward_to_client()],
                    return_when=asyncio.FIRST_COMPLETED,
                )

                for task in pending:
                    task.cancel()

    except Exception as e:
        print(f"❌ Could not connect to Go Media Service: {e}")
        await websocket.send_json({
            "type": "error",
            "message": "Media service unavailable"
        })
        await websocket.close()
