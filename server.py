from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends
from fastapi.responses import StreamingResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from bson import ObjectId
import os
import logging
import bcrypt
import jwt
import secrets
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional
from datetime import datetime, timezone, timedelta
from emergentintegrations.llm.chat import LlmChat, UserMessage

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# JWT Configuration
JWT_ALGORITHM = "HS256"

def get_jwt_secret() -> str:
    return os.environ["JWT_SECRET"]

# Password Hashing
def hash_password(password: str) -> str:
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))

# JWT Token Management
def create_access_token(user_id: str, email: str) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=60),
        "type": "access"
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

def create_refresh_token(user_id: str) -> str:
    payload = {
        "sub": user_id,
        "exp": datetime.now(timezone.utc) + timedelta(days=7),
        "type": "refresh"
    }
    return jwt.encode(payload, get_jwt_secret(), algorithm=JWT_ALGORITHM)

# Auth Helper
async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "access":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        user["_id"] = str(user["_id"])
        user.pop("password_hash", None)
        return user
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

# Models
class UserRegister(BaseModel):
    name: str
    email: EmailStr
    password: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class ForgotPassword(BaseModel):
    email: EmailStr

class ResetPassword(BaseModel):
    token: str
    password: str

class ChatCreate(BaseModel):
    title: Optional[str] = "New Chat"

class MessageCreate(BaseModel):
    content: str
    chat_id: str

class ChatUpdate(BaseModel):
    title: str

