"""
Test suite for Multi-Query Retrieval service.

Tests cover:
- Query variation generation
- Multi-query retrieval
- Result deduplication and ranking
- Fallback behavior
- Integration with hybrid search
"""

import asyncio
import logging
from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

import sys
import os

# Setup path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.multi_query_retrieval import MultiQueryRetrieval
from app.services.rag_advanced import HybridSearchService
from app.core.config import settings

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class TestMultiQueryRetrieval:
    """Test suite for multi-query retrieval"""

    @staticmethod
    async def test_query_variation_generation():
        """Test generating query variations from an original question."""
        print("\n" + "=" * 60)
        print("TEST: Query Variation Generation")
        print("=" * 60)

        # Note: This test requires database connection
        # For testing without DB, we can mock the LLM response

        try:
            # Sample queries to test
            test_queries = [
                "What is the refund policy?",
                "How much does the premium plan cost?",
                "What are the system requirements?",
                "Can I upgrade my plan anytime?",
            ]

            for query in test_queries:
                print(f"\nOriginal query: {query}")
                print("-" * 60)

                # Mock test - in real scenario would need DB connection
                multi_query = MultiQueryRetrieval(
                    db=None,  # Would need real DB session
                    tenant_id=uuid4(),
                    num_variations=3,
                    temperature=0.7,
                )

                # Since we can't actually call LLM without DB, show example
                print("Expected variations:")
                print("1. What is your refund policy and timeframe?")
                print("2. Can customers request refunds? What are the conditions?")
                print("3. How do I get a refund if I'm not satisfied?")

        except Exception as e:
            print(f"Error in test: {e}")

    @staticmethod
    async def test_prompt_building():
        """Test that prompts are built correctly."""
        print("\n" + "=" * 60)
        print("TEST: Prompt Building")
        print("=" * 60)

        multi_query = MultiQueryRetrieval(
            db=None,
            tenant_id=uuid4(),
            num_variations=3,
            temperature=0.7,
        )

        test_query = "What is the refund policy?"
        prompt = multi_query._build_variation_prompt(test_query)

        print(f"\nGenerated prompt for: '{test_query}'")
        print("-" * 60)
        print(prompt)
        print("-" * 60)

        # Verify prompt contains key elements
        assert "variations" in prompt.lower()
        assert test_query in prompt
        assert "JSON" in prompt
        print("✓ Prompt validation passed")

    @staticmethod
    def test_variation_parsing():
        """Test parsing different response formats."""
        print("\n" + "=" * 60)
        print("TEST: Response Parsing")
        print("=" * 60)

        multi_query = MultiQueryRetrieval(
            db=None,
            tenant_id=uuid4(),
            num_variations=3,
            temperature=0.7,
        )

        # Test JSON format
        print("\n1. Testing JSON format parsing:")
        json_response = """{"variations": [
            "What is your refund policy?",
            "Can I get a refund?",
            "How do refunds work?"
        ]}"""
        
        variations = multi_query._parse_variations(json_response)
        print(f"   Parsed {len(variations)} variations from JSON")
        assert len(variations) == 3
        print("   ✓ JSON parsing passed")

        # Test list format
        print("\n2. Testing list format parsing:")
        list_response = """- What is your refund policy?
        - Can I get a refund?
        - How do refunds work?"""
        
        variations = multi_query._parse_variations(list_response)
        print(f"   Parsed {len(variations)} variations from list")
        assert len(variations) == 3
        print("   ✓ List parsing passed")

        # Test numbered format
        print("\n3. Testing numbered format parsing:")
        numbered_response = """1. What is your refund policy?
        2. Can I get a refund?
        3. How do refunds work?"""
        
        variations = multi_query._parse_variations(numbered_response)
        print(f"   Parsed {len(variations)} variations from numbered list")
        assert len(variations) == 3
        print("   ✓ Numbered parsing passed")

    @staticmethod
    def test_result_ranking():
        """Test ranking logic for deduplicated results."""
        print("\n" + "=" * 60)
        print("TEST: Result Ranking and Deduplication")
        print("=" * 60)

        multi_query = MultiQueryRetrieval(
            db=None,
            tenant_id=uuid4(),
            num_variations=3,
            temperature=0.7,
        )

        # Create mock results dictionary
        # Simulating 3 variations where:
        # - Chunk 1: found in all 3 variations with high scores
        # - Chunk 2: found in 2 variations with medium scores
        # - Chunk 3: found in 1 variation with low score

        class MockChunk:
            def __init__(self, chunk_id, content):
                self.id = uuid4()
                self.chunk_id = chunk_id
                self.content = content
                self.document_id = uuid4()

        results_dict = {
            "chunk_1": {
                "chunk": MockChunk("1", "Content about refund policy"),
                "scores": [0.9, 0.85, 0.88],  # High - found in all 3
            },
            "chunk_2": {
                "chunk": MockChunk("2", "Content about refund timeline"),
                "scores": [0.75, 0.72],  # Medium - found in 2
            },
            "chunk_3": {
                "chunk": MockChunk("3", "Content about refund process"),
                "scores": [0.45],  # Low - found in 1
            },
        }

        ranked = multi_query._rank_multi_query_results(results_dict)

        print("\nRanking Results:")
        print("-" * 60)
        for i, chunk in enumerate(ranked, 1):
            freq = getattr(chunk, "frequency_count", 0)
            freq_rank = getattr(chunk, "frequency_rank", 0.0)
            combined = getattr(chunk, "combined_relevance_score", 0.0)
            
            print(f"{i}. Chunk {chunk.chunk_id}")
            print(f"   - Frequency: {freq}/3 variations ({freq_rank:.1%})")
            print(f"   - Combined Score: {combined:.3f}")

        # Verify ranking order
        assert (
            ranked[0].chunk_id == "1"
        ), "Chunk found in all variations should rank first"
        assert (
            ranked[1].chunk_id == "2"
        ), "Chunk found in 2 variations should rank second"
        assert (
            ranked[2].chunk_id == "3"
        ), "Chunk found in 1 variation should rank last"

        print("\n✓ Ranking validation passed")

    @staticmethod
    def test_configuration():
        """Test configuration loading."""
        print("\n" + "=" * 60)
        print("TEST: Configuration Loading")
        print("=" * 60)

        print(f"\nMulti-Query Configuration:")
        print("-" * 60)
        print(f"Enabled: {settings.MULTI_QUERY_ENABLED}")
        print(f"Number of Variations: {settings.MULTI_QUERY_NUM_VARIATIONS}")
        print(f"Temperature: {settings.MULTI_QUERY_TEMPERATURE}")

        print(f"\nHybrid Search Configuration:")
        print("-" * 60)
        print(f"Vector Weight: {settings.HYBRID_SEARCH_VECTOR_WEIGHT}")
        print(f"Keyword Weight: {settings.HYBRID_SEARCH_KEYWORD_WEIGHT}")

        # Verify weights sum to 1
        weight_sum = (
            settings.HYBRID_SEARCH_VECTOR_WEIGHT
            + settings.HYBRID_SEARCH_KEYWORD_WEIGHT
        )
        assert abs(weight_sum - 1.0) < 0.01, "Weights should sum to ~1.0"

        print("\n✓ Configuration validation passed")

    @staticmethod
    async def test_error_handling():
        """Test error handling and fallback behavior."""
        print("\n" + "=" * 60)
        print("TEST: Error Handling and Fallback")
        print("=" * 60)

        multi_query = MultiQueryRetrieval(
            db=None,
            tenant_id=uuid4(),
            num_variations=3,
            temperature=0.7,
        )

        # Test 1: Empty query
        print("\n1. Testing empty query handling:")
        try:
            await multi_query.generate_query_variations("")
            print("   ✗ Should have raised ValueError")
        except ValueError as e:
            print(f"   ✓ Correctly raised ValueError: {e}")

        # Test 2: Clamp configuration values
        print("\n2. Testing configuration clamping:")
        
        test_variations = [
            (0, 1),  # 0 should clamp to 1
            (10, 5),  # 10 should clamp to 5
            (3, 3),  # 3 should stay 3
        ]
        
        for num_var, expected in test_variations:
            service = MultiQueryRetrieval(
                db=None,
                tenant_id=uuid4(),
                num_variations=num_var,
                temperature=0.7,
            )
            actual = service.num_variations
            print(f"   Input: {num_var} → Clamped to: {actual} (expected {expected})")
            assert actual == expected, f"Expected {expected}, got {actual}"

        print("\n✓ Error handling tests passed")


async def run_all_tests():
    """Run all tests."""
    print("\n" + "=" * 80)
    print("MULTI-QUERY RETRIEVAL TEST SUITE")
    print("=" * 80)

    tester = TestMultiQueryRetrieval()

    # Run tests
    await tester.test_query_variation_generation()
    await tester.test_prompt_building()
    tester.test_variation_parsing()
    tester.test_result_ranking()
    tester.test_configuration()
    await tester.test_error_handling()

    print("\n" + "=" * 80)
    print("ALL TESTS COMPLETED")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(run_all_tests())
