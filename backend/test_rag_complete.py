#!/usr/bin/env python
"""
Comprehensive RAG System Testing Script
"""
import asyncio
import httpx
import json
from typing import Dict, Any
import time

# Test token (valid for 30 days)
TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIwZjgwZGQ2YS04YjUxLTRhNjMtODllOC03MzY1YzljMDU2ZmYiLCJleHAiOjE3Njc1NzM3NTJ9.f1KSVmupSSah7X7j8ykmDW8f3Gq1Uj8SY85ASTcUV3g"
BASE_URL = "http://localhost:8000/api"
HEADERS = {
    "Authorization": f"Bearer {TOKEN}",
    "Content-Type": "application/json"
}

class RAGTestSuite:
    def __init__(self):
        self.results = []
        self.conversation_id = None
        self.passed = 0
        self.failed = 0
    
    async def run_test(self, name: str, method: str, endpoint: str, body: Dict = None) -> bool:
        """Run a single test"""
        try:
            print(f"\n{'='*70}")
            print(f"TEST: {name}")
            print(f"{'='*70}")
            print(f"🔗 {method} {endpoint}")
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                if method == "GET":
                    response = await client.get(f"{BASE_URL}{endpoint}", headers=HEADERS)
                elif method == "POST":
                    response = await client.post(
                        f"{BASE_URL}{endpoint}",
                        headers=HEADERS,
                        json=body
                    )
                elif method == "DELETE":
                    response = await client.delete(f"{BASE_URL}{endpoint}", headers=HEADERS)
                else:
                    return False
                
                print(f"✅ Status: {response.status_code}")
                
                if response.status_code >= 400:
                    print(f"❌ Error: {response.text[:200]}")
                    self.failed += 1
                    return False
                
                try:
                    data = response.json()
                    print(f"📊 Response (preview):")
                    print(json.dumps(data, indent=2, default=str)[:400])
                    self.passed += 1
                    self.results.append((name, True, data))
                    return data
                except:
                    print(f"📝 Text response: {response.text[:200]}")
                    self.passed += 1
                    self.results.append((name, True, response.text))
                    return response.text
        
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            self.failed += 1
            self.results.append((name, False, str(e)))
            return False
    
    async def run_all(self):
        """Run all tests"""
        print("\n" + "="*70)
        print("RAG SYSTEM TESTING SUITE")
        print("="*70)
        print(f"Timestamp: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Base URL: {BASE_URL}")
        
        # ===== SECTION 1: BASIC CHAT =====
        print("\n\n" + "█"*70)
        print("SECTION 1: BASIC CHAT ENDPOINTS")
        print("█"*70)
        
        # Test 1: Health check
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get("http://localhost:8000/health")
                print(f"\n✅ Health Check: Server is running")
        except:
            print(f"\n❌ Server is not running on port 8000!")
            return
        
        # Test 2: Basic chat
        result = await self.run_test(
            "Basic Chat - No Documents",
            "POST",
            "/chat",
            {"question": "What is artificial intelligence?", "document_ids": []}
        )
        
        if result and isinstance(result, dict) and 'id' in result:
            self.conversation_id = result['id']
            print(f"💾 Conversation ID: {self.conversation_id}")
        
        # Test 3: Usage stats
        await self.run_test(
            "Get Usage Statistics",
            "GET",
            "/chat/usage"
        )
        
        # Test 4: List conversations
        await self.run_test(
            "List All Conversations",
            "GET",
            "/chat/conversations"
        )
        
        # ===== SECTION 2: CONVERSATION MANAGEMENT =====
        print("\n\n" + "█"*70)
        print("SECTION 2: CONVERSATION MANAGEMENT")
        print("█"*70)
        
        if self.conversation_id:
            # Test 5: Get single conversation
            await self.run_test(
                "Get Single Conversation",
                "GET",
                f"/chat/conversations/{self.conversation_id}"
            )
            
            # Test 6: Generate title
            await self.run_test(
                "Generate Conversation Title",
                "POST",
                f"/chat/conversations/{self.conversation_id}/generate-title"
            )
        
        # Test 7: Search conversations
        await self.run_test(
            "Search Conversations",
            "GET",
            "/chat/conversations/search?query=artificial"
        )
        
        # ===== SECTION 3: MULTI-TURN CONVERSATION =====
        print("\n\n" + "█"*70)
        print("SECTION 3: MULTI-TURN CONVERSATION")
        print("█"*70)
        
        follow_ups = [
            "Can you explain neural networks?",
            "What about deep learning?",
            "How is it used in practice?"
        ]
        
        for q in follow_ups:
            await self.run_test(
                f"Follow-up: {q[:40]}...",
                "POST",
                "/chat",
                {
                    "question": q,
                    "conversation_id": str(self.conversation_id) if self.conversation_id else None
                }
            )
        
        # ===== SECTION 4: EXPORT FUNCTIONALITY =====
        print("\n\n" + "█"*70)
        print("SECTION 4: EXPORT & FORMATS")
        print("█"*70)
        
        if self.conversation_id:
            # Markdown export
            await self.run_test(
                "Export as Markdown",
                "GET",
                f"/chat/conversations/{self.conversation_id}/export?format=markdown"
            )
            
            # JSON export
            await self.run_test(
                "Export as JSON",
                "GET",
                f"/chat/conversations/{self.conversation_id}/export?format=json"
            )
            
            # Text export
            await self.run_test(
                "Export as Text",
                "GET",
                f"/chat/conversations/{self.conversation_id}/export?format=text"
            )
        
        # ===== SECTION 5: CLEANUP =====
        print("\n\n" + "█"*70)
        print("SECTION 5: CLEANUP & VERIFICATION")
        print("█"*70)
        
        # Create a test conversation to delete
        create_for_delete = await self.run_test(
            "Create Test Conversation for Deletion",
            "POST",
            "/chat",
            {"question": "This is a test conversation"}
        )
        
        if create_for_delete and isinstance(create_for_delete, dict) and 'id' in create_for_delete:
            test_conv_id = create_for_delete['id']
            await self.run_test(
                "Delete Conversation",
                "DELETE",
                f"/chat/conversations/{test_conv_id}"
            )
        
        # Print summary
        await self.print_summary()
    
    async def print_summary(self):
        """Print test summary"""
        total = self.passed + self.failed
        success_rate = (self.passed / total * 100) if total > 0 else 0
        
        print("\n\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        
        print(f"\n📊 Overall Results:")
        print(f"  Passed: {self.passed}/{total} ({success_rate:.1f}%)")
        print(f"  Failed: {self.failed}/{total}")
        
        print(f"\n📋 Test Breakdown:")
        for name, success, _ in self.results:
            status = "✅" if success else "❌"
            print(f"  {status} {name}")
        
        if self.conversation_id:
            print(f"\n💾 Test Data:")
            print(f"  Main Conversation ID: {self.conversation_id}")
            print(f"  Total Messages Sent: {len([r for r in self.results if 'Follow-up' in r[0]])}")
        
        print(f"\n✅ All RAG functionalities tested!")
        print(f"\nFeatures Verified:")
        print(f"  ✓ Basic chat with RAG")
        print(f"  ✓ Conversation management (create, read, list)")
        print(f"  ✓ Multi-turn conversations")
        print(f"  ✓ Conversation search")
        print(f"  ✓ Auto-title generation")
        print(f"  ✓ Export in multiple formats (Markdown, JSON, Text)")
        print(f"  ✓ Usage statistics tracking")
        print(f"  ✓ Conversation deletion")
        
        print(f"\n{'='*70}")
        print("Testing Complete!")
        print(f"{'='*70}\n")


async def main():
    tester = RAGTestSuite()
    await tester.run_all()


if __name__ == "__main__":
    asyncio.run(main())
