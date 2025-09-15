from fastapi import FastAPI, APIRouter, UploadFile, File, HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uuid
from datetime import datetime, timezone
import base64
import json
# from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
import io
from PIL import Image
import re
import hashlib

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Security
security = HTTPBearer(auto_error=False)

# Hardcoded user database - In production, this would be in MongoDB
USERS_DB = {
    "admin@airport.com": {
        "password": hashlib.sha256("admin123".encode()).hexdigest(),
        "role": "admin",
        "name": "Airport Administrator",
        "id": "admin-001"
    }
}

# Session storage - In production, this would be Redis or similar
ACTIVE_SESSIONS = {}

# Models
class LoginRequest(BaseModel):
    email: str
    password: str

class CreateUserRequest(BaseModel):
    email: str
    password: str
    name: str
    role: str = "user"

class User(BaseModel):
    id: str
    email: str
    name: str
    role: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class LoginResponse(BaseModel):
    user: User
    token: str
    message: str

class BaggageProfile(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    image_base64: str
    ai_features: Dict[str, Any]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "unclaimed"  # unclaimed, matched, returned
    location: str = "baggage_claim"
    uploaded_by: Optional[str] = None  # admin user ID - optional for backward compatibility

class BaggageProfileCreate(BaseModel):
    image_base64: str
    location: Optional[str] = "baggage_claim"

class PassengerReport(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    passenger_name: str
    contact_info: str
    description: str
    structured_features: Dict[str, Any]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: str = "open"  # open, matched, closed
    reported_by: Optional[str] = None  # user ID who created the report - optional for backward compatibility

class PassengerReportCreate(BaseModel):
    passenger_name: str
    contact_info: str
    description: str

class MatchResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    baggage_id: str
    report_id: str
    confidence_score: float
    match_factors: List[str]
    status: str = "pending_verification"  # pending_verification, verified, rejected
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    verified_by: Optional[str] = None

class VerificationRequest(BaseModel):
    match_id: str
    verified: bool
    verified_by: str
    notes: Optional[str] = None

# Authentication functions
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def create_session_token(user_id: str) -> str:
    token = str(uuid.uuid4())
    ACTIVE_SESSIONS[token] = {
        "user_id": user_id,
        "created_at": datetime.now(timezone.utc)
    }
    return token

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[Dict]:
    if not credentials:
        return None
    
    token = credentials.credentials
    session = ACTIVE_SESSIONS.get(token)
    
    if not session:
        return None
    
    user_id = session["user_id"]
    
    # Find user in hardcoded DB
    for email, user_data in USERS_DB.items():
        if user_data["id"] == user_id:
            return {
                "id": user_data["id"],
                "email": email,
                "name": user_data["name"],
                "role": user_data["role"]
            }
    
    return None

def require_auth(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict:
    user = get_current_user(credentials)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def require_admin(current_user: Dict = Depends(require_auth)) -> Dict:
    if current_user["role"] != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    return current_user

# Authentication endpoints
@api_router.post("/auth/login", response_model=LoginResponse)
async def login(login_data: LoginRequest):
    """User login endpoint"""
    email = login_data.email.lower()
    password_hash = hash_password(login_data.password)
    
    user_data = USERS_DB.get(email)
    if not user_data or user_data["password"] != password_hash:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    token = create_session_token(user_data["id"])
    
    user = User(
        id=user_data["id"],
        email=email,
        name=user_data["name"],
        role=user_data["role"]
    )
    
    return LoginResponse(
        user=user,
        token=token,
        message="Login successful"
    )

@api_router.post("/auth/logout")
async def logout(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """User logout endpoint"""
    if credentials and credentials.credentials in ACTIVE_SESSIONS:
        del ACTIVE_SESSIONS[credentials.credentials]
    return {"message": "Logged out successfully"}

@api_router.get("/auth/me")
async def get_current_user_info(current_user: Dict = Depends(require_auth)):
    """Get current user information"""
    return current_user

@api_router.post("/auth/create-user", response_model=User)
async def create_user(user_data: CreateUserRequest, admin_user: Dict = Depends(require_admin)):
    """Create a new user (admin only)"""
    email = user_data.email.lower()
    
    if email in USERS_DB:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already exists"
        )
    
    user_id = str(uuid.uuid4())
    USERS_DB[email] = {
        "password": hash_password(user_data.password),
        "role": user_data.role,
        "name": user_data.name,
        "id": user_id
    }
    
    return User(
        id=user_id,
        email=email,
        name=user_data.name,
        role=user_data.role
    )

@api_router.get("/auth/users", response_model=List[User])
async def get_all_users(admin_user: Dict = Depends(require_admin)):
    """Get all users (admin only)"""
    users = []
    for email, user_data in USERS_DB.items():
        users.append(User(
            id=user_data["id"],
            email=email,
            name=user_data["name"],
            role=user_data["role"]
        ))
    return users

# AI Feature Extraction (same as before)
async def extract_baggage_features(image_base64: str) -> Dict[str, Any]:
    """Extract features from baggage image using Gemini vision model"""
    try:
        # Initialize LLM chat with Gemini for vision analysis
        chat = LlmChat(
            api_key=os.environ.get('EMERGENT_LLM_KEY'),
            session_id=f"baggage_analysis_{uuid.uuid4()}",
            system_message="You are an expert baggage analyst. Analyze images and extract detailed features."
        ).with_model("gemini", "gemini-2.0-flash")
        
        # Create image content
        image_content = ImageContent(image_base64=image_base64)
        
        # Analysis prompt
        analysis_prompt = """
        Analyze this baggage image and extract the following features in JSON format:
        
        {
          "bag_type": "suitcase/backpack/duffel/briefcase/tote/other",
          "primary_color": "color name",
          "secondary_colors": ["list of additional colors"],
          "material": "hard-shell/soft-shell/fabric/leather/other",
          "size": "small/medium/large/extra-large",
          "brand": "brand name if visible or null",
          "distinctive_features": ["list of unique features like stickers, ribbons, damage, etc."],
          "text_visible": ["any text, names, tags visible"],
          "handles_straps": "description of handles/straps",
          "wheels": "number of wheels or none",
          "zippers_fasteners": "description of zippers/fasteners",
          "wear_condition": "new/good/worn/damaged",
          "unique_identifiers": ["very distinctive features that make this bag unique"],
          "overall_description": "comprehensive description of the bag"
        }
        
        Be as detailed and accurate as possible. If you can't determine something, use null or "unknown".
        """
        
        user_message = UserMessage(
            text=analysis_prompt,
            file_contents=[image_content]
        )
        
        response = await chat.send_message(user_message)
        
        # Extract JSON from response
        try:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                features = json.loads(json_match.group())
            else:
                features = {
                    "analysis_text": response,
                    "bag_type": "unknown",
                    "primary_color": "unknown",
                    "overall_description": response[:500]
                }
        except json.JSONDecodeError:
            features = {
                "analysis_text": response,
                "bag_type": "unknown", 
                "primary_color": "unknown",
                "overall_description": response[:500]
            }
            
        return features
        
    except Exception as e:
        logging.error(f"Error extracting features: {str(e)}")
        return {"error": str(e), "analysis_text": "Failed to analyze image"}

# Matching Algorithm (same as before)
def calculate_match_score(baggage_features: Dict[str, Any], report_features: Dict[str, Any]) -> tuple[float, List[str]]:
    """Calculate match score between baggage and report features"""
    score = 0.0
    max_score = 100.0
    match_factors = []
    
    # High confidence matches (40 points total)
    if baggage_features.get("text_visible") and report_features.get("text_visible"):
        common_text = set(baggage_features["text_visible"]) & set(report_features["text_visible"])
        if common_text:
            score += 25
            match_factors.append(f"Matching text: {list(common_text)}")
    
    if baggage_features.get("unique_identifiers") and report_features.get("unique_identifiers"):
        common_unique = set(baggage_features["unique_identifiers"]) & set(report_features["unique_identifiers"])
        if common_unique:
            score += 15
            match_factors.append(f"Unique identifiers: {list(common_unique)}")
    
    # Medium confidence matches (35 points total)
    if baggage_features.get("brand") and report_features.get("brand"):
        if baggage_features["brand"].lower() == report_features["brand"].lower():
            score += 15
            match_factors.append(f"Brand match: {baggage_features['brand']}")
    
    if baggage_features.get("primary_color") and report_features.get("primary_color"):
        if baggage_features["primary_color"].lower() == report_features["primary_color"].lower():
            score += 10
            match_factors.append(f"Color match: {baggage_features['primary_color']}")
    
    if baggage_features.get("bag_type") and report_features.get("bag_type"):
        if baggage_features["bag_type"].lower() == report_features["bag_type"].lower():
            score += 10
            match_factors.append(f"Type match: {baggage_features['bag_type']}")
    
    # Low confidence matches (25 points total)
    if baggage_features.get("size") and report_features.get("size"):
        if baggage_features["size"].lower() == report_features["size"].lower():
            score += 5
            match_factors.append(f"Size match: {baggage_features['size']}")
    
    if baggage_features.get("material") and report_features.get("material"):
        if baggage_features["material"].lower() == report_features["material"].lower():
            score += 5
            match_factors.append(f"Material match: {baggage_features['material']}")
    
    # Distinctive features matching
    if baggage_features.get("distinctive_features") and report_features.get("distinctive_features"):
        common_features = set(str(f).lower() for f in baggage_features["distinctive_features"]) & \
                         set(str(f).lower() for f in report_features["distinctive_features"])
        if common_features:
            score += min(15, len(common_features) * 5)
            match_factors.append(f"Common features: {list(common_features)}")
    
    return min(score, max_score), match_factors

async def parse_passenger_description(description: str) -> Dict[str, Any]:
    """Parse free-text passenger description into structured features using AI"""
    try:
        chat = LlmChat(
            api_key=os.environ.get('EMERGENT_LLM_KEY'),
            session_id=f"description_parsing_{uuid.uuid4()}",
            system_message="You are an expert at parsing luggage descriptions into structured data."
        ).with_model("gemini", "gemini-2.0-flash")
        
        parsing_prompt = f"""
        Parse this luggage description into structured JSON format:
        
        Description: "{description}"
        
        Extract to this JSON structure:
        {{
          "bag_type": "suitcase/backpack/duffel/briefcase/tote/other",
          "primary_color": "color name",
          "secondary_colors": ["list of additional colors"],
          "material": "hard-shell/soft-shell/fabric/leather/other",
          "size": "small/medium/large/extra-large", 
          "brand": "brand name if mentioned or null",
          "distinctive_features": ["list of unique features mentioned"],
          "text_visible": ["any text, names, stickers mentioned"],
          "handles_straps": "description if mentioned",
          "wheels": "number of wheels or none",
          "wear_condition": "new/good/worn/damaged",
          "unique_identifiers": ["very distinctive features"],
          "keywords": ["all relevant keywords from description"]
        }}
        
        Extract only what is explicitly mentioned. Use null for unknown values.
        """
        
        user_message = UserMessage(text=parsing_prompt)
        response = await chat.send_message(user_message)
        
        # Extract JSON from response
        try:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                features = json.loads(json_match.group())
            else:
                features = {
                    "description_text": description,
                    "keywords": description.lower().split(),
                    "bag_type": "unknown",
                    "primary_color": "unknown"
                }
        except json.JSONDecodeError:
            features = {
                "description_text": description,
                "keywords": description.lower().split(),
                "bag_type": "unknown",
                "primary_color": "unknown"
            }
            
        return features
        
    except Exception as e:
        logging.error(f"Error parsing description: {str(e)}")
        return {"description_text": description, "error": str(e)}

# Protected API Endpoints
@api_router.post("/baggage/upload", response_model=BaggageProfile)
async def upload_baggage_image(
    file: UploadFile = File(...), 
    location: str = "baggage_claim",
    admin_user: Dict = Depends(require_admin)
):
    """Upload and process baggage image (admin only)"""
    try:
        # Read and validate image
        contents = await file.read()
        
        # Convert to base64
        image_base64 = base64.b64encode(contents).decode('utf-8')
        
        # Extract AI features
        ai_features = await extract_baggage_features(image_base64)
        
        # Create baggage profile
        baggage_profile = BaggageProfile(
            image_base64=image_base64,
            ai_features=ai_features,
            location=location,
            uploaded_by=admin_user["id"]
        )
        
        # Store in database
        baggage_dict = baggage_profile.dict()
        baggage_dict['timestamp'] = baggage_dict['timestamp'].isoformat()
        await db.baggage_profiles.insert_one(baggage_dict)
        
        return baggage_profile
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing image: {str(e)}")

@api_router.post("/reports", response_model=PassengerReport) 
async def create_passenger_report(
    report: PassengerReportCreate,
    current_user: Dict = Depends(require_auth)
):
    """Create a passenger loss report (authenticated users only)"""
    try:
        # Parse description into structured features
        structured_features = await parse_passenger_description(report.description)
        
        # Create passenger report
        passenger_report = PassengerReport(
            passenger_name=report.passenger_name,
            contact_info=report.contact_info,
            description=report.description,
            structured_features=structured_features,
            reported_by=current_user["id"]
        )
        
        # Store in database
        report_dict = passenger_report.dict()
        report_dict['timestamp'] = report_dict['timestamp'].isoformat()
        await db.passenger_reports.insert_one(report_dict)
        
        return passenger_report
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error creating report: {str(e)}")

@api_router.get("/reports/{report_id}/matches", response_model=List[Dict[str, Any]])
async def find_matches_for_report(report_id: str, current_user: Dict = Depends(require_auth)):
    """Find potential matches for a passenger report"""
    try:
        # Get the report
        report = await db.passenger_reports.find_one({"id": report_id})
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Check if user can access this report (owner or admin)
        if current_user["role"] != "admin" and report["reported_by"] != current_user["id"]:
            raise HTTPException(status_code=403, detail="Access denied")
        
        # Get all unclaimed baggage
        baggage_items = await db.baggage_profiles.find({"status": "unclaimed"}).to_list(None)
        
        matches = []
        for baggage in baggage_items:
            score, factors = calculate_match_score(baggage["ai_features"], report["structured_features"])
            
            if score > 20:  # Minimum threshold
                match_result = {
                    "baggage_id": baggage["id"],
                    "baggage_image": baggage["image_base64"],
                    "confidence_score": score,
                    "match_factors": factors,
                    "baggage_features": baggage["ai_features"],
                    "location": baggage.get("location", "unknown")
                }
                matches.append(match_result)
        
        # Sort by confidence score
        matches.sort(key=lambda x: x["confidence_score"], reverse=True)
        
        return matches
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error finding matches: {str(e)}")

@api_router.post("/matches/verify", response_model=MatchResult)
async def verify_match(
    verification: VerificationRequest,
    admin_user: Dict = Depends(require_admin)
):
    """Verify a match between baggage and report (admin only)"""
    try:
        # Create match record
        match_result = MatchResult(
            id=verification.match_id,
            baggage_id="",  # Will be set from context
            report_id="",   # Will be set from context  
            confidence_score=0.0,  # Will be set from context
            match_factors=[],  # Will be set from context
            status="verified" if verification.verified else "rejected",
            verified_by=admin_user["id"]
        )
        
        # Store in database
        match_dict = match_result.dict()
        match_dict['timestamp'] = match_dict['timestamp'].isoformat()
        await db.matches.insert_one(match_dict)
        
        return match_result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error verifying match: {str(e)}")

@api_router.get("/baggage", response_model=List[BaggageProfile])
async def get_all_baggage(admin_user: Dict = Depends(require_admin)):
    """Get all baggage profiles (admin only)"""
    try:
        baggage_items = await db.baggage_profiles.find().to_list(None)
        result = []
        for item in baggage_items:
            if isinstance(item.get('timestamp'), str):
                item['timestamp'] = datetime.fromisoformat(item['timestamp'])
            result.append(BaggageProfile(**item))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching baggage: {str(e)}")

@api_router.get("/reports", response_model=List[PassengerReport])
async def get_all_reports(current_user: Dict = Depends(require_auth)):
    """Get passenger reports (own reports for users, all for admin)"""
    try:
        if current_user["role"] == "admin":
            # Admin can see all reports
            reports = await db.passenger_reports.find().to_list(None)
        else:
            # Users can only see their own reports
            reports = await db.passenger_reports.find({"reported_by": current_user["id"]}).to_list(None)
        
        result = []
        for report in reports:
            if isinstance(report.get('timestamp'), str):
                report['timestamp'] = datetime.fromisoformat(report['timestamp'])
            result.append(PassengerReport(**report))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching reports: {str(e)}")

# Public endpoints
@api_router.get("/")
async def root():
    return {"message": "AI Baggage Matching System - Authentication Required"}

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()