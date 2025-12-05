"""
Test authentication and tenant management flow
Run this after starting the backend server
"""
import httpx
import asyncio
from typing import Optional


BASE_URL = "http://127.0.0.1:8000/api"


class TestClient:
    def __init__(self):
        self.cookies = {}
        self.current_tenant_id: Optional[str] = None
    
    async def register(self, email: str, password: str, full_name: str):
        """Test user registration"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/auth/register",
                json={
                    "email": email,
                    "password": password,
                    "full_name": full_name
                }
            )
            print(f"\n📝 REGISTER: {response.status_code}")
            
            if response.status_code in [200, 201]:
                self.cookies = dict(response.cookies)
                data = response.json()
                print(f"Response: {data}")
                if data.get("tenant"):
                    self.current_tenant_id = data["tenant"]["id"]
                print("✅ Registration successful!")
                print(f"   Cookies saved: {list(self.cookies.keys())}")
                return data
            else:
                print(f"❌ Registration failed: {response.text}")
                return None
    
    async def login(self, email: str, password: str):
        """Test user login"""
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{BASE_URL}/auth/login",
                json={"email": email, "password": password}
            )
            print(f"\n🔐 LOGIN: {response.status_code}")
            print(f"Response: {response.json()}")
            
            if response.status_code == 200:
                self.cookies = dict(response.cookies)
                data = response.json()
                if data.get("tenant"):
                    self.current_tenant_id = data["tenant"]["id"]
                print("✅ Login successful!")
                print(f"   Cookies saved: {list(self.cookies.keys())}")
                return data
            else:
                print(f"❌ Login failed: {response.text}")
                return None
    
    async def get_me(self):
        """Test get current user"""
        async with httpx.AsyncClient(cookies=self.cookies) as client:
            response = await client.get(f"{BASE_URL}/auth/me")
            print(f"\n👤 GET /me: {response.status_code}")
            
            if response.status_code == 200:
                print(f"Response: {response.json()}")
                print("✅ Retrieved current user!")
                return response.json()
            else:
                print(f"❌ Failed: {response.text}")
                return None
    
    async def list_tenants(self):
        """Test list user's tenants"""
        async with httpx.AsyncClient(cookies=self.cookies) as client:
            response = await client.get(f"{BASE_URL}/tenants")
            print(f"\n🏢 LIST TENANTS: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {data}")
                print(f"✅ Found {len(data['tenants'])} tenant(s)")
                return data["tenants"]
            else:
                print(f"❌ Failed: {response.text}")
                return None
    
    async def create_tenant(self, name: str, slug: Optional[str] = None):
        """Test create new tenant"""
        async with httpx.AsyncClient(cookies=self.cookies) as client:
            payload = {"name": name}
            if slug:
                payload["slug"] = slug
            
            response = await client.post(
                f"{BASE_URL}/tenants",
                json=payload
            )
            print(f"\n➕ CREATE TENANT: {response.status_code}")
            
            if response.status_code == 201:
                data = response.json()
                print(f"Response: {data}")
                print("✅ Tenant created!")
                return data
            else:
                print(f"❌ Failed: {response.text}")
                return None
    
    async def switch_tenant(self, tenant_id: str):
        """Test switch to different tenant"""
        async with httpx.AsyncClient(cookies=self.cookies) as client:
            response = await client.post(
                f"{BASE_URL}/tenants/switch",
                json={"tenant_id": tenant_id}
            )
            print(f"\n🔄 SWITCH TENANT: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {data}")
                self.current_tenant_id = tenant_id
                print(f"✅ Switched to tenant: {data['name']}")
                return data
            else:
                print(f"❌ Failed: {response.text}")
                return None
    
    async def get_current_tenant(self):
        """Test get current tenant info (requires X-Tenant-ID header)"""
        if not self.current_tenant_id:
            print("\n⚠️  No current tenant ID set!")
            return None
        
        async with httpx.AsyncClient(cookies=self.cookies) as client:
            response = await client.get(
                f"{BASE_URL}/tenants/current",
                headers={"X-Tenant-ID": self.current_tenant_id}
            )
            print(f"\n🏢 GET CURRENT TENANT: {response.status_code}")
            
            if response.status_code == 200:
                data = response.json()
                print(f"Response: {data}")
                print(f"✅ Current tenant: {data['name']}")
                return data
            else:
                print(f"❌ Failed: {response.text}")
                return None
    
    async def logout(self):
        """Test logout"""
        async with httpx.AsyncClient(cookies=self.cookies) as client:
            response = await client.post(f"{BASE_URL}/auth/logout")
            print(f"\n👋 LOGOUT: {response.status_code}")
            
            if response.status_code == 200:
                print(f"Response: {response.json()}")
                self.cookies = {}
                self.current_tenant_id = None
                print("✅ Logged out!")
                return True
            else:
                print(f"❌ Failed: {response.text}")
                return False


