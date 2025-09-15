#!/usr/bin/env python3
"""
Comprehensive Backend Testing for AI Baggage Matching System
Tests all core API endpoints, AI integration, and database operations
"""

import requests
import json
import base64
import os
import time
from pathlib import Path
from PIL import Image
import io

# Configuration
BACKEND_URL = "https://lostluggage.preview.emergentagent.com/api"
TEST_TIMEOUT = 30

class BaggageTestSuite:
    def __init__(self):
        self.session = requests.Session()
        self.test_results = {
            "authentication_system": {"status": "unknown", "details": []},
            "role_based_access": {"status": "unknown", "details": []},
            "user_management": {"status": "unknown", "details": []},
            "protected_endpoints": {"status": "unknown", "details": []},
            "ai_feature_extraction": {"status": "unknown", "details": []},
            "image_upload": {"status": "unknown", "details": []},
            "passenger_reports": {"status": "unknown", "details": []},
            "matching_algorithm": {"status": "unknown", "details": []},
            "verification_system": {"status": "unknown", "details": []},
            "baggage_retrieval": {"status": "unknown", "details": []},
            "reports_retrieval": {"status": "unknown", "details": []},
        }
        self.created_baggage_ids = []
        self.created_report_ids = []
        self.admin_token = None
        self.user_token = None
        self.admin_user = None
        self.regular_user = None
        
    def test_authentication_system(self):
        """Test authentication endpoints: login, logout, me"""
        print("\n🔍 Testing Authentication System...")
        
        try:
            # Test 1: Admin Login
            print("  Testing admin login...")
            login_data = {
                "email": "admin@airport.com",
                "password": "admin123"
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/auth/login",
                json=login_data,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"Admin login failed: {response.status_code} - {response.text}")
                print(f"❌ Admin login failed: {response.status_code}")
                return False
            
            login_response = response.json()
            required_fields = ['user', 'token', 'message']
            missing_fields = [field for field in required_fields if field not in login_response]
            
            if missing_fields:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"Login response missing fields: {missing_fields}")
                print(f"❌ Login response missing fields: {missing_fields}")
                return False
            
            self.admin_token = login_response['token']
            self.admin_user = login_response['user']
            
            if self.admin_user['role'] != 'admin':
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"Expected admin role, got: {self.admin_user['role']}")
                print(f"❌ Expected admin role, got: {self.admin_user['role']}")
                return False
            
            print("✅ Admin login successful")
            
            # Test 2: Get current user info
            print("  Testing /auth/me endpoint...")
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(
                f"{BACKEND_URL}/auth/me",
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"/auth/me failed: {response.status_code}")
                print(f"❌ /auth/me failed: {response.status_code}")
                return False
            
            user_info = response.json()
            if user_info['id'] != self.admin_user['id']:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append("User info mismatch")
                print("❌ User info mismatch")
                return False
            
            print("✅ /auth/me working correctly")
            
            # Test 3: Invalid login
            print("  Testing invalid login...")
            invalid_login = {
                "email": "admin@airport.com",
                "password": "wrongpassword"
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/auth/login",
                json=invalid_login,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 401:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"Invalid login should return 401, got: {response.status_code}")
                print(f"❌ Invalid login should return 401, got: {response.status_code}")
                return False
            
            print("✅ Invalid login correctly rejected")
            
            # Test 4: Logout
            print("  Testing logout...")
            response = self.session.post(
                f"{BACKEND_URL}/auth/logout",
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"Logout failed: {response.status_code}")
                print(f"❌ Logout failed: {response.status_code}")
                return False
            
            print("✅ Logout successful")
            
            # Test 5: Access after logout should fail
            print("  Testing access after logout...")
            response = self.session.get(
                f"{BACKEND_URL}/auth/me",
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 401:
                self.test_results["authentication_system"]["status"] = "failed"
                self.test_results["authentication_system"]["details"].append(f"Access after logout should return 401, got: {response.status_code}")
                print(f"❌ Access after logout should return 401, got: {response.status_code}")
                return False
            
            print("✅ Access correctly denied after logout")
            
            # Re-login for subsequent tests
            response = self.session.post(
                f"{BACKEND_URL}/auth/login",
                json=login_data,
                timeout=TEST_TIMEOUT
            )
            self.admin_token = response.json()['token']
            
            self.test_results["authentication_system"]["status"] = "passed"
            self.test_results["authentication_system"]["details"].append("All authentication tests passed: login, logout, me, invalid credentials, token validation")
            print("✅ Authentication system working correctly")
            return True
            
        except Exception as e:
            error_msg = f"Authentication system error: {str(e)}"
            self.test_results["authentication_system"]["status"] = "failed"
            self.test_results["authentication_system"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_user_management_system(self):
        """Test user management endpoints (admin only)"""
        print("\n🔍 Testing User Management System...")
        
        if not self.admin_token:
            self.test_results["user_management"]["status"] = "failed"
            self.test_results["user_management"]["details"].append("No admin token available")
            print("❌ No admin token available")
            return False
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            # Test 1: Create a new user
            print("  Testing user creation...")
            new_user_data = {
                "email": "testuser@airport.com",
                "password": "testpass123",
                "name": "Test User",
                "role": "user"
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/auth/create-user",
                json=new_user_data,
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"User creation failed: {response.status_code} - {response.text}")
                print(f"❌ User creation failed: {response.status_code}")
                return False
            
            created_user = response.json()
            required_fields = ['id', 'email', 'name', 'role']
            missing_fields = [field for field in required_fields if field not in created_user]
            
            if missing_fields:
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"Created user missing fields: {missing_fields}")
                print(f"❌ Created user missing fields: {missing_fields}")
                return False
            
            if created_user['role'] != 'user':
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"Expected user role, got: {created_user['role']}")
                print(f"❌ Expected user role, got: {created_user['role']}")
                return False
            
            print("✅ User creation successful")
            
            # Test 2: Login with new user
            print("  Testing new user login...")
            user_login_data = {
                "email": "testuser@airport.com",
                "password": "testpass123"
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/auth/login",
                json=user_login_data,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"New user login failed: {response.status_code}")
                print(f"❌ New user login failed: {response.status_code}")
                return False
            
            user_login_response = response.json()
            self.user_token = user_login_response['token']
            self.regular_user = user_login_response['user']
            
            print("✅ New user login successful")
            
            # Test 3: Get all users (admin only)
            print("  Testing get all users...")
            response = self.session.get(
                f"{BACKEND_URL}/auth/users",
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"Get users failed: {response.status_code}")
                print(f"❌ Get users failed: {response.status_code}")
                return False
            
            users_list = response.json()
            if not isinstance(users_list, list):
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append("Users response is not a list")
                print("❌ Users response is not a list")
                return False
            
            if len(users_list) < 2:  # Should have at least admin and new user
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"Expected at least 2 users, got: {len(users_list)}")
                print(f"❌ Expected at least 2 users, got: {len(users_list)}")
                return False
            
            print(f"✅ Get users successful - found {len(users_list)} users")
            
            # Test 4: Duplicate user creation should fail
            print("  Testing duplicate user creation...")
            response = self.session.post(
                f"{BACKEND_URL}/auth/create-user",
                json=new_user_data,
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 400:
                self.test_results["user_management"]["status"] = "failed"
                self.test_results["user_management"]["details"].append(f"Duplicate user creation should return 400, got: {response.status_code}")
                print(f"❌ Duplicate user creation should return 400, got: {response.status_code}")
                return False
            
            print("✅ Duplicate user creation correctly rejected")
            
            self.test_results["user_management"]["status"] = "passed"
            self.test_results["user_management"]["details"].append("All user management tests passed: create user, login new user, get all users, duplicate prevention")
            print("✅ User management system working correctly")
            return True
            
        except Exception as e:
            error_msg = f"User management system error: {str(e)}"
            self.test_results["user_management"]["status"] = "failed"
            self.test_results["user_management"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_role_based_access_control(self):
        """Test role-based access control"""
        print("\n🔍 Testing Role-Based Access Control...")
        
        if not self.admin_token or not self.user_token:
            self.test_results["role_based_access"]["status"] = "failed"
            self.test_results["role_based_access"]["details"].append("Missing admin or user tokens")
            print("❌ Missing admin or user tokens")
            return False
        
        try:
            admin_headers = {"Authorization": f"Bearer {self.admin_token}"}
            user_headers = {"Authorization": f"Bearer {self.user_token}"}
            
            # Test 1: Admin-only endpoints - User should get 403
            print("  Testing admin-only endpoints with user token...")
            
            # Test GET /api/baggage (admin only)
            response = self.session.get(
                f"{BACKEND_URL}/baggage",
                headers=user_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 403:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"User access to /baggage should return 403, got: {response.status_code}")
                print(f"❌ User access to /baggage should return 403, got: {response.status_code}")
                return False
            
            print("✅ User correctly denied access to /baggage")
            
            # Test GET /api/auth/users (admin only)
            response = self.session.get(
                f"{BACKEND_URL}/auth/users",
                headers=user_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 403:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"User access to /auth/users should return 403, got: {response.status_code}")
                print(f"❌ User access to /auth/users should return 403, got: {response.status_code}")
                return False
            
            print("✅ User correctly denied access to /auth/users")
            
            # Test POST /api/auth/create-user (admin only)
            test_user_data = {
                "email": "another@test.com",
                "password": "test123",
                "name": "Another User",
                "role": "user"
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/auth/create-user",
                json=test_user_data,
                headers=user_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 403:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"User access to /auth/create-user should return 403, got: {response.status_code}")
                print(f"❌ User access to /auth/create-user should return 403, got: {response.status_code}")
                return False
            
            print("✅ User correctly denied access to /auth/create-user")
            
            # Test 2: Admin should have access to admin-only endpoints
            print("  Testing admin access to admin-only endpoints...")
            
            response = self.session.get(
                f"{BACKEND_URL}/baggage",
                headers=admin_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"Admin access to /baggage failed: {response.status_code}")
                print(f"❌ Admin access to /baggage failed: {response.status_code}")
                return False
            
            print("✅ Admin correctly granted access to /baggage")
            
            # Test 3: Both admin and user should access /reports but see different data
            print("  Testing /reports access control...")
            
            # User access to /reports
            response = self.session.get(
                f"{BACKEND_URL}/reports",
                headers=user_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"User access to /reports failed: {response.status_code}")
                print(f"❌ User access to /reports failed: {response.status_code}")
                return False
            
            user_reports = response.json()
            print(f"✅ User correctly granted access to /reports (sees {len(user_reports)} reports)")
            
            # Admin access to /reports
            response = self.session.get(
                f"{BACKEND_URL}/reports",
                headers=admin_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"Admin access to /reports failed: {response.status_code}")
                print(f"❌ Admin access to /reports failed: {response.status_code}")
                return False
            
            admin_reports = response.json()
            print(f"✅ Admin correctly granted access to /reports (sees {len(admin_reports)} reports)")
            
            # Test 4: User can create reports
            print("  Testing user can create reports...")
            
            report_data = {
                "passenger_name": "Jane Doe",
                "contact_info": "jane@example.com",
                "description": "Lost my black backpack with laptop inside"
            }
            
            response = self.session.post(
                f"{BACKEND_URL}/reports",
                json=report_data,
                headers=user_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code != 200:
                self.test_results["role_based_access"]["status"] = "failed"
                self.test_results["role_based_access"]["details"].append(f"User report creation failed: {response.status_code}")
                print(f"❌ User report creation failed: {response.status_code}")
                return False
            
            created_report = response.json()
            self.created_report_ids.append(created_report['id'])
            
            print("✅ User correctly allowed to create reports")
            
            self.test_results["role_based_access"]["status"] = "passed"
            self.test_results["role_based_access"]["details"].append("All role-based access tests passed: admin-only endpoints protected, user access controlled, report access differentiated")
            print("✅ Role-based access control working correctly")
            return True
            
        except Exception as e:
            error_msg = f"Role-based access control error: {str(e)}"
            self.test_results["role_based_access"]["status"] = "failed"
            self.test_results["role_based_access"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_protected_endpoints(self):
        """Test protected endpoints without authentication"""
        print("\n🔍 Testing Protected Endpoints (Unauthorized Access)...")
        
        try:
            # Test endpoints without any authentication
            protected_endpoints = [
                ("GET", "/auth/me"),
                ("POST", "/auth/logout"),
                ("GET", "/baggage"),
                ("POST", "/baggage/upload"),
                ("GET", "/reports"),
                ("POST", "/reports"),
                ("POST", "/matches/verify"),
                ("GET", "/auth/users"),
                ("POST", "/auth/create-user")
            ]
            
            unauthorized_count = 0
            
            for method, endpoint in protected_endpoints:
                print(f"  Testing {method} {endpoint} without auth...")
                
                if method == "GET":
                    response = self.session.get(f"{BACKEND_URL}{endpoint}", timeout=TEST_TIMEOUT)
                elif method == "POST":
                    response = self.session.post(f"{BACKEND_URL}{endpoint}", json={}, timeout=TEST_TIMEOUT)
                
                if response.status_code == 401:
                    unauthorized_count += 1
                    print(f"✅ {method} {endpoint} correctly returns 401")
                else:
                    print(f"❌ {method} {endpoint} should return 401, got: {response.status_code}")
            
            # Test with invalid token
            print("  Testing with invalid token...")
            invalid_headers = {"Authorization": "Bearer invalid_token_123"}
            
            response = self.session.get(
                f"{BACKEND_URL}/auth/me",
                headers=invalid_headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code == 401:
                unauthorized_count += 1
                print("✅ Invalid token correctly rejected")
            else:
                print(f"❌ Invalid token should return 401, got: {response.status_code}")
            
            if unauthorized_count >= len(protected_endpoints):
                self.test_results["protected_endpoints"]["status"] = "passed"
                self.test_results["protected_endpoints"]["details"].append(f"All {len(protected_endpoints)} protected endpoints correctly require authentication")
                print("✅ Protected endpoints working correctly")
                return True
            else:
                self.test_results["protected_endpoints"]["status"] = "failed"
                self.test_results["protected_endpoints"]["details"].append(f"Only {unauthorized_count}/{len(protected_endpoints)} endpoints properly protected")
                print(f"❌ Only {unauthorized_count}/{len(protected_endpoints)} endpoints properly protected")
                return False
            
        except Exception as e:
            error_msg = f"Protected endpoints test error: {str(e)}"
            self.test_results["protected_endpoints"]["status"] = "failed"
            self.test_results["protected_endpoints"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def create_test_image(self, color="blue", bag_type="suitcase"):
        """Create a simple test image for baggage testing"""
        # Create a simple colored rectangle as test image
        img = Image.new('RGB', (400, 300), color=color)
        
        # Add some text to make it look like a bag
        from PIL import ImageDraw, ImageFont
        draw = ImageDraw.Draw(img)
        try:
            # Try to use a default font
            font = ImageFont.load_default()
        except:
            font = None
            
        text = f"{bag_type.upper()}"
        if font:
            draw.text((50, 150), text, fill="white", font=font)
        else:
            draw.text((50, 150), text, fill="white")
            
        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG')
        img_bytes = buffer.getvalue()
        return base64.b64encode(img_bytes).decode('utf-8')

    def test_root_endpoint(self):
        """Test the root API endpoint"""
        print("🔍 Testing root endpoint...")
        try:
            response = self.session.get(f"{BACKEND_URL}/", timeout=TEST_TIMEOUT)
            if response.status_code == 200:
                data = response.json()
                if "message" in data:
                    print("✅ Root endpoint working")
                    return True
                else:
                    print("❌ Root endpoint missing message field")
                    return False
            else:
                print(f"❌ Root endpoint failed with status {response.status_code}")
                return False
        except Exception as e:
            print(f"❌ Root endpoint error: {str(e)}")
            return False

    def test_image_upload_endpoint(self):
        """Test POST /api/baggage/upload endpoint (admin only)"""
        print("\n🔍 Testing Image Upload Endpoint...")
        
        if not self.admin_token:
            self.test_results["image_upload"]["status"] = "failed"
            self.test_results["image_upload"]["details"].append("No admin token available")
            print("❌ No admin token available")
            return False
        
        try:
            # Create test image
            test_image_b64 = self.create_test_image("navy", "suitcase")
            
            # Create a proper multipart file upload
            # First convert base64 back to bytes for proper file upload
            img_bytes = base64.b64decode(test_image_b64)
            
            files = {
                'file': ('test_suitcase.jpg', io.BytesIO(img_bytes), 'image/jpeg')
            }
            data = {
                'location': 'terminal_a'
            }
            
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            response = self.session.post(
                f"{BACKEND_URL}/baggage/upload", 
                files=files,
                data=data,
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code == 200:
                baggage_data = response.json()
                
                # Validate response structure
                required_fields = ['id', 'image_base64', 'ai_features', 'timestamp', 'status', 'location', 'uploaded_by']
                missing_fields = [field for field in required_fields if field not in baggage_data]
                
                if missing_fields:
                    self.test_results["image_upload"]["status"] = "failed"
                    self.test_results["image_upload"]["details"].append(f"Missing fields: {missing_fields}")
                    print(f"❌ Image upload missing fields: {missing_fields}")
                    return False
                
                # Check AI features
                ai_features = baggage_data.get('ai_features', {})
                if not ai_features or 'error' in ai_features:
                    self.test_results["ai_feature_extraction"]["status"] = "failed"
                    self.test_results["ai_feature_extraction"]["details"].append(f"AI analysis failed: {ai_features}")
                    print(f"❌ AI feature extraction failed: {ai_features}")
                else:
                    self.test_results["ai_feature_extraction"]["status"] = "passed"
                    self.test_results["ai_feature_extraction"]["details"].append("AI successfully extracted features from image")
                    print("✅ AI feature extraction working")
                
                # Verify uploaded_by field
                if baggage_data['uploaded_by'] != self.admin_user['id']:
                    self.test_results["image_upload"]["status"] = "failed"
                    self.test_results["image_upload"]["details"].append(f"uploaded_by mismatch: expected {self.admin_user['id']}, got {baggage_data['uploaded_by']}")
                    print(f"❌ uploaded_by mismatch")
                    return False
                
                # Store baggage ID for later tests
                self.created_baggage_ids.append(baggage_data['id'])
                
                self.test_results["image_upload"]["status"] = "passed"
                self.test_results["image_upload"]["details"].append("Successfully uploaded and processed baggage image with admin authentication")
                print("✅ Image upload endpoint working with authentication")
                return True
                
            else:
                error_msg = f"Upload failed with status {response.status_code}: {response.text}"
                self.test_results["image_upload"]["status"] = "failed"
                self.test_results["image_upload"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Image upload error: {str(e)}"
            self.test_results["image_upload"]["status"] = "failed"
            self.test_results["image_upload"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_passenger_report_system(self):
        """Test POST /api/reports endpoint (authenticated users)"""
        print("\n🔍 Testing Passenger Report System...")
        
        if not self.user_token:
            self.test_results["passenger_reports"]["status"] = "failed"
            self.test_results["passenger_reports"]["details"].append("No user token available")
            print("❌ No user token available")
            return False
        
        try:
            # Test with realistic passenger report data
            report_data = {
                "passenger_name": "Sarah Johnson",
                "contact_info": "sarah.johnson@email.com, +1-555-0123",
                "description": "I lost my navy blue hard-shell suitcase with silver handles. It's a medium-sized Samsonite with a red luggage tag that says 'SJ'. There's a small scratch on the top corner and it has four wheels. Inside there are clothes and a laptop."
            }
            
            headers = {"Authorization": f"Bearer {self.user_token}"}
            
            response = self.session.post(
                f"{BACKEND_URL}/reports",
                json=report_data,
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code == 200:
                report_response = response.json()
                
                # Validate response structure
                required_fields = ['id', 'passenger_name', 'contact_info', 'description', 'structured_features', 'timestamp', 'status', 'reported_by']
                missing_fields = [field for field in required_fields if field not in report_response]
                
                if missing_fields:
                    self.test_results["passenger_reports"]["status"] = "failed"
                    self.test_results["passenger_reports"]["details"].append(f"Missing fields: {missing_fields}")
                    print(f"❌ Passenger report missing fields: {missing_fields}")
                    return False
                
                # Check structured features (NLP parsing)
                structured_features = report_response.get('structured_features', {})
                if not structured_features or 'error' in structured_features:
                    self.test_results["passenger_reports"]["status"] = "failed"
                    self.test_results["passenger_reports"]["details"].append(f"NLP parsing failed: {structured_features}")
                    print(f"❌ NLP parsing failed: {structured_features}")
                    return False
                
                # Verify reported_by field
                if report_response['reported_by'] != self.regular_user['id']:
                    self.test_results["passenger_reports"]["status"] = "failed"
                    self.test_results["passenger_reports"]["details"].append(f"reported_by mismatch: expected {self.regular_user['id']}, got {report_response['reported_by']}")
                    print(f"❌ reported_by mismatch")
                    return False
                
                # Store report ID for matching tests
                self.created_report_ids.append(report_response['id'])
                
                self.test_results["passenger_reports"]["status"] = "passed"
                self.test_results["passenger_reports"]["details"].append("Successfully created passenger report with NLP parsing and user authentication")
                print("✅ Passenger report system working with authentication")
                return True
                
            else:
                error_msg = f"Report creation failed with status {response.status_code}: {response.text}"
                self.test_results["passenger_reports"]["status"] = "failed"
                self.test_results["passenger_reports"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Passenger report error: {str(e)}"
            self.test_results["passenger_reports"]["status"] = "failed"
            self.test_results["passenger_reports"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_matching_algorithm(self):
        """Test GET /api/reports/{report_id}/matches endpoint (authenticated users)"""
        print("\n🔍 Testing Matching Algorithm...")
        
        if not self.created_report_ids:
            error_msg = "No report IDs available for matching test"
            self.test_results["matching_algorithm"]["status"] = "failed"
            self.test_results["matching_algorithm"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False
        
        if not self.user_token:
            error_msg = "No user token available for matching test"
            self.test_results["matching_algorithm"]["status"] = "failed"
            self.test_results["matching_algorithm"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False
        
        try:
            report_id = self.created_report_ids[0]
            headers = {"Authorization": f"Bearer {self.user_token}"}
            
            response = self.session.get(
                f"{BACKEND_URL}/reports/{report_id}/matches",
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code == 200:
                matches = response.json()
                
                # Validate response is a list
                if not isinstance(matches, list):
                    self.test_results["matching_algorithm"]["status"] = "failed"
                    self.test_results["matching_algorithm"]["details"].append("Matches response is not a list")
                    print("❌ Matches response is not a list")
                    return False
                
                # If we have matches, validate structure
                if matches:
                    match = matches[0]
                    required_fields = ['baggage_id', 'confidence_score', 'match_factors']
                    missing_fields = [field for field in required_fields if field not in match]
                    
                    if missing_fields:
                        self.test_results["matching_algorithm"]["status"] = "failed"
                        self.test_results["matching_algorithm"]["details"].append(f"Match missing fields: {missing_fields}")
                        print(f"❌ Match missing fields: {missing_fields}")
                        return False
                    
                    # Validate confidence score
                    confidence = match.get('confidence_score', 0)
                    if not isinstance(confidence, (int, float)) or confidence < 0 or confidence > 100:
                        self.test_results["matching_algorithm"]["status"] = "failed"
                        self.test_results["matching_algorithm"]["details"].append(f"Invalid confidence score: {confidence}")
                        print(f"❌ Invalid confidence score: {confidence}")
                        return False
                
                self.test_results["matching_algorithm"]["status"] = "passed"
                self.test_results["matching_algorithm"]["details"].append(f"Successfully found {len(matches)} potential matches with user authentication")
                print(f"✅ Matching algorithm working with authentication - found {len(matches)} matches")
                return True
                
            else:
                error_msg = f"Matching failed with status {response.status_code}: {response.text}"
                self.test_results["matching_algorithm"]["status"] = "failed"
                self.test_results["matching_algorithm"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Matching algorithm error: {str(e)}"
            self.test_results["matching_algorithm"]["status"] = "failed"
            self.test_results["matching_algorithm"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_verification_system(self):
        """Test POST /api/matches/verify endpoint (admin only)"""
        print("\n🔍 Testing Verification System...")
        
        if not self.admin_token:
            self.test_results["verification_system"]["status"] = "failed"
            self.test_results["verification_system"]["details"].append("No admin token available")
            print("❌ No admin token available")
            return False
        
        try:
            # Test verification request
            verification_data = {
                "match_id": "test_match_123",
                "verified": True,
                "verified_by": self.admin_user['id'],
                "notes": "Passenger confirmed this is their luggage"
            }
            
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            
            response = self.session.post(
                f"{BACKEND_URL}/matches/verify",
                json=verification_data,
                headers=headers,
                timeout=TEST_TIMEOUT
            )
            
            if response.status_code == 200:
                verification_response = response.json()
                
                # Validate response structure
                required_fields = ['id', 'status', 'verified_by', 'timestamp']
                missing_fields = [field for field in required_fields if field not in verification_response]
                
                if missing_fields:
                    self.test_results["verification_system"]["status"] = "failed"
                    self.test_results["verification_system"]["details"].append(f"Missing fields: {missing_fields}")
                    print(f"❌ Verification missing fields: {missing_fields}")
                    return False
                
                # Check status
                status = verification_response.get('status')
                if status not in ['verified', 'rejected']:
                    self.test_results["verification_system"]["status"] = "failed"
                    self.test_results["verification_system"]["details"].append(f"Invalid status: {status}")
                    print(f"❌ Invalid verification status: {status}")
                    return False
                
                # Verify verified_by field
                if verification_response['verified_by'] != self.admin_user['id']:
                    self.test_results["verification_system"]["status"] = "failed"
                    self.test_results["verification_system"]["details"].append(f"verified_by mismatch: expected {self.admin_user['id']}, got {verification_response['verified_by']}")
                    print(f"❌ verified_by mismatch")
                    return False
                
                self.test_results["verification_system"]["status"] = "passed"
                self.test_results["verification_system"]["details"].append("Successfully processed match verification with admin authentication")
                print("✅ Verification system working with authentication")
                return True
                
            else:
                error_msg = f"Verification failed with status {response.status_code}: {response.text}"
                self.test_results["verification_system"]["status"] = "failed"
                self.test_results["verification_system"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Verification system error: {str(e)}"
            self.test_results["verification_system"]["status"] = "failed"
            self.test_results["verification_system"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_baggage_retrieval(self):
        """Test GET /api/baggage endpoint (admin only)"""
        print("\n🔍 Testing Baggage Retrieval...")
        
        if not self.admin_token:
            self.test_results["baggage_retrieval"]["status"] = "failed"
            self.test_results["baggage_retrieval"]["details"].append("No admin token available")
            print("❌ No admin token available")
            return False
        
        try:
            headers = {"Authorization": f"Bearer {self.admin_token}"}
            response = self.session.get(f"{BACKEND_URL}/baggage", headers=headers, timeout=TEST_TIMEOUT)
            
            if response.status_code == 200:
                baggage_list = response.json()
                
                # Validate response is a list
                if not isinstance(baggage_list, list):
                    self.test_results["baggage_retrieval"]["status"] = "failed"
                    self.test_results["baggage_retrieval"]["details"].append("Baggage response is not a list")
                    print("❌ Baggage response is not a list")
                    return False
                
                self.test_results["baggage_retrieval"]["status"] = "passed"
                self.test_results["baggage_retrieval"]["details"].append(f"Successfully retrieved {len(baggage_list)} baggage items with admin authentication")
                print(f"✅ Baggage retrieval working with authentication - found {len(baggage_list)} items")
                return True
                
            else:
                error_msg = f"Baggage retrieval failed with status {response.status_code}: {response.text}"
                self.test_results["baggage_retrieval"]["status"] = "failed"
                self.test_results["baggage_retrieval"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Baggage retrieval error: {str(e)}"
            self.test_results["baggage_retrieval"]["status"] = "failed"
            self.test_results["baggage_retrieval"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_reports_retrieval(self):
        """Test GET /api/reports endpoint (authenticated users)"""
        print("\n🔍 Testing Reports Retrieval...")
        
        if not self.user_token:
            self.test_results["reports_retrieval"]["status"] = "failed"
            self.test_results["reports_retrieval"]["details"].append("No user token available")
            print("❌ No user token available")
            return False
        
        try:
            headers = {"Authorization": f"Bearer {self.user_token}"}
            response = self.session.get(f"{BACKEND_URL}/reports", headers=headers, timeout=TEST_TIMEOUT)
            
            if response.status_code == 200:
                reports_list = response.json()
                
                # Validate response is a list
                if not isinstance(reports_list, list):
                    self.test_results["reports_retrieval"]["status"] = "failed"
                    self.test_results["reports_retrieval"]["details"].append("Reports response is not a list")
                    print("❌ Reports response is not a list")
                    return False
                
                self.test_results["reports_retrieval"]["status"] = "passed"
                self.test_results["reports_retrieval"]["details"].append(f"Successfully retrieved {len(reports_list)} reports with user authentication")
                print(f"✅ Reports retrieval working with authentication - found {len(reports_list)} reports")
                return True
                
            else:
                error_msg = f"Reports retrieval failed with status {response.status_code}: {response.text}"
                self.test_results["reports_retrieval"]["status"] = "failed"
                self.test_results["reports_retrieval"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Reports retrieval error: {str(e)}"
            self.test_results["reports_retrieval"]["status"] = "failed"
            self.test_results["reports_retrieval"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False
        print("\n🔍 Testing Reports Retrieval...")
        
        try:
            response = self.session.get(f"{BACKEND_URL}/reports", timeout=TEST_TIMEOUT)
            
            if response.status_code == 200:
                reports_list = response.json()
                
                # Validate response is a list
                if not isinstance(reports_list, list):
                    self.test_results["reports_retrieval"]["status"] = "failed"
                    self.test_results["reports_retrieval"]["details"].append("Reports response is not a list")
                    print("❌ Reports response is not a list")
                    return False
                
                self.test_results["reports_retrieval"]["status"] = "passed"
                self.test_results["reports_retrieval"]["details"].append(f"Successfully retrieved {len(reports_list)} reports")
                print(f"✅ Reports retrieval working - found {len(reports_list)} reports")
                return True
                
            else:
                error_msg = f"Reports retrieval failed with status {response.status_code}: {response.text}"
                self.test_results["reports_retrieval"]["status"] = "failed"
                self.test_results["reports_retrieval"]["details"].append(error_msg)
                print(f"❌ {error_msg}")
                return False
                
        except Exception as e:
            error_msg = f"Reports retrieval error: {str(e)}"
            self.test_results["reports_retrieval"]["status"] = "failed"
            self.test_results["reports_retrieval"]["details"].append(error_msg)
            print(f"❌ {error_msg}")
            return False

    def test_edge_cases(self):
        """Test edge cases and error handling"""
        print("\n🔍 Testing Edge Cases...")
        
        edge_case_results = []
        
        # Test invalid report ID for matches
        try:
            response = self.session.get(f"{BACKEND_URL}/reports/invalid_id/matches", timeout=TEST_TIMEOUT)
            if response.status_code == 404:
                edge_case_results.append("✅ Correctly handles invalid report ID")
            else:
                edge_case_results.append(f"❌ Invalid report ID returned {response.status_code}")
        except Exception as e:
            edge_case_results.append(f"❌ Invalid report ID test error: {str(e)}")
        
        # Test empty passenger report
        try:
            empty_report = {"passenger_name": "", "contact_info": "", "description": ""}
            response = self.session.post(f"{BACKEND_URL}/reports", json=empty_report, timeout=TEST_TIMEOUT)
            if response.status_code in [400, 422]:
                edge_case_results.append("✅ Correctly handles empty report data")
            else:
                edge_case_results.append(f"❌ Empty report returned {response.status_code}")
        except Exception as e:
            edge_case_results.append(f"❌ Empty report test error: {str(e)}")
        
        print("\n".join(edge_case_results))
        return len([r for r in edge_case_results if "✅" in r]) > 0

    def run_all_tests(self):
        """Run all backend tests"""
        print("🚀 Starting AI Baggage Matching System Backend Tests with Authentication")
        print("=" * 70)
        
        # Test basic connectivity first
        if not self.test_root_endpoint():
            print("❌ Cannot connect to backend - aborting tests")
            return False
        
        # Run authentication tests first
        print("\n" + "=" * 70)
        print("🔐 AUTHENTICATION & AUTHORIZATION TESTS")
        print("=" * 70)
        
        auth_tests = [
            self.test_authentication_system,
            self.test_user_management_system,
            self.test_role_based_access_control,
            self.test_protected_endpoints,
        ]
        
        auth_passed = 0
        for test in auth_tests:
            if test():
                auth_passed += 1
            time.sleep(1)  # Brief pause between tests
        
        # Run core functionality tests with authentication
        print("\n" + "=" * 70)
        print("🔧 CORE FUNCTIONALITY TESTS (WITH AUTHENTICATION)")
        print("=" * 70)
        
        core_tests = [
            self.test_image_upload_endpoint,
            self.test_passenger_report_system,
            self.test_matching_algorithm,
            self.test_verification_system,
            self.test_baggage_retrieval,
            self.test_reports_retrieval,
        ]
        
        core_passed = 0
        for test in core_tests:
            if test():
                core_passed += 1
            time.sleep(1)  # Brief pause between tests
        
        # Run edge case tests
        print("\n" + "=" * 70)
        print("🧪 EDGE CASE TESTS")
        print("=" * 70)
        self.test_edge_cases()
        
        # Print summary
        print("\n" + "=" * 70)
        print("📊 COMPREHENSIVE TEST SUMMARY")
        print("=" * 70)
        
        for test_name, result in self.test_results.items():
            status_icon = "✅" if result["status"] == "passed" else "❌" if result["status"] == "failed" else "⚠️"
            print(f"{status_icon} {test_name.replace('_', ' ').title()}: {result['status']}")
            for detail in result["details"]:
                print(f"   • {detail}")
        
        total_tests = len(auth_tests) + len(core_tests)
        total_passed = auth_passed + core_passed
        
        print(f"\n🎯 Overall Results:")
        print(f"   Authentication Tests: {auth_passed}/{len(auth_tests)} passed")
        print(f"   Core Functionality Tests: {core_passed}/{len(core_tests)} passed")
        print(f"   Total: {total_passed}/{total_tests} tests passed")
        
        return total_passed == total_tests

if __name__ == "__main__":
    tester = BaggageTestSuite()
    success = tester.run_all_tests()
    exit(0 if success else 1)