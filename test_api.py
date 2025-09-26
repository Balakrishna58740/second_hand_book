#!/usr/bin/env python3
"""
Simple API test script for Second-Hand Books Backend
Run this script to test basic API functionality
"""

import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_health_check():
    """Test health check endpoint"""
    print("🔍 Testing health check...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Health check passed")
            return True
        else:
            print(f"❌ Health check failed: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API. Make sure the server is running.")
        return False

def test_root_endpoint():
    """Test root endpoint"""
    print("🔍 Testing root endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/")
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Root endpoint working: {data['message']}")
            return True
        else:
            print(f"❌ Root endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Root endpoint error: {e}")
        return False

def test_docs_endpoint():
    """Test documentation endpoint"""
    print("🔍 Testing documentation endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/docs")
        if response.status_code == 200:
            print("✅ Documentation endpoint accessible")
            return True
        else:
            print(f"❌ Documentation endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Documentation endpoint error: {e}")
        return False

def test_user_registration():
    """Test user registration"""
    print("🔍 Testing user registration...")
    try:
        user_data = {
            "email": f"test_{int(time.time())}@example.com",
            "password": "testpassword123",
            "name": "Test User",
            "school": "Test School",
            "class_level": "12",
            "location": "Test City"
        }
        
        response = requests.post(f"{BASE_URL}/api/v1/auth/register", json=user_data)
        if response.status_code == 200:
            data = response.json()
            print("✅ User registration successful")
            return data["data"]["tokens"]["access_token"]
        else:
            print(f"❌ User registration failed: {response.status_code}")
            print(f"Response: {response.text}")
            return None
    except Exception as e:
        print(f"❌ User registration error: {e}")
        return None

def test_protected_endpoint(access_token):
    """Test protected endpoint with authentication"""
    print("🔍 Testing protected endpoint...")
    try:
        headers = {"Authorization": f"Bearer {access_token}"}
        response = requests.get(f"{BASE_URL}/api/v1/auth/me", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Protected endpoint working: {data['data']['name']}")
            return True
        else:
            print(f"❌ Protected endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Protected endpoint error: {e}")
        return False

def test_book_search():
    """Test book search endpoint"""
    print("🔍 Testing book search...")
    try:
        response = requests.get(f"{BASE_URL}/api/v1/books/search")
        if response.status_code == 200:
            data = response.json()
            print("✅ Book search endpoint working")
            return True
        else:
            print(f"❌ Book search failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Book search error: {e}")
        return False

def main():
    """Run all tests"""
    print("🧪 Starting API Tests for Second-Hand Books Backend")
    print("=" * 50)
    
    # Test basic connectivity
    if not test_health_check():
        print("\n❌ Basic connectivity failed. Please check if the server is running.")
        return
    
    test_root_endpoint()
    test_docs_endpoint()
    test_book_search()
    
    # Test authentication flow
    access_token = test_user_registration()
    if access_token:
        test_protected_endpoint(access_token)
    
    print("\n" + "=" * 50)
    print("🎉 API tests completed!")
    print(f"📖 Visit {BASE_URL}/docs for interactive API documentation")

if __name__ == "__main__":
    main()

