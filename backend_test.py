#!/usr/bin/env python3
"""
Comprehensive Backend API Tests for Milk Tracker App
Tests all authentication, CRUD operations, and business logic
"""

import requests
import json
from datetime import datetime, timedelta
import sys
import os
import uuid

# Get backend URL from frontend .env file
def get_backend_url():
    try:
        with open('/app/frontend/.env', 'r') as f:
            for line in f:
                if line.startswith('EXPO_PUBLIC_BACKEND_URL='):
                    return line.split('=')[1].strip()
    except:
        pass
    return "http://localhost:8001"

BASE_URL = get_backend_url() + "/api"
print(f"Testing backend at: {BASE_URL}")

# Generate unique identifiers for this test run
TEST_ID = str(uuid.uuid4())[:8]
TEST_EMAIL = f"test{TEST_ID}@farm.com"
TEST_TAG_1 = f"T{TEST_ID}1"
TEST_TAG_2 = f"T{TEST_ID}2"

print(f"Test ID: {TEST_ID}")
print(f"Test Email: {TEST_EMAIL}")

# Global variables for test data
auth_token = None
user_data = None
animal_ids = []
buyer_ids = []
milk_record_ids = []
sale_ids = []

class TestResults:
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.errors = []
    
    def success(self, test_name):
        self.passed += 1
        print(f"✅ {test_name}")
    
    def failure(self, test_name, error):
        self.failed += 1
        self.errors.append(f"{test_name}: {error}")
        print(f"❌ {test_name}: {error}")
    
    def summary(self):
        total = self.passed + self.failed
        print(f"\n{'='*60}")
        print(f"TEST SUMMARY: {self.passed}/{total} tests passed")
        if self.errors:
            print(f"\nFAILED TESTS:")
            for error in self.errors:
                print(f"  - {error}")
        print(f"{'='*60}")
        return self.failed == 0

results = TestResults()

def make_request(method, endpoint, data=None, headers=None, expect_status=200):
    """Helper function to make HTTP requests with error handling"""
    url = f"{BASE_URL}{endpoint}"
    
    if headers is None:
        headers = {}
    
    if auth_token and 'Authorization' not in headers:
        headers['Authorization'] = f"Bearer {auth_token}"
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, params=data)
        elif method == "POST":
            headers['Content-Type'] = 'application/json'
            response = requests.post(url, headers=headers, json=data)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        else:
            raise ValueError(f"Unsupported method: {method}")
        
        if response.status_code != expect_status:
            return None, f"Expected status {expect_status}, got {response.status_code}. Response: {response.text}"
        
        if response.status_code == 204:
            return {}, None
        
        try:
            return response.json(), None
        except:
            return response.text, None
            
    except requests.exceptions.RequestException as e:
        return None, f"Request failed: {str(e)}"

def test_auth_register():
    """Test user registration"""
    test_data = {
        "email": TEST_EMAIL,
        "password": "test123",
        "name": f"Test Worker {TEST_ID}"
    }
    
    response, error = make_request("POST", "/auth/register", test_data)
    if error:
        results.failure("Auth Register", error)
        return False
    
    if not response or 'access_token' not in response:
        results.failure("Auth Register", "No access token in response")
        return False
    
    global auth_token, user_data
    auth_token = response['access_token']
    user_data = response['user']
    
    # Verify token structure
    if response['token_type'] != 'bearer':
        results.failure("Auth Register", f"Expected token_type 'bearer', got '{response['token_type']}'")
        return False
    
    # Verify user data
    if user_data['email'] != test_data['email'] or user_data['name'] != test_data['name']:
        results.failure("Auth Register", "User data mismatch in response")
        return False
    
    results.success("Auth Register")
    return True

def test_auth_login_valid():
    """Test login with valid credentials"""
    test_data = {
        "email": TEST_EMAIL,
        "password": "test123"
    }
    
    response, error = make_request("POST", "/auth/login", test_data)
    if error:
        results.failure("Auth Login Valid", error)
        return False
    
    if not response or 'access_token' not in response:
        results.failure("Auth Login Valid", "No access token in response")
        return False
    
    # Update token for subsequent tests
    global auth_token
    auth_token = response['access_token']
    
    results.success("Auth Login Valid")
    return True

def test_auth_login_invalid():
    """Test login with invalid credentials"""
    test_data = {
        "email": TEST_EMAIL,
        "password": "wrongpassword"
    }
    
    response, error = make_request("POST", "/auth/login", test_data, expect_status=401)
    if error:
        results.failure("Auth Login Invalid", error)
        return False
    
    results.success("Auth Login Invalid")
    return True

