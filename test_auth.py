#!/usr/bin/env python3
"""Test authentication flow"""
import requests
from http.cookiejar import CookieJar

# Create a session to handle cookies
session = requests.Session()
session.cookies = CookieJar()

API_URL = "http://localhost:8000"

# Test data
email = "testuser@example.com"
password = "testpass123"

print("=" * 60)
print("STEP 1: Register a new user")
print("=" * 60)

try:
    response = session.post(f"{API_URL}/api/auth/register", json={
        "email": email,
        "password": password,
        "full_name": "Test User"
    })
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print(f"Cookies after register: {dict(session.cookies)}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("STEP 2: Login")
print("=" * 60)

try:
    response = session.post(f"{API_URL}/api/auth/login", json={
        "email": email,
        "password": password
    })
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print(f"Response headers: {dict(response.headers)}")
    print(f"Cookies after login: {dict(session.cookies)}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("STEP 3: Get current user (protected endpoint)")
print("=" * 60)

try:
    response = session.get(f"{API_URL}/api/auth/me")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
    print(f"Cookies: {dict(session.cookies)}")
except Exception as e:
    print(f"Error: {e}")

print("\n" + "=" * 60)
print("STEP 4: Get tenants (protected endpoint)")
print("=" * 60)

try:
    # First get tenant ID from login response
    response = session.get(f"{API_URL}/api/tenants")
    print(f"Status: {response.status_code}")
    print(f"Response: {response.json()}")
except Exception as e:
    print(f"Error: {e}")
