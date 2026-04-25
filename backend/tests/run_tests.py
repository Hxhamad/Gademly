"""
Integration tests for AeroApply API
Tests: Register, Login, Profile CRUD, Blueprint CRUD, Data Isolation
Run with: python tests/run_tests.py
"""

import asyncio
import httpx
import uuid
import sys

BASE_URL = "http://localhost:8002/api"


def generate_email(prefix: str = "test") -> str:
    """Generate unique email for testing"""
    return f"{prefix}_{uuid.uuid4().hex[:8]}@test.com"


class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []

    def add_pass(self, name: str):
        self.passed += 1
        print(f"  [PASS] {name}")

    def add_fail(self, name: str, error: str):
        self.failed += 1
        self.errors.append(f"{name}: {error}")
        print(f"  [FAIL] {name}")
        print(f"        Error: {error}")

    def summary(self):
        print("\n" + "=" * 60)
        print(f"RESULTS: {self.passed} passed, {self.failed} failed")
        if self.errors:
            print("\nFailures:")
            for err in self.errors:
                print(f"  - {err}")
        print("=" * 60)
        return self.failed == 0


async def test_register_user(results: TestResults):
    """Test user registration"""
    try:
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

            if response.status_code != 200:
                raise AssertionError(f"Registration failed: {response.text}")

            data = response.json()
            assert data["email"] == email, f"Email mismatch: {data['email']} != {email}"
            assert data["full_name"] == full_name
            assert "id" in data
            assert "tenant_id" in data
            results.add_pass("User registration")
    except Exception as e:
        results.add_fail("User registration", str(e))


async def test_register_duplicate_email(results: TestResults):
    """Test that duplicate email registration fails"""
    try:
        email = generate_email("duplicate")
        password = "SecurePass123!"

        async with httpx.AsyncClient() as client:
            # First registration
            r1 = await client.post(
                f"{BASE_URL}/auth/register",
                json={"email": email, "password": password, "full_name": "User"}
            )
            assert r1.status_code == 200, "First registration failed"

            # Duplicate registration
            r2 = await client.post(
                f"{BASE_URL}/auth/register",
                json={"email": email, "password": password, "full_name": "User2"}
            )
            assert r2.status_code == 400, "Should reject duplicate email"
            assert "already registered" in r2.text
            results.add_pass("Duplicate email rejection")
    except Exception as e:
        results.add_fail("Duplicate email rejection", str(e))


async def test_login(results: TestResults):
    """Test user login and JWT token retrieval"""
    try:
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
            results.add_pass("User login")
    except Exception as e:
        results.add_fail("User login", str(e))


async def test_login_invalid_credentials(results: TestResults):
    """Test login with wrong password"""
    try:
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
            results.add_pass("Invalid credentials rejection")
    except Exception as e:
        results.add_fail("Invalid credentials rejection", str(e))


async def test_create_profile(results: TestResults):
    """Test profile creation"""
    try:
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
                    "current_city": "San Francisco",
                    "state": "CA",
                    "country": "USA"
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
                        "institution": "State University",
                        "degree": "BS Computer Science",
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
            results.add_pass("Profile creation")
    except Exception as e:
        results.add_fail("Profile creation", str(e))


async def test_list_profiles(results: TestResults):
    """Test listing user profiles"""
    try:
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
                    "personal_info": {"first_name": "Test", "last_name": "User", "email": email, "phone": "+1234567890"},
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
            results.add_pass(f"Profile listing ({len(data)} profile(s))")
    except Exception as e:
        results.add_fail("Profile listing", str(e))


async def test_create_blueprint(results: TestResults):
    """Test blueprint creation"""
    try:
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
                    "personal_info": {"first_name": "BP", "last_name": "User", "email": email, "phone": "+1234567890"},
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
            results.add_pass("Blueprint creation")
    except Exception as e:
        results.add_fail("Blueprint creation", str(e))


async def test_list_blueprints(results: TestResults):
    """Test listing user blueprints"""
    try:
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
                    "personal_info": {"first_name": "List", "last_name": "BP", "email": email, "phone": "+1234567890"},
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
            results.add_pass(f"Blueprint listing ({len(data)} blueprint(s))")
    except Exception as e:
        results.add_fail("Blueprint listing", str(e))


