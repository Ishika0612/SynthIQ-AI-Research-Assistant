from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pymongo import MongoClient
from passlib.context import CryptContext
from jose import jwt
from pydantic import BaseModel
import logging

from SynthIQ.backend.pipeline import run_research_pipeline


# =========================
# APP
# =========================
app = FastAPI()

logging.basicConfig(level=logging.INFO)

# =========================
# CORS
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================
# MONGO
# =========================
client = MongoClient("mongodb://localhost:27017/")
db = client["AIhistory"]

users = db["users"]
history = db["history"]

# =========================
# AUTH
# =========================
SECRET = "secret123"
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_pass(p):
    return pwd.hash(p)

def verify_pass(p, h):
    return pwd.verify(p, h)

def create_token(data):
    return jwt.encode(data, SECRET, algorithm="HS256")

def get_user(request: Request):
    auth = request.headers.get("Authorization")

    if not auth or "Bearer" not in auth:
        raise HTTPException(401, "Login required")

    try:
        token = auth.split(" ")[1]
        payload = jwt.decode(token, SECRET, algorithms=["HS256"])
        return payload["email"]
    except:
        raise HTTPException(401, "Invalid token")

# =========================
# MODELS
# =========================
class Auth(BaseModel):
    email: str
    password: str

class Query(BaseModel):
    query: str

# =========================
# SIGNUP
# =========================
@app.post("/signup")
async def signup(data: Auth):

    if users.find_one({"email": data.email}):
        raise HTTPException(400, "User already exists")

    users.insert_one({
        "email": data.email,
        "password": hash_pass(data.password)
    })

    return {"msg": "Signup successful"}

# =========================
# LOGIN
# =========================
@app.post("/login")
async def login(data: Auth):

    user = users.find_one({"email": data.email})

    if not user or not verify_pass(data.password, user["password"]):
        raise HTTPException(401, "Invalid credentials")

    token = create_token({"email": data.email})

    return {"token": token}

# =========================
# RESEARCH (FIXED + SAFE)
# =========================
@app.post("/research")
async def research(data: Query, request: Request):

    email = get_user(request)
    query = data.query.strip()

    if not query:
        return {"success": False, "message": "Query empty"}

    logging.info(f"QUERY: {query}")

    result = run_research_pipeline(query)

    report = (result.get("report") or "").strip()
    feedback = (result.get("feedback") or "").strip()

     # 🔥 STEP 1: delete old same query
    history.delete_one({
        "email": email,
        "query": query
    })

    # ✅ SAVE HISTORY (IMPORTANT FIX)
    history.insert_one({
        "email": email,
        "query": query,
        "report": report,
        "feedback": feedback
    })

    return {
        "success": True,
        "query": query,
        "report": report,
        "feedback": feedback,
        "search_results": result.get("search_results", [])
    }

# =========================
# HISTORY
# =========================
@app.get("/history")
async def get_history(request: Request):

    email = get_user(request)

    data = list(history.find({"email": email}, {"_id": 0}))

    return data


@app.delete("/delete-history")
async def delete_history(data: dict, request: Request):

    email = get_user(request)
    query = data["query"]

    result = history.delete_one({
        "email": email,
        "query": query
    })

    if result.deleted_count == 0:
        return {"message": "Not found"}

    return {"message": "Deleted successfully"}