"""
RAG System Testing Script
Tests all RAG functionalities comprehensively
"""

import asyncio
import httpx
import json
from typing import Dict, Any, Optional
from datetime import datetime

# Configuration
BASE_URL = "http://localhost:8000/api"
HEADERS = {
    "Content-Type": "application/json",
    "Authorization": "Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIwZjgwZGQ2YS04YjUxLTRhNjMtODllOC03MzY1YzljMDU2ZmYiLCJleHAiOjk5OTk5OTk5OTl9.d8PJr7m1LFl6qVF5xOa5Tqxrq0S-qfPzW6jLpQvFtfg"
}

class RAGTester:
    def __init__(self):
        self.client = httpx.AsyncClient(timeout=30.0)
        self.test_results = []
        self.conversation_id = None
        self.message_count = 0
    
    async def test(self, name: str, method: str, endpoint: str, **kwargs) -> Dict[str, Any]:
        """Run a single test"""
        url = f"{BASE_URL}{endpoint}"
        try:
            print(f"\n{'='*70}")
            print(f"TEST: {name}")
            print(f"{'='*70}")
            print(f"🔗 {method} {endpoint}")
            
            response = await self.client.request(
                method=method,
                url=url,
                headers=HEADERS,
                **kwargs
            )
            
            print(f"✅ Status Code: {response.status_code}")
            
            try:
                data = response.json()
                print(f"📋 Response Preview:")
                print(json.dumps(data, indent=2)[:500])
                if len(json.dumps(data, indent=2)) > 500:
                    print("... (truncated)")
            except:
                print(f"📝 Response: {response.text[:200]}")
            
            result = {
                "name": name,
                "method": method,
                "endpoint": endpoint,
                "status_code": response.status_code,
                "success": 200 <= response.status_code < 300,
                "data": response.json() if response.headers.get('content-type', '').startswith('application/json') else response.text
            }
            
            self.test_results.append(result)
            return result
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            result = {
                "name": name,
                "method": method,
                "endpoint": endpoint,
                "status_code": 0,
                "success": False,
                "error": str(e)
            }
            self.test_results.append(result)
            return result
    
    async def run_all_tests(self):
        """Run all RAG system tests"""
        print("\n" + "="*70)
        print("RAG SYSTEM TESTING SUITE")
        print("="*70)
        print(f"Timestamp: {datetime.now().isoformat()}")
        print(f"Base URL: {BASE_URL}")
        
        # Test 1: Basic Chat (No documents)
        print("\n\n" + "█"*70)
        print("SECTION 1: BASIC CHAT ENDPOINTS")
        print("█"*70)
        
        result1 = await self.test(
            "Chat without documents",
            "POST",
            "/chat",
            json={
                "question": "What is machine learning?",
                "document_ids": []
            }
        )
        
        if result1['success'] and 'id' in result1['data']:
            self.conversation_id = result1['data']['id']
            print(f"💾 Conversation ID stored: {self.conversation_id}")
        
        # Test 2: Get Usage Stats
        await self.test(
            "Get usage statistics",
            "GET",
            "/chat/usage"
        )
        
        # Test 3: List Conversations
        await self.test(
            "List conversations",
            "GET",
            "/chat/conversations"
        )
        
        # Test 4: Get Specific Conversation
        if self.conversation_id:
            await self.test(
                "Get single conversation",
                "GET",
                f"/chat/conversations/{self.conversation_id}"
            )
        
        # Test 5: Search Conversations
        await self.test(
            "Search conversations",
            "GET",
            "/chat/conversations/search?query=machine"
        )
        
        # Test 6: Generate Conversation Title
        if self.conversation_id:
            await self.test(
                "Generate conversation title",
                "POST",
                f"/chat/conversations/{self.conversation_id}/generate-title"
            )
        
        # Test 7: Export Conversation
        if self.conversation_id:
            await self.test(
                "Export conversation (Markdown)",
                "GET",
                f"/chat/conversations/{self.conversation_id}/export?format=markdown"
            )
        
        # Test 8: Follow-up Chat Message
        if self.conversation_id:
            await self.test(
                "Follow-up chat message",
                "POST",
                "/chat",
                json={
                    "question": "Can you elaborate on neural networks?",
                    "conversation_id": str(self.conversation_id)
                }
            )
        
        # Test 9: Streaming Chat
        print("\n\n" + "█"*70)
        print("SECTION 2: STREAMING ENDPOINT")
        print("█"*70)
        
        await self.test_streaming_chat()
        
        # Test 10: Export Conversations (JSON format)
        if self.conversation_id:
            await self.test(
                "Export conversation (JSON)",
                "GET",
                f"/chat/conversations/{self.conversation_id}/export?format=json"
            )
        
        # Test 11: Test with multiple messages
        print("\n\n" + "█"*70)
        print("SECTION 3: MULTI-TURN CONVERSATION")
        print("█"*70)
        
        questions = [
            "What are the main benefits of deep learning?",
            "How does backpropagation work?",
            "What's the difference between supervised and unsupervised learning?"
        ]
        
        for q in questions:
            await self.test(
                f"Multi-turn: {q[:40]}...",
                "POST",
                "/chat",
                json={
                    "question": q,
                    "conversation_id": str(self.conversation_id) if self.conversation_id else None
                }
            )
            self.message_count += 1
        
        # Test 12: Delete Conversation
        print("\n\n" + "█"*70)
        print("SECTION 4: CONVERSATION MANAGEMENT")
        print("█"*70)
        
        # Create a test conversation to delete
        delete_test = await self.test(
            "Create conversation for deletion",
            "POST",
            "/chat",
            json={"question": "This is a test"}
        )
        
        if delete_test['success'] and 'id' in delete_test['data']:
            delete_id = delete_test['data']['id']
            await self.test(
                "Delete conversation",
                "DELETE",
                f"/chat/conversations/{delete_id}"
            )
        
        # Summary
        await self.print_summary()
    
    async def test_streaming_chat(self):
        """Test streaming endpoint"""
        print("\nTesting streaming chat with Server-Sent Events...")
        
        try:
            async with self.client.stream(
                "POST",
                f"{BASE_URL}/chat/stream",
                json={"question": "Explain quantum computing in 3 sentences"},
                headers=HEADERS
            ) as response:
                print(f"✅ Status Code: {response.status_code}")
                print(f"Content-Type: {response.headers.get('content-type', 'unknown')}")
                
                tokens_received = 0
                full_response = ""
                
                async for line in response.aiter_lines():
                    if line.startswith("data: "):
                        try:
                            data = json.loads(line[6:])
                            if data.get('type') == 'token':
                                tokens_received += 1
                                full_response += data.get('content', '')
                            elif data.get('type') == 'sources':
                                print(f"📚 Sources: {len(data.get('content', []))} documents")
                            elif data.get('type') == 'done':
                                print(f"✅ Streaming complete!")
                        except:
                            pass
                
                print(f"📊 Tokens received: {tokens_received}")
                print(f"📝 Response preview: {full_response[:200]}...")
                
                self.test_results.append({
                    "name": "Streaming chat",
                    "method": "POST",
                    "endpoint": "/chat/stream",
                    "status_code": response.status_code,
                    "success": response.status_code == 200,
                    "tokens": tokens_received
                })
        
        except Exception as e:
            print(f"❌ Streaming error: {str(e)}")
            self.test_results.append({
                "name": "Streaming chat",
                "method": "POST",
                "endpoint": "/chat/stream",
                "status_code": 0,
                "success": False,
                "error": str(e)
            })
    
    async def print_summary(self):
        """Print test summary"""
        print("\n\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        
        successful = sum(1 for r in self.test_results if r.get('success', False))
        total = len(self.test_results)
        
        print(f"\n📊 Results: {successful}/{total} tests passed ({successful*100//total}%)")
        
        print(f"\n📝 Test Details:")
        print(f"  Total conversation messages: {self.message_count}")
        if self.conversation_id:
            print(f"  Final conversation ID: {self.conversation_id}")
        
        print(f"\n📋 Test Breakdown:")
        for result in self.test_results:
            status = "✅" if result.get('success') else "❌"
            print(f"  {status} {result['name']}")
            if not result.get('success'):
                print(f"     Error: {result.get('error', 'Unknown error')}")
        
        print(f"\n{'='*70}")
        print("Testing Complete!")
        print(f"{'='*70}\n")


async def main():
    tester = RAGTester()
    try:
        await tester.run_all_tests()
    except KeyboardInterrupt:
        print("\n\nTesting interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Fatal error: {str(e)}")
    finally:
        await tester.client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