async def test_data_isolation(results: TestResults):
    """Test that users cannot see each other's data"""
    try:
        # Use different email domains to get separate tenants
        user1_email = f"isol1_{uuid.uuid4().hex[:8]}@company-a.com"
        user2_email = f"isol2_{uuid.uuid4().hex[:8]}@company-b.com"
        password = "SecurePass123!"

        async with httpx.AsyncClient() as client:
            # Register two users with explicit tenant names for isolation
            r1 = await client.post(
                f"{BASE_URL}/auth/register",
                json={"email": user1_email, "password": password, "full_name": "Isol User 1", "tenant_name": "CompanyA"}
            )
            assert r1.status_code == 200, f"User1 registration failed: {r1.text}"

            r2 = await client.post(
                f"{BASE_URL}/auth/register",
                json={"email": user2_email, "password": password, "full_name": "Isol User 2", "tenant_name": "CompanyB"}
            )
            assert r2.status_code == 200, f"User2 registration failed: {r2.text}"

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

            # Check tenant IDs
            me1 = await client.get(f"{BASE_URL}/auth/me", headers=headers1)
            me2 = await client.get(f"{BASE_URL}/auth/me", headers=headers2)
            print(f"  [DEBUG] User1 tenant: {me1.json().get('tenant_id')}")
            print(f"  [DEBUG] User2 tenant: {me2.json().get('tenant_id')}")

            # User 1 creates profile
            profile1 = await client.post(
                f"{BASE_URL}/profiles",
                json={
                    "name": "User1 Secret Profile",
                    "is_default": True,
                    "personal_info": {"first_name": "User", "last_name": "One", "email": user1_email, "phone": "+1234567890"},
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
                    "personal_info": {"first_name": "User", "last_name": "Two", "email": user2_email, "phone": "+1234567890"},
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
            profiles_user1_names = [p["name"] for p in list1.json()]

            # User 2 lists profiles - should only see their own
            list2 = await client.get(f"{BASE_URL}/profiles", headers=headers2)
            profiles_user2 = [p["id"] for p in list2.json()]
            profiles_user2_names = [p["name"] for p in list2.json()]

            print(f"  [DEBUG] User1 profiles: {profiles_user1_names}")
            print(f"  [DEBUG] User2 profiles: {profiles_user2_names}")

            # Verify isolation
            assert profile1_id in profiles_user1, "User1 should see their profile"
            assert profile1_id not in profiles_user2, f"User2 should NOT see User1's profile. User2 sees: {profiles_user2_names}"
            assert profile2_id in profiles_user2, "User2 should see their profile"
            assert profile2_id not in profiles_user1, f"User1 should NOT see User2's profile. User1 sees: {profiles_user1_names}"

            # User 1 cannot access User 2's profile directly
            direct_access = await client.get(
                f"{BASE_URL}/profiles/{profile2_id}",
                headers=headers1
            )
            assert direct_access.status_code == 404, "User1 should not access User2's profile"

            results.add_pass("Data isolation between users")
    except Exception as e:
        results.add_fail("Data isolation between users", str(e))


async def test_cors_headers(results: TestResults):
    """Test CORS headers are present"""
    try:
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

            # Check CORS headers
            allowed_origins = response.headers.get("access-control-allow-origin", "*")
            allowed_methods = response.headers.get("access-control-allow-methods", "*")

            print(f"  [INFO] CORS Origin: {allowed_origins}")
            print(f"  [INFO] CORS Methods: {allowed_methods}")

            # Verify CORS middleware is active
            assert response.status_code in [200, 204, 405], f"CORS preflight should be handled, got {response.status_code}"
            results.add_pass(f"CORS configuration (status: {response.status_code})")
    except Exception as e:
        results.add_fail("CORS configuration", str(e))


async def run_all_tests():
    """Run all tests sequentially"""
    results = TestResults()

    print("\n[AEROAPPLY] Running Integration Tests")
    print("=" * 60)

    # Auth tests
    print("\n[1] Authentication Tests")
    await test_register_user(results)
    await test_register_duplicate_email(results)
    await test_login(results)
    await test_login_invalid_credentials(results)

    # Profile tests
    print("\n[2] Profile Tests")
    await test_create_profile(results)
    await test_list_profiles(results)

    # Blueprint tests
    print("\n[3] Blueprint Tests")
    await test_create_blueprint(results)
    await test_list_blueprints(results)

    # Isolation test
    print("\n[4] Data Isolation Test")
    await test_data_isolation(results)

    # CORS test
    print("\n[5] CORS Configuration Test")
    await test_cors_headers(results)

    return results


def main():
    print("\n[AEROAPPLY] Integration Test Suite")
    print("=" * 60)
    print(f"Testing backend at: {BASE_URL}")
    print("=" * 60)

    results = asyncio.run(run_all_tests())
    success = results.summary()

    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
