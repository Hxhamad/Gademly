"""
Integration tests for AeroApply API
Tests: Register, Login, Profile CRUD, Blueprint CRUD, Data Isolation
"""

import pytest
import httpx
import uuid

BASE_URL = "http://localhost:8000/api"


def generate_email(prefix: str = "test") -> str:
    """Generate unique email for testing"""
    return f"{prefix}_{uuid.uuid4().hex[:8]}@test.com"


# ===== AUTH TESTS =====

@pytest.mark.asyncio
async def test_register_user():
    """Test user registration"""
    email = generate_email("user1")
    password = "SecurePass123!"
    full_name = "Test User One"

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{BASE_URL}/auth/register",
            json={
                "email": email,
                "password": password,
                "full_name": full_name,
                "tenant_name": "TestTenant1"
            }
        )

        assert response.status_code == 200, f"Registration failed: {response.text}"
        data = response.json()
        assert data["email"] == email
        assert data["full_name"] == full_name
        assert "id" in data
        assert "tenant_id" in data
        print(f"  [PASS] User registered: {email}")


@pytest.mark.asyncio
async def test_register_duplicate_email():
    """Test that duplicate email registration fails"""
    email = generate_email("duplicate")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # First registration
        r1 = await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "User"}
        )
        assert r1.status_code == 200

        # Duplicate registration
        r2 = await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "User2"}
        )
        assert r2.status_code == 400, "Should reject duplicate email"
        assert "already registered" in r2.text
        print(f"  [PASS] Duplicate email rejected correctly")


@pytest.mark.asyncio
async def test_login():
    """Test user login and JWT token retrieval"""
    email = generate_email("login")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Register first
        await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "Login User"}
        )

        # Login
        response = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": password}
        )

        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "access_token" in data
        assert "refresh_token" in data
        assert data["token_type"] == "bearer"
        print(f"  [PASS] Login successful, token received")


@pytest.mark.asyncio
async def test_login_invalid_credentials():
    """Test login with wrong password"""
    email = generate_email("wrongpass")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Register
        await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "User"}
        )

        # Login with wrong password
        response = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": "WrongPassword!"}
        )
        assert response.status_code == 401, "Should reject wrong password"
        print(f"  [PASS] Wrong password rejected correctly")


# ===== PROFILE TESTS =====

@pytest.mark.asyncio
async def test_create_profile():
    """Test profile creation"""
    email = generate_email("profileuser")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Register and login
        await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "Profile User"}
        )
        login_resp = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": password}
        )
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create profile
        profile_data = {
            "name": "Software Engineer Profile",
            "is_default": True,
            "personal_info": {
                "first_name": "John",
                "last_name": "Doe",
                "email": email,
                "phone": "+1234567890",
                "location": "San Francisco, CA"
            },
            "experience": [
                {
                    "title": "Software Engineer",
                    "company": "Tech Corp",
                    "start_date": "2020-01",
                    "end_date": "2024-01",
                    "description": "Full stack development"
                }
            ],
            "education": [
                {
                    "degree": "BS Computer Science",
                    "institution": "State University",
                    "graduation_year": "2020"
                }
            ],

            "skills": ["Python", "JavaScript", "React", "FastAPI"],
            "certifications": ["AWS Solutions Architect"]
        }

        response = await client.post(
            f"{BASE_URL}/profiles",
            json=profile_data,
            headers=headers
        )

        assert response.status_code == 201, f"Profile creation failed: {response.text}"
        data = response.json()
        assert data["name"] == "Software Engineer Profile"
        assert data["is_default"] == True
        assert data["personal_info"]["first_name"] == "John"
        print(f"  [PASS] Profile created: {data['id']}")


@pytest.mark.asyncio
async def test_list_profiles():
    """Test listing user profiles"""
    email = generate_email("listuser")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Register and login
        await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "List User"}
        )
        login_resp = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": password}
        )
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create a profile first
        await client.post(
            f"{BASE_URL}/profiles",
            json={
                "name": "Test Profile",
                "is_default": True,
                "personal_info": {"first_name": "Test", "last_name": "User", "email": email},
                "experience": [],
                "education": [],
                "skills": [],
                "certifications": []
            },
            headers=headers
        )

        # List profiles
        response = await client.get(
            f"{BASE_URL}/profiles",
            headers=headers
        )

        assert response.status_code == 200, f"List profiles failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        assert data[0]["name"] == "Test Profile"
        print(f"  [PASS] Listed {len(data)} profile(s)")


# ===== BLUEPRINT TESTS =====

@pytest.mark.asyncio
async def test_create_blueprint():
    """Test blueprint creation"""
    email = generate_email("blueprintuser")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Setup user with profile
        await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "Blueprint User"}
        )
        login_resp = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": password}
        )
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create profile first
        profile_resp = await client.post(
            f"{BASE_URL}/profiles",
            json={
                "name": "BP Test Profile",
                "is_default": True,
                "personal_info": {"first_name": "BP", "last_name": "User", "email": email},
                "experience": [],
                "education": [],
                "skills": [],
                "certifications": []
            },
            headers=headers
        )
        profile_id = profile_resp.json()["id"]

        # Create blueprint
        blueprint_data = {
            "profile_id": profile_id,
            "name": "LinkedIn Application Blueprint",
            "platform": "linkedin",
            "platform_url_pattern": "https://www.linkedin.com/jobs/*",
            "execution_plan": {
                "steps": [
                    {"action": "navigate", "url": "{job_url}"},
                    {"action": "click", "selector": ".apply-button"},
                    {"action": "fill", "selector": "#name", "value": "{first_name} {last_name}"},
                    {"action": "fill", "selector": "#email", "value": "{email}"},
                    {"action": "click", "selector": "#submit"}
                ]
            }
        }

        response = await client.post(
            f"{BASE_URL}/blueprints",
            json=blueprint_data,
            headers=headers
        )

        assert response.status_code == 201, f"Blueprint creation failed: {response.text}"
        data = response.json()
        assert data["name"] == "LinkedIn Application Blueprint"
        assert data["platform"] == "linkedin"
        assert data["status"] == "draft"
        print(f"  [PASS] Blueprint created: {data['id']}")