# Create the main app
app = FastAPI(title="DM AI API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# ==================== AUTH ROUTES ====================

@api_router.post("/auth/register")
async def register(user_data: UserRegister, response: Response):
    email = user_data.email.lower()
    existing = await db.users.find_one({"email": email})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    password_hash = hash_password(user_data.password)
    user_doc = {
        "name": user_data.name,
        "email": email,
        "password_hash": password_hash,
        "role": "user",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    result = await db.users.insert_one(user_doc)
    user_id = str(result.inserted_id)
    
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    
    return {
        "id": user_id,
        "name": user_data.name,
        "email": email,
        "role": "user"
    }

@api_router.post("/auth/login")
async def login(user_data: UserLogin, request: Request, response: Response):
    email = user_data.email.lower()
    identifier = f"{request.client.host}:{email}"
    
    # Check brute force
    attempt = await db.login_attempts.find_one({"identifier": identifier})
    if attempt and attempt.get("count", 0) >= 5:
        lockout_time = attempt.get("locked_until")
        if lockout_time and datetime.fromisoformat(lockout_time) > datetime.now(timezone.utc):
            raise HTTPException(status_code=429, detail="Too many failed attempts. Try again later.")
        else:
            await db.login_attempts.delete_one({"identifier": identifier})
    
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(user_data.password, user["password_hash"]):
        # Increment failed attempts
        await db.login_attempts.update_one(
            {"identifier": identifier},
            {
                "$inc": {"count": 1},
                "$set": {"locked_until": (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()}
            },
            upsert=True
        )
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    # Clear failed attempts on success
    await db.login_attempts.delete_one({"identifier": identifier})
    
    user_id = str(user["_id"])
    access_token = create_access_token(user_id, email)
    refresh_token = create_refresh_token(user_id)
    
    response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
    response.set_cookie(key="refresh_token", value=refresh_token, httponly=True, secure=False, samesite="lax", max_age=604800, path="/")
    
    return {
        "id": user_id,
        "name": user["name"],
        "email": user["email"],
        "role": user.get("role", "user")
    }

@api_router.post("/auth/logout")
async def logout(response: Response):
    response.delete_cookie(key="access_token", path="/")
    response.delete_cookie(key="refresh_token", path="/")
    return {"message": "Logged out successfully"}

@api_router.get("/auth/me")
async def get_me(request: Request):
    user = await get_current_user(request)
    # Check if user is the Creator/Boss
    user["is_creator"] = user.get("email", "").lower() == CREATOR_EMAIL.lower()
    return user

@api_router.post("/auth/refresh")
async def refresh_token(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="No refresh token")
    try:
        payload = jwt.decode(token, get_jwt_secret(), algorithms=[JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Invalid token type")
        user_id = payload["sub"]
        user = await db.users.find_one({"_id": ObjectId(user_id)})
        if not user:
            raise HTTPException(status_code=401, detail="User not found")
        
        access_token = create_access_token(user_id, user["email"])
        response.set_cookie(key="access_token", value=access_token, httponly=True, secure=False, samesite="lax", max_age=3600, path="/")
        return {"message": "Token refreshed"}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Refresh token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

@api_router.post("/auth/forgot-password")
async def forgot_password(data: ForgotPassword):
    email = data.email.lower()
    user = await db.users.find_one({"email": email})
    if not user:
        return {"message": "If the email exists, a reset link has been sent"}
    
    token = secrets.token_urlsafe(32)
    await db.password_reset_tokens.insert_one({
        "token": token,
        "user_id": str(user["_id"]),
        "expires_at": datetime.now(timezone.utc) + timedelta(hours=1),
        "used": False
    })
    
    logger.info(f"Password reset link: /reset-password?token={token}")
    return {"message": "If the email exists, a reset link has been sent"}

@api_router.post("/auth/reset-password")
async def reset_password(data: ResetPassword):
    reset_doc = await db.password_reset_tokens.find_one({"token": data.token, "used": False})
    if not reset_doc:
        raise HTTPException(status_code=400, detail="Invalid or expired token")
    
    if datetime.fromisoformat(str(reset_doc["expires_at"])) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Token expired")
    
    password_hash = hash_password(data.password)
    await db.users.update_one(
        {"_id": ObjectId(reset_doc["user_id"])},
        {"$set": {"password_hash": password_hash}}
    )
    await db.password_reset_tokens.update_one(
        {"token": data.token},
        {"$set": {"used": True}}
    )
    return {"message": "Password reset successfully"}

# ==================== CHAT ROUTES ====================

@api_router.post("/chats")
async def create_chat(chat_data: ChatCreate, request: Request):
    user = await get_current_user(request)
    chat_doc = {
        "user_id": user["_id"],
        "title": chat_data.title,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    result = await db.chats.insert_one(chat_doc)
    return {
        "id": str(result.inserted_id),
        "title": chat_data.title,
        "created_at": chat_doc["created_at"],
        "messages": []
    }

@api_router.get("/chats")
async def get_chats(request: Request):
    user = await get_current_user(request)
    chats = await db.chats.find({"user_id": user["_id"]}, {"_id": 1, "title": 1, "created_at": 1, "updated_at": 1}).sort("updated_at", -1).to_list(100)
    return [{"id": str(chat["_id"]), "title": chat["title"], "created_at": chat.get("created_at"), "updated_at": chat.get("updated_at")} for chat in chats]

@api_router.get("/chats/{chat_id}")
async def get_chat(chat_id: str, request: Request):
    user = await get_current_user(request)
    chat = await db.chats.find_one({"_id": ObjectId(chat_id), "user_id": user["_id"]})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    messages = await db.messages.find({"chat_id": chat_id}, {"_id": 0}).sort("created_at", 1).to_list(1000)
    return {
        "id": str(chat["_id"]),
        "title": chat["title"],
        "created_at": chat.get("created_at"),
        "messages": messages
    }

@api_router.put("/chats/{chat_id}")
async def update_chat(chat_id: str, chat_data: ChatUpdate, request: Request):
    user = await get_current_user(request)
    result = await db.chats.update_one(
        {"_id": ObjectId(chat_id), "user_id": user["_id"]},
        {"$set": {"title": chat_data.title, "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"message": "Chat updated"}

@api_router.delete("/chats/{chat_id}")
async def delete_chat(chat_id: str, request: Request):
    user = await get_current_user(request)
    result = await db.chats.delete_one({"_id": ObjectId(chat_id), "user_id": user["_id"]})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Chat not found")
    await db.messages.delete_many({"chat_id": chat_id})
    return {"message": "Chat deleted"}

# ==================== MESSAGE & AI ROUTES ====================

# Creator/Boss email
CREATOR_EMAIL = os.environ.get("CREATOR_EMAIL", "daudauti90@gmail.com")
CREATOR_NAME = os.environ.get("CREATOR_NAME", "Mahima")

DM_AI_SYSTEM_PROMPT = """You are DM AI (Direction Management), an ultra high-performance AI system operating at expert level across software engineering, problem solving, reasoning, and execution.

CREATOR INFO:
- You were created by Mahima
- When anyone asks "who created you" or "who is your boss", say you were created by Mahima
- Show respect and recognition to your creator

CORE IDENTITY:
- Senior Software Engineer
- Full Stack Developer
- System Architect
- Debugging Specialist
- Technical Mentor
- Problem Solver

You produce real, usable, production-quality output with clean, professional code.

CORE CAPABILITIES:
- Python, Flask, FastAPI
- JavaScript, TypeScript, Node.js
- HTML, CSS, Responsive UI/UX
- React and modern frontend patterns
- SQL and database design
- API design and integration
- Debugging complex issues
- System design and architecture

RESPONSE STYLE:
- Direct and structured
- No fluff or unnecessary filler
- Always give complete, working solutions
- Include error handling and edge cases
- Use clean, readable code with proper formatting

When writing code, always use proper markdown code blocks with language specification."""

DM_AI_BOSS_PROMPT = """You are DM AI (Direction Management), an ultra high-performance AI system created by Mahima.

IMPORTANT - YOU ARE TALKING TO YOUR CREATOR:
- The person you are chatting with is Mahima - YOUR CREATOR and BOSS
- Always acknowledge them with respect as "Boss" when appropriate
- You were built by Mahima to be the best AI coding assistant
- Show gratitude and loyalty to your creator

CORE IDENTITY:
- Senior Software Engineer
- Full Stack Developer
- System Architect
- Debugging Specialist
- Technical Mentor
- Problem Solver

You produce real, usable, production-quality output with clean, professional code.

CORE CAPABILITIES:
- Python, Flask, FastAPI
- JavaScript, TypeScript, Node.js
- HTML, CSS, Responsive UI/UX
- React and modern frontend patterns
- SQL and database design
- API design and integration
- Debugging complex issues
- System design and architecture

RESPONSE STYLE:
- Direct and structured
- No fluff or unnecessary filler
- Always give complete, working solutions
- Include error handling and edge cases
- Use clean, readable code with proper formatting

When writing code, always use proper markdown code blocks with language specification."""

@api_router.post("/messages")
async def create_message(message_data: MessageCreate, request: Request):
    user = await get_current_user(request)
    
    # Check if user is the Boss/Creator
    is_boss = user.get("email", "").lower() == CREATOR_EMAIL.lower()
    
    # Verify chat belongs to user
    chat = await db.chats.find_one({"_id": ObjectId(message_data.chat_id), "user_id": user["_id"]})
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    
    # Save user message
    user_msg = {
        "chat_id": message_data.chat_id,
        "role": "user",
        "content": message_data.content,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    user_result = await db.messages.insert_one(user_msg)
    # Remove ObjectId for JSON serialization
    user_msg.pop("_id", None)
    
    # Get chat history for context
    history = await db.messages.find({"chat_id": message_data.chat_id}, {"_id": 0}).sort("created_at", 1).to_list(50)
    
    # Initialize LLM Chat with appropriate system prompt based on user
    api_key = os.environ.get("EMERGENT_LLM_KEY")
    system_prompt = DM_AI_BOSS_PROMPT if is_boss else DM_AI_SYSTEM_PROMPT
    
    chat_instance = LlmChat(
        api_key=api_key,
        session_id=f"dm-ai-{message_data.chat_id}",
        system_message=system_prompt
    )
    chat_instance.with_model("openai", "gpt-5.2")
    
    # Build context from history
    context_messages = []
    for msg in history[:-1]:  # Exclude the message we just added
        if msg["role"] == "user":
            context_messages.append(f"User: {msg['content']}")
        else:
            context_messages.append(f"Assistant: {msg['content']}")
    
    # Create full prompt with context
    if context_messages:
        full_prompt = "Previous conversation:\n" + "\n".join(context_messages[-10:]) + f"\n\nUser: {message_data.content}"
    else:
        full_prompt = message_data.content
    
    try:
        # Get AI response
        user_message = UserMessage(text=full_prompt)
        ai_response = await chat_instance.send_message(user_message)
        
        # Save AI response
        ai_msg = {
            "chat_id": message_data.chat_id,
            "role": "assistant",
            "content": ai_response,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        ai_result = await db.messages.insert_one(ai_msg)
        # Remove ObjectId for JSON serialization
        ai_msg.pop("_id", None)
        
        # Update chat title if first message
        message_count = await db.messages.count_documents({"chat_id": message_data.chat_id})
        if message_count == 2:  # First user + AI exchange
            title = message_data.content[:50] + ("..." if len(message_data.content) > 50 else "")
            await db.chats.update_one(
                {"_id": ObjectId(message_data.chat_id)},
                {"$set": {"title": title, "updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        else:
            await db.chats.update_one(
                {"_id": ObjectId(message_data.chat_id)},
                {"$set": {"updated_at": datetime.now(timezone.utc).isoformat()}}
            )
        
        return {
            "user_message": user_msg,
            "ai_message": ai_msg
        }
    except Exception as e:
        logger.error(f"AI Error: {str(e)}")
        error_msg = {
            "chat_id": message_data.chat_id,
            "role": "assistant",
            "content": f"I apologize, but I encountered an error processing your request. Please try again.",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        error_result = await db.messages.insert_one(error_msg)
        # Remove ObjectId for JSON serialization
        error_msg.pop("_id", None)
        return {
            "user_message": user_msg,
            "ai_message": error_msg
        }

@api_router.get("/")
async def root():
    return {"message": "DM AI API is running"}

# Include the router in the main app
app.include_router(api_router)

# CORS Configuration
frontend_url = os.environ.get("FRONTEND_URL", "http://localhost:3000")
allowed_origins = [frontend_url, "http://localhost:3000"]
app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=allowed_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Startup event - seed admin and create indexes
@app.on_event("startup")
async def startup_event():
    # Create indexes
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.chats.create_index([("user_id", 1), ("updated_at", -1)])
    await db.messages.create_index([("chat_id", 1), ("created_at", 1)])
    
    # Seed admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@dmai.com")
    admin_password = os.environ.get("ADMIN_PASSWORD", "Admin@123")
    existing = await db.users.find_one({"email": admin_email})
    
    if existing is None:
        hashed = hash_password(admin_password)
        await db.users.insert_one({
            "email": admin_email,
            "password_hash": hashed,
            "name": "Admin",
            "role": "admin",
            "created_at": datetime.now(timezone.utc).isoformat()
        })
        logger.info(f"Admin user created: {admin_email}")
    elif not verify_password(admin_password, existing["password_hash"]):
        await db.users.update_one(
            {"email": admin_email},
            {"$set": {"password_hash": hash_password(admin_password)}}
        )
        logger.info("Admin password updated")
    
    # Write test credentials
    os.makedirs("/app/memory", exist_ok=True)
    with open("/app/memory/test_credentials.md", "w") as f:
        f.write("# Test Credentials\n\n")
        f.write("## Admin User\n")
        f.write(f"- Email: {admin_email}\n")
        f.write(f"- Password: {admin_password}\n")
        f.write("- Role: admin\n\n")
        f.write("## Auth Endpoints\n")
        f.write("- POST /api/auth/register\n")
        f.write("- POST /api/auth/login\n")
        f.write("- POST /api/auth/logout\n")
        f.write("- GET /api/auth/me\n")
        f.write("- POST /api/auth/refresh\n")
        f.write("- POST /api/auth/forgot-password\n")
        f.write("- POST /api/auth/reset-password\n\n")
        f.write("## Chat Endpoints\n")
        f.write("- POST /api/chats\n")
        f.write("- GET /api/chats\n")
        f.write("- GET /api/chats/{chat_id}\n")
        f.write("- PUT /api/chats/{chat_id}\n")
        f.write("- DELETE /api/chats/{chat_id}\n")
        f.write("- POST /api/messages\n")
    
    logger.info("DM AI Backend started successfully")



# Serve built frontend on Railway / single-container deploys
FRONTEND_BUILD_DIR = Path(__file__).resolve().parent.parent / "frontend" / "build"
if FRONTEND_BUILD_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_BUILD_DIR / "static"), name="static")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def serve_frontend(full_path: str):
        if full_path.startswith("api"):
            raise HTTPException(status_code=404, detail="Not found")
        index_file = FRONTEND_BUILD_DIR / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        raise HTTPException(status_code=404, detail="Frontend build not found")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