async def run_tests():
    """Run complete authentication and tenant flow test"""
    print("=" * 60)
    print("🧪 TESTING AUTHENTICATION & TENANT FLOW")
    print("=" * 60)
    
    client = TestClient()
    
    # Test 1: Register new user
    print("\n" + "=" * 60)
    print("TEST 1: User Registration")
    print("=" * 60)
    user_data = await client.register(
        email="test@example.com",
        password="SecurePass123!",
        full_name="Test User"
    )
    
    if not user_data:
        print("\n❌ Registration failed. Stopping tests.")
        return
    
    # Test 2: Get current user
    print("\n" + "=" * 60)
    print("TEST 2: Get Current User (/me)")
    print("=" * 60)
    await client.get_me()
    
    # Test 3: List tenants
    print("\n" + "=" * 60)
    print("TEST 3: List User Tenants")
    print("=" * 60)
    tenants = await client.list_tenants()
    
    # Test 4: Get current tenant (using X-Tenant-ID header)
    print("\n" + "=" * 60)
    print("TEST 4: Get Current Tenant (with X-Tenant-ID header)")
    print("=" * 60)
    await client.get_current_tenant()
    
    # Test 5: Create a second tenant
    print("\n" + "=" * 60)
    print("TEST 5: Create Second Tenant")
    print("=" * 60)
    new_tenant = await client.create_tenant(
        name="My Second Workspace",
        slug="second-workspace"
    )
    
    # Test 6: List tenants again (should show 2)
    print("\n" + "=" * 60)
    print("TEST 6: List Tenants Again")
    print("=" * 60)
    tenants = await client.list_tenants()
    
    # Test 7: Switch to the new tenant
    if new_tenant:
        print("\n" + "=" * 60)
        print("TEST 7: Switch to Second Tenant")
        print("=" * 60)
        await client.switch_tenant(new_tenant["id"])
        
        # Verify current tenant
        print("\n" + "=" * 60)
        print("TEST 8: Verify Current Tenant After Switch")
        print("=" * 60)
        await client.get_current_tenant()
    
    # Test 8: Logout
    print("\n" + "=" * 60)
    print("TEST 9: Logout")
    print("=" * 60)
    await client.logout()
    
    # Test 9: Try to access protected endpoint without cookie
    print("\n" + "=" * 60)
    print("TEST 10: Access Protected Endpoint (should fail)")
    print("=" * 60)
    await client.get_me()
    
    # Test 10: Login again
    print("\n" + "=" * 60)
    print("TEST 11: Login with Existing User")
    print("=" * 60)
    await client.login("test@example.com", "SecurePass123!")
    
    # Test 11: Verify login worked
    print("\n" + "=" * 60)
    print("TEST 12: Verify Login Successful")
    print("=" * 60)
    await client.get_me()
    
    print("\n" + "=" * 60)
    print("✅ ALL TESTS COMPLETED!")
    print("=" * 60)


if __name__ == "__main__":
    print("\n[!] Make sure the backend server is running on http://127.0.0.1:8000")
    print("   Start with: uvicorn app.main:app --reload\n")
    
    try:
        asyncio.run(run_tests())
    except Exception as e:
        print(f"\n[X] Error running tests: {e}")
        import traceback
        traceback.print_exc()