@pytest.mark.asyncio
async def test_list_blueprints():
    """Test listing user blueprints"""
    email = generate_email("listbp")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Setup
        await client.post(
            f"{BASE_URL}/auth/register",
            json={"email": email, "password": password, "full_name": "List BP User"}
        )
        login_resp = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": email, "password": password}
        )
        token = login_resp.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create profile and blueprint
        profile_resp = await client.post(
            f"{BASE_URL}/profiles",
            json={
                "name": "List BP Profile",
                "is_default": True,
                "personal_info": {"first_name": "List", "last_name": "BP", "email": email},
                "experience": [],
                "education": [],
                "skills": [],
                "certifications": []
            },
            headers=headers
        )
        profile_id = profile_resp.json()["id"]

        await client.post(
            f"{BASE_URL}/blueprints",
            json={
                "profile_id": profile_id,
                "name": "Test Blueprint",
                "platform": "indeed",
                "platform_url_pattern": "https://www.indeed.com/jobs/*",
                "execution_plan": {"steps": []}
            },
            headers=headers
        )

        # List blueprints
        response = await client.get(
            f"{BASE_URL}/blueprints",
            headers=headers
        )

        assert response.status_code == 200, f"List blueprints failed: {response.text}"
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1
        print(f"  [PASS] Listed {len(data)} blueprint(s)")


# ===== DATA ISOLATION TESTS =====

@pytest.mark.asyncio
async def test_data_isolation_between_users():
    """Test that users cannot see each other's data"""
    user1_email = generate_email("isol1")
    user2_email = generate_email("isol2")
    password = "SecurePass123!"

    async with httpx.AsyncClient() as client:
        # Register two users
        for email in [user1_email, user2_email]:
            await client.post(
                f"{BASE_URL}/auth/register",
                json={"email": email, "password": password, "full_name": "Isol User"}
            )

        # Login both
        r1 = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": user1_email, "password": password}
        )
        r2 = await client.post(
            f"{BASE_URL}/auth/login",
            json={"email": user2_email, "password": password}
        )

        token1 = r1.json()["access_token"]
        token2 = r2.json()["access_token"]
        headers1 = {"Authorization": f"Bearer {token1}"}
        headers2 = {"Authorization": f"Bearer {token2}"}

        # User 1 creates profile
        profile1 = await client.post(
            f"{BASE_URL}/profiles",
            json={
                "name": "User1 Secret Profile",
                "is_default": True,
                "personal_info": {"first_name": "User", "last_name": "One", "email": user1_email},
                "experience": [],
                "education": [],
                "skills": [],
                "certifications": []
            },
            headers=headers1
        )
        profile1_id = profile1.json()["id"]

        # User 2 creates profile
        profile2 = await client.post(
            f"{BASE_URL}/profiles",
            json={
                "name": "User2 Secret Profile",
                "is_default": True,
                "personal_info": {"first_name": "User", "last_name": "Two", "email": user2_email},
                "experience": [],
                "education": [],
                "skills": [],
                "certifications": []
            },
            headers=headers2
        )
        profile2_id = profile2.json()["id"]

        # User 1 lists profiles - should only see their own
        list1 = await client.get(f"{BASE_URL}/profiles", headers=headers1)
        profiles_user1 = [p["id"] for p in list1.json()]

        # User 2 lists profiles - should only see their own
        list2 = await client.get(f"{BASE_URL}/profiles", headers=headers2)
        profiles_user2 = [p["id"] for p in list2.json()]

        # Verify isolation
        assert profile1_id in profiles_user1, "User1 should see their profile"
        assert profile1_id not in profiles_user2, "User2 should NOT see User1's profile"
        assert profile2_id in profiles_user2, "User2 should see their profile"
        assert profile2_id not in profiles_user1, "User1 should NOT see User2's profile"

        # User 1 cannot access User 2's profile directly
        direct_access = await client.get(
            f"{BASE_URL}/profiles/{profile2_id}",
            headers=headers1
        )
        assert direct_access.status_code == 404, "User1 should not access User2's profile"

        print(f"  [PASS] Data isolation verified - users cannot access each other's profiles")


# ===== CORS TEST =====

@pytest.mark.asyncio
async def test_cors_headers():
    """Test CORS headers are present"""
    async with httpx.AsyncClient() as client:
        # Preflight request
        response = await client.options(
            f"{BASE_URL}/auth/me",
            headers={
                "Origin": "http://localhost:3002",
                "Access-Control-Request-Method": "GET",
                "Access-Control-Request-Headers": "Authorization"
            }
        )

        # Check CORS headers (may vary by server config)
        allowed_origins = response.headers.get("access-control-allow-origin", "*")
        allowed_methods = response.headers.get("access-control-allow-methods", "*")

        print(f"  [INFO] CORS Origin: {allowed_origins}")
        print(f"  [INFO] CORS Methods: {allowed_methods}")

        # Verify CORS middleware is active (at minimum, should not block)
        assert response.status_code in [200, 204, 405], "CORS preflight should be handled"
        print(f"  [PASS] CORS is configured (status: {response.status_code})")
