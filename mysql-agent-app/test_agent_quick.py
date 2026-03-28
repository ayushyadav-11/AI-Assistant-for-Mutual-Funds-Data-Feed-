"""
Streamlined Agent Validation Test
Quick validation of core agent functionality with visualizations.
"""

import requests
import json
import time
from datetime import datetime

API_BASE_URL = "http://localhost:8000"

# Streamlined test scenarios
TEST_QUERIES = [
    {
        "name": "Top AMCs with Bar Chart",
        "question": "Show me the top 5 AMCs by total AUM with a bar chart",
        "expect_chart": True,
        "expect_table": True
    },
    {
        "name": "Scheme Distribution Pie Chart",
        "question": "Show me the distribution of schemes by category as a pie chart",
        "expect_chart": True
    },
    {
        "name": "Simple Scheme Count",
        "question": "How many schemes are there in total?",
        "expect_chart": False
    },
    {
        "name": "Fund Manager List",
        "question": "List the top 10 fund managers",
        "expect_chart": False,
        "expect_table": True
    }
]

def run_query(query_spec):
    """Execute a single query and validate."""
    print(f"\n{'='*80}")
    print(f"TEST: {query_spec['name']}")
    print(f"QUERY: {query_spec['question']}")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query/structured",
            json={"question": query_spec['question']},
            timeout=90
        )
        
        elapsed = time.time() - start_time
        
        if response.status_code != 200:
            print(f"❌ FAILED: HTTP {response.status_code}")
            print(f"Response: {response.text[:200]}")
            return False
            
        data = response.json()
        blocks = data.get('blocks', [])
        
        # Check for errors
        error_blocks = [b for b in blocks if b.get('type') == 'error']
        if error_blocks:
            print(f"❌ FAILED: Error in response")
            print(f"Error: {error_blocks[0].get('content')}")
            return False
        
        # Validate chart if expected
        if query_spec.get('expect_chart'):
            chart_blocks = [b for b in blocks if b.get('type') == 'chart']
            if not chart_blocks:
                print(f"❌ FAILED: Expected chart but none found")
                return False
            print(f"✅ Chart found: {chart_blocks[0].get('chart_type')}")
        
        # Validate table if expected
        if query_spec.get('expect_table'):
            table_blocks = [b for b in blocks if b.get('type') == 'table']
            if not table_blocks:
                print(f"⚠️  WARNING: Expected table but none found")
            else:
                print(f"✅ Table found: {len(table_blocks[0].get('rows', []))} rows")
        
        # Check for text response
        text_blocks = [b for b in blocks if b.get('type') == 'text']
        if text_blocks:
            content = text_blocks[0].get('content', '')
            print(f"✅ Answer: {content[:100]}...")
        
        print(f"✅ PASSED ({elapsed:.1f}s)")
        print(f"SQL: {data.get('sql_query', 'N/A')[:80]}...")
        
        return True
        
    except requests.exceptions.Timeout:
        print(f"❌ FAILED: Timeout after 90 seconds")
        return False
    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
        return False

def main():
    print("\n" + "="*80)
    print("STREAMLINED AGENT VALIDATION TEST")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    results = []
    passed = 0
    failed = 0
    
    for query_spec in TEST_QUERIES:
        success = run_query(query_spec)
        results.append({
            "name": query_spec['name'],
            "question": query_spec['question'],
            "passed": success
        })
        
        if success:
            passed += 1
        else:
            failed += 1
        
        # Small delay between queries
        time.sleep(2)
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Total: {len(TEST_QUERIES)}")
    print(f"Passed: {passed} ✅")
    print(f"Failed: {failed} ❌")
    print(f"\nSuccess Rate: {(passed/len(TEST_QUERIES)*100):.1f}%")
    
    # Detailed results
    print(f"\n{'Test Name':<40} {'Status'}")
    print("-"*80)
    for r in results:
        status = "✅ PASS" if r['passed'] else "❌ FAIL"
        print(f"{r['name']:<40} {status}")
    
    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_file = f"agent_test_quick_{timestamp}.json"
    with open(results_file, 'w') as f:
        json.dump({
            "timestamp": timestamp,
            "total": len(TEST_QUERIES),
            "passed": passed,
            "failed": failed,
            "results": results
        }, f, indent=2)
    
    print(f"\nResults saved to: {results_file}")
    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return failed == 0

if __name__ == "__main__":
    try:
        success = main()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\n⚠️ Test interrupted")
        exit(130)
    except Exception as e:
        print(f"\n\n❌ Test crashed: {e}")
        import traceback
        traceback.print_exc()
        exit(1)
