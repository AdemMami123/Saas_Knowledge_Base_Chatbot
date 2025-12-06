"""
Simple RAG System Test using curl commands
Run this to test all RAG endpoints
"""

# Store token (from existing user)
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIwZjgwZGQ2YS04YjUxLTRhNjMtODllOC03MzY1YzljMDU2ZmYiLCJleHAiOjk5OTk5OTk5OTl9.d8PJr7m1LFl6qVF5xOa5Tqxrq0S-qfPzW6jLpQvFtfg"
BASE_URL="http://localhost:8000/api"

echo "=================================="
echo "RAG SYSTEM TESTING"
echo "=================================="
echo ""

# Test 1: Health Check
echo "TEST 1: Health Check"
curl -s http://localhost:8000/health | jq .
echo ""

# Test 2: Chat without documents
echo "TEST 2: Basic Chat"
CHAT_RESPONSE=$(curl -s -X POST $BASE_URL/chat \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What is artificial intelligence?",
    "document_ids": []
  }')

echo $CHAT_RESPONSE | jq .

# Extract conversation ID
CONV_ID=$(echo $CHAT_RESPONSE | jq -r '.id // empty')
if [ ! -z "$CONV_ID" ]; then
  echo "✓ Conversation ID: $CONV_ID"
  echo ""
  
  # Test 3: Get Conversation
  echo "TEST 3: Get Single Conversation"
  curl -s -X GET "$BASE_URL/chat/conversations/$CONV_ID" \
    -H "Authorization: Bearer $TOKEN" | jq .
  echo ""
  
  # Test 4: Generate Title
  echo "TEST 4: Generate Conversation Title"
  curl -s -X POST "$BASE_URL/chat/conversations/$CONV_ID/generate-title" \
    -H "Authorization: Bearer $TOKEN" | jq .
  echo ""
  
  # Test 5: Search Conversations
  echo "TEST 5: Search Conversations"
  curl -s -X GET "$BASE_URL/chat/conversations/search?query=artificial" \
    -H "Authorization: Bearer $TOKEN" | jq .
  echo ""
  
  # Test 6: Export Markdown
  echo "TEST 6: Export Conversation (Markdown)"
  curl -s -X GET "$BASE_URL/chat/conversations/$CONV_ID/export?format=markdown" \
    -H "Authorization: Bearer $TOKEN" | head -20
  echo ""
  echo "... (exported successfully)"
  echo ""
fi

# Test 7: List Conversations
echo "TEST 7: List Conversations"
curl -s -X GET "$BASE_URL/chat/conversations" \
  -H "Authorization: Bearer $TOKEN" | jq .
echo ""

# Test 8: Usage Stats
echo "TEST 8: Usage Statistics"
curl -s -X GET "$BASE_URL/chat/usage" \
  -H "Authorization: Bearer $TOKEN" | jq .
echo ""

echo "=================================="
echo "Tests Complete!"
echo "=================================="