def test_auth_protected_endpoint_without_token():
    """Test accessing protected endpoint without token"""
    # Temporarily remove auth token
    global auth_token
    temp_token = auth_token
    auth_token = None
    
    # Accept both 401 and 403 as valid auth failure responses
    response, error = make_request("GET", "/animals", expect_status=403)
    if error:
        # Try 401 as well
        response, error = make_request("GET", "/animals", expect_status=401)
    
    # Restore token
    auth_token = temp_token
    
    if error:
        results.failure("Auth Protected Without Token", error)
        return False
    
    results.success("Auth Protected Without Token")
    return True

def test_create_animal_1():
    """Test creating first animal"""
    test_data = {
        "name": f"Bella-{TEST_ID}",
        "tag_id": TEST_TAG_1,
        "breed": "Holstein"
    }
    
    response, error = make_request("POST", "/animals", test_data)
    if error:
        results.failure("Create Animal 1", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Animal 1", "No ID in response")
        return False
    
    # Verify response data
    for key in ['name', 'tag_id', 'breed']:
        if response[key] != test_data[key]:
            results.failure("Create Animal 1", f"Mismatch in {key}: expected {test_data[key]}, got {response[key]}")
            return False
    
    if response['status'] != 'active':
        results.failure("Create Animal 1", f"Expected status 'active', got '{response['status']}'")
        return False
    
    animal_ids.append(response['id'])
    results.success("Create Animal 1")
    return True

def test_create_animal_2():
    """Test creating second animal"""
    test_data = {
        "name": f"Daisy-{TEST_ID}",
        "tag_id": TEST_TAG_2,
        "breed": "Jersey"
    }
    
    response, error = make_request("POST", "/animals", test_data)
    if error:
        results.failure("Create Animal 2", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Animal 2", "No ID in response")
        return False
    
    animal_ids.append(response['id'])
    results.success("Create Animal 2")
    return True

def test_get_all_animals():
    """Test getting all animals"""
    response, error = make_request("GET", "/animals")
    if error:
        results.failure("Get All Animals", error)
        return False
    
    if not isinstance(response, list):
        results.failure("Get All Animals", "Response is not a list")
        return False
    
    # Verify our animals are in the list
    tag_ids = [animal['tag_id'] for animal in response]
    if TEST_TAG_1 not in tag_ids or TEST_TAG_2 not in tag_ids:
        results.failure("Get All Animals", "Created animals not found in response")
        return False
    
    results.success("Get All Animals")
    return True

def test_create_duplicate_tag_id():
    """Test creating animal with duplicate tag_id"""
    test_data = {
        "name": "Duplicate",
        "tag_id": TEST_TAG_1,  # This should already exist
        "breed": "Holstein"
    }
    
    response, error = make_request("POST", "/animals", test_data, expect_status=400)
    if error:
        results.failure("Create Duplicate Tag ID", error)
        return False
    
    results.success("Create Duplicate Tag ID")
    return True

def test_create_milk_record_morning():
    """Test creating morning milk record"""
    if not animal_ids:
        results.failure("Create Milk Record Morning", "No animals available for testing")
        return False
    
    today = datetime.now().strftime("%Y-%m-%d")
    test_data = {
        "animal_id": animal_ids[0],
        "quantity": 15.0,
        "session": "morning",
        "date": today,
        "time": "06:00"
    }
    
    response, error = make_request("POST", "/milk-records", test_data)
    if error:
        results.failure("Create Milk Record Morning", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Milk Record Morning", "No ID in response")
        return False
    
    # Verify worker name is set
    if 'worker_name' not in response or not response['worker_name']:
        results.failure("Create Milk Record Morning", "Worker name not set")
        return False
    
    # Verify animal name is set
    if 'animal_name' not in response or not response['animal_name']:
        results.failure("Create Milk Record Morning", "Animal name not set")
        return False
    
    milk_record_ids.append(response['id'])
    results.success("Create Milk Record Morning")
    return True

def test_create_milk_record_evening():
    """Test creating evening milk record"""
    if len(animal_ids) < 2:
        results.failure("Create Milk Record Evening", "Need at least 2 animals for testing")
        return False
    
    today = datetime.now().strftime("%Y-%m-%d")
    test_data = {
        "animal_id": animal_ids[1],
        "quantity": 12.5,
        "session": "evening",
        "date": today,
        "time": "18:00"
    }
    
    response, error = make_request("POST", "/milk-records", test_data)
    if error:
        results.failure("Create Milk Record Evening", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Milk Record Evening", "No ID in response")
        return False
    
    milk_record_ids.append(response['id'])
    results.success("Create Milk Record Evening")
    return True

def test_get_all_milk_records():
    """Test getting all milk records"""
    response, error = make_request("GET", "/milk-records")
    if error:
        results.failure("Get All Milk Records", error)
        return False
    
    if not isinstance(response, list):
        results.failure("Get All Milk Records", "Response is not a list")
        return False
    
    if len(response) < 2:
        results.failure("Get All Milk Records", f"Expected at least 2 records, got {len(response)}")
        return False
    
    results.success("Get All Milk Records")
    return True

def test_get_milk_records_by_date():
    """Test getting milk records filtered by date"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    response, error = make_request("GET", "/milk-records", {"date": today})
    if error:
        results.failure("Get Milk Records By Date", error)
        return False
    
    if not isinstance(response, list):
        results.failure("Get Milk Records By Date", "Response is not a list")
        return False
    
    # All records should be from today
    for record in response:
        if record['date'] != today:
            results.failure("Get Milk Records By Date", f"Found record with wrong date: {record['date']}")
            return False
    
    results.success("Get Milk Records By Date")
    return True

def test_get_analytics():
    """Test analytics endpoint"""
    response, error = make_request("GET", "/analytics")
    if error:
        results.failure("Get Analytics", error)
        return False
    
    required_fields = ['total_milk_today', 'total_animals', 'morning_milk', 'evening_milk', 'daily_trend', 'top_producers']
    for field in required_fields:
        if field not in response:
            results.failure("Get Analytics", f"Missing field: {field}")
            return False
    
    # Verify our test records are included (we added 15.0 + 12.5 = 27.5)
    # The total might be higher due to existing data, but should include our contribution
    if response['total_milk_today'] < 27.5:
        results.failure("Get Analytics", f"Total milk today should include our test data (27.5), got {response['total_milk_today']}")
        return False
    
    # Verify our morning and evening records are included
    if response['morning_milk'] < 15.0:
        results.failure("Get Analytics", f"Morning milk should include our test data (15.0), got {response['morning_milk']}")
        return False
    
    if response['evening_milk'] < 12.5:
        results.failure("Get Analytics", f"Evening milk should include our test data (12.5), got {response['evening_milk']}")
        return False
    
    # Verify daily trend has 7 days
    if len(response['daily_trend']) != 7:
        results.failure("Get Analytics", f"Daily trend should have 7 days, got {len(response['daily_trend'])}")
        return False
    
    # Verify top producers is a list
    if not isinstance(response['top_producers'], list):
        results.failure("Get Analytics", "Top producers should be a list")
        return False
    
    results.success("Get Analytics")
    return True

def test_create_buyer_1():
    """Test creating first buyer"""
    test_data = {
        "name": "Milk Dairy",
        "contact": "9876543210",
        "address": "Market St"
    }
    
    response, error = make_request("POST", "/buyers", test_data)
    if error:
        results.failure("Create Buyer 1", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Buyer 1", "No ID in response")
        return False
    
    # Verify response data
    for key in ['name', 'contact', 'address']:
        if response[key] != test_data[key]:
            results.failure("Create Buyer 1", f"Mismatch in {key}: expected {test_data[key]}, got {response[key]}")
            return False
    
    buyer_ids.append(response['id'])
    results.success("Create Buyer 1")
    return True

def test_create_buyer_2():
    """Test creating second buyer"""
    test_data = {
        "name": "Local Coop",
        "contact": "9876543211"
    }
    
    response, error = make_request("POST", "/buyers", test_data)
    if error:
        results.failure("Create Buyer 2", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Buyer 2", "No ID in response")
        return False
    
    buyer_ids.append(response['id'])
    results.success("Create Buyer 2")
    return True

def test_get_all_buyers():
    """Test getting all buyers"""
    response, error = make_request("GET", "/buyers")
    if error:
        results.failure("Get All Buyers", error)
        return False
    
    if not isinstance(response, list):
        results.failure("Get All Buyers", "Response is not a list")
        return False
    
    if len(response) < 2:
        results.failure("Get All Buyers", f"Expected at least 2 buyers, got {len(response)}")
        return False
    
    results.success("Get All Buyers")
    return True

def test_create_sale():
    """Test creating a sale"""
    if not buyer_ids:
        results.failure("Create Sale", "No buyers available for testing")
        return False
    
    today = datetime.now().strftime("%Y-%m-%d")
    test_data = {
        "buyer_id": buyer_ids[0],
        "quantity": 25.0,
        "price_per_liter": 50.0,
        "date": today
    }
    
    response, error = make_request("POST", "/sales", test_data)
    if error:
        results.failure("Create Sale", error)
        return False
    
    if not response or 'id' not in response:
        results.failure("Create Sale", "No ID in response")
        return False
    
    # Verify total amount calculation
    expected_total = 25.0 * 50.0  # 1250.0
    if response['total_amount'] != expected_total:
        results.failure("Create Sale", f"Total amount calculation wrong: expected {expected_total}, got {response['total_amount']}")
        return False
    
    # Verify buyer name is set
    if 'buyer_name' not in response or not response['buyer_name']:
        results.failure("Create Sale", "Buyer name not set")
        return False
    
    sale_ids.append(response['id'])
    results.success("Create Sale")
    return True

def test_get_all_sales():
    """Test getting all sales"""
    response, error = make_request("GET", "/sales")
    if error:
        results.failure("Get All Sales", error)
        return False
    
    if not isinstance(response, list):
        results.failure("Get All Sales", "Response is not a list")
        return False
    
    if len(response) < 1:
        results.failure("Get All Sales", f"Expected at least 1 sale, got {len(response)}")
        return False
    
    results.success("Get All Sales")
    return True

def test_get_sales_by_date():
    """Test getting sales filtered by date"""
    today = datetime.now().strftime("%Y-%m-%d")
    
    response, error = make_request("GET", "/sales", {"date": today})
    if error:
        results.failure("Get Sales By Date", error)
        return False
    
    if not isinstance(response, list):
        results.failure("Get Sales By Date", "Response is not a list")
        return False
    
    # All sales should be from today
    for sale in response:
        if sale['date'] != today:
            results.failure("Get Sales By Date", f"Found sale with wrong date: {sale['date']}")
            return False
    
    results.success("Get Sales By Date")
    return True

def test_delete_animal():
    """Test deleting an animal"""
    if not animal_ids:
        results.failure("Delete Animal", "No animals available for testing")
        return False
    
    animal_id = animal_ids[0]
    response, error = make_request("DELETE", f"/animals/{animal_id}")
    if error:
        results.failure("Delete Animal", error)
        return False
    
    # Verify animal is no longer in active list
    response, error = make_request("GET", "/animals")
    if error:
        results.failure("Delete Animal", f"Failed to verify deletion: {error}")
        return False
    
    # Check that the deleted animal is not in the active list
    active_ids = [animal['id'] for animal in response]
    if animal_id in active_ids:
        results.failure("Delete Animal", "Animal still appears in active list after deletion")
        return False
    
    results.success("Delete Animal")
    return True

def run_all_tests():
    """Run all tests in sequence"""
    print("Starting Milk Tracker App Backend API Tests...")
    print(f"Backend URL: {BASE_URL}")
    print("="*60)
    
    # Authentication Tests
    print("\n🔐 AUTHENTICATION TESTS")
    test_auth_register()
    test_auth_login_valid()
    test_auth_login_invalid()
    test_auth_protected_endpoint_without_token()
    
    # Animal Management Tests
    print("\n🐄 ANIMAL MANAGEMENT TESTS")
    test_create_animal_1()
    test_create_animal_2()
    test_get_all_animals()
    test_create_duplicate_tag_id()
    
    # Milk Records Tests
    print("\n🥛 MILK RECORDS TESTS")
    test_create_milk_record_morning()
    test_create_milk_record_evening()
    test_get_all_milk_records()
    test_get_milk_records_by_date()
    
    # Analytics Tests
    print("\n📊 ANALYTICS TESTS")
    test_get_analytics()
    
    # Buyer Management Tests
    print("\n🏪 BUYER MANAGEMENT TESTS")
    test_create_buyer_1()
    test_create_buyer_2()
    test_get_all_buyers()
    
    # Sales Tests
    print("\n💰 SALES TESTS")
    test_create_sale()
    test_get_all_sales()
    test_get_sales_by_date()
    
    # Cleanup Tests
    print("\n🗑️ CLEANUP TESTS")
    test_delete_animal()
    
    # Final Summary
    success = results.summary()
    return success

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)