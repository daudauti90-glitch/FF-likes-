import requests
import sys
import json
from datetime import datetime

class DMAIAPITester:
    def __init__(self, base_url="https://expert-ai-engine.preview.emergentagent.com"):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        self.tests_run = 0
        self.tests_passed = 0
        self.user_data = None
        self.chat_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, cookies=None):
        """Run a single API test"""
        url = f"{self.base_url}/api/{endpoint}"
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = self.session.get(url)
            elif method == 'POST':
                response = self.session.post(url, json=data)
            elif method == 'PUT':
                response = self.session.put(url, json=data)
            elif method == 'DELETE':
                response = self.session.delete(url)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error: {response.text}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root API", "GET", "", 200)

    def test_register_user(self):
        """Test user registration"""
        test_user_data = {
            "name": "Test User",
            "email": f"test_{datetime.now().strftime('%H%M%S')}@test.com",
            "password": "TestPass123!"
        }
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data=test_user_data
        )
        if success:
            self.user_data = response
        return success

    def test_admin_login(self):
        """Test admin login with provided credentials"""
        admin_data = {
            "email": "admin@dmai.com",
            "password": "Admin@123"
        }
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data=admin_data
        )
        if success:
            self.user_data = response
        return success

    def test_auth_me(self):
        """Test /auth/me endpoint"""
        return self.run_test("Auth Me", "GET", "auth/me", 200)

    def test_create_chat(self):
        """Test creating a new chat"""
        chat_data = {"title": "Test Chat"}
        success, response = self.run_test(
            "Create Chat",
            "POST",
            "chats",
            200,
            data=chat_data
        )
        if success and 'id' in response:
            self.chat_id = response['id']
        return success

    def test_get_chats(self):
        """Test getting chat list"""
        return self.run_test("Get Chats", "GET", "chats", 200)

    def test_send_message(self):
        """Test sending a message"""
        if not self.chat_id:
            print("❌ No chat ID available for message test")
            return False
        
        message_data = {
            "chat_id": self.chat_id,
            "content": "Hello, this is a test message"
        }
        return self.run_test(
            "Send Message",
            "POST",
            "messages",
            200,
            data=message_data
        )

    def test_get_chat_details(self):
        """Test getting specific chat details"""
        if not self.chat_id:
            print("❌ No chat ID available for chat details test")
            return False
        
        return self.run_test(
            "Get Chat Details",
            "GET",
            f"chats/{self.chat_id}",
            200
        )

    def test_update_chat_title(self):
        """Test updating chat title"""
        if not self.chat_id:
            print("❌ No chat ID available for update test")
            return False
        
        update_data = {"title": "Updated Test Chat"}
        return self.run_test(
            "Update Chat Title",
            "PUT",
            f"chats/{self.chat_id}",
            200,
            data=update_data
        )

    def test_delete_chat(self):
        """Test deleting a chat"""
        if not self.chat_id:
            print("❌ No chat ID available for delete test")
            return False
        
        return self.run_test(
            "Delete Chat",
            "DELETE",
            f"chats/{self.chat_id}",
            200
        )

    def test_logout(self):
        """Test logout"""
        return self.run_test("Logout", "POST", "auth/logout", 200)

def main():
    print("🚀 Starting DM AI Backend API Tests")
    print("=" * 50)
    
    tester = DMAIAPITester()
    
    # Test sequence
    tests = [
        ("Root API", tester.test_root_endpoint),
        ("Admin Login", tester.test_admin_login),
        ("Auth Me", tester.test_auth_me),
        ("Create Chat", tester.test_create_chat),
        ("Get Chats", tester.test_get_chats),
        ("Send Message", tester.test_send_message),
        ("Get Chat Details", tester.test_get_chat_details),
        ("Update Chat Title", tester.test_update_chat_title),
        ("Delete Chat", tester.test_delete_chat),
        ("User Registration", tester.test_register_user),
        ("Logout", tester.test_logout),
    ]
    
    for test_name, test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"❌ {test_name} failed with exception: {str(e)}")
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())