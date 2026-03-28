"""
Topic-Based Agent Validation Test
Tests 20 questions across 4 key topics to validate agent domain knowledge and SQL generation.
"""

import requests
import json
import time
from datetime import datetime

API_BASE_URL = "http://localhost:8000"

# Topic-Based Test Scenarios
TEST_QUERIES = [
    # Topic 1: AMC Overview
    {"topic": "AMC Overview", "question": "List the top 5 AMCs by total AUM."},
    {"topic": "AMC Overview", "question": "What are the details of the AMC named 'SBI Mutual Fund'?"},
    {"topic": "AMC Overview", "question": "Who are the key persons for 'HDFC Mutual Fund'?"},
    {"topic": "AMC Overview", "question": "Show the quarterly AUM growth for 'Axis Mutual Fund' for the last year."}, 
    {"topic": "AMC Overview", "question": "Which AMCs have the highest number of schemes?"},

    # Topic 2: Scheme Performance
    {"topic": "Scheme Performance", "question": "Which are the top 5 performing schemes based on 1-year returns?"},
    {"topic": "Scheme Performance", "question": "Compare the 3-year returns of 'SBI Bluechip Fund' vs 'HDFC Top 100 Fund'."},
    {"topic": "Scheme Performance", "question": "Show me the NAV trends for 'Axis Long Term Equity Fund' for the last 6 months."},
    {"topic": "Scheme Performance", "question": "List schemes with negative returns in the last 1 year."}, 
    {"topic": "Scheme Performance", "question": "What is the average return of Equity schemes vs Debt schemes?"},

    # Topic 3: Systematic Investment Plans (SIP)
    {"topic": "SIP Analysis", "question": "Which schemes offer the lowest minimum SIP amount?"},
    {"topic": "SIP Analysis", "question": "List all schemes that allow a daily SIP frequency."},
    {"topic": "SIP Analysis", "question": "What is the minimum investment for 'SBI Small Cap Fund'?"},
    {"topic": "SIP Analysis", "question": "List the top 5 schemes with SIP facility available."}, 
    {"topic": "SIP Analysis", "question": "Are there any schemes that do NOT allow SIP?"},

    # Topic 4: Fund Categories & Risk
    {"topic": "Fund Categories", "question": "List all Large Cap funds."}, 
    {"topic": "Fund Categories", "question": "How many schemes fall under the 'High Risk' category?"},
    {"topic": "Fund Categories", "question": "Show the distribution of schemes by Asset Class (Equity, Debt, Hybrid)."},
    {"topic": "Fund Categories", "question": "Which AMC has the most number of Small Cap funds?"},
    {"topic": "Fund Categories", "question": "List all schemes tracked by the benchmark 'Nifty 50'."},

    # Topic 5: Dividends
    {"topic": "Dividends", "question": "Show the last 5 dividends declared by 'HDFC Top 100 Fund'."},
    {"topic": "Dividends", "question": "Which scheme has declared the highest gross dividend ever?"},
    {"topic": "Dividends", "question": "List 5 schemes that offer 'Monthly' dividends."},
    {"topic": "Dividends", "question": "Show recent dividend details for 'SBI Small Cap Fund'."},
    {"topic": "Dividends", "question": "Count the total number of dividends declared by 'Axis Mutual Fund'."}
]

def run_query(query_spec):
    """Execute a single query and validate."""
    print(f"\n{'='*80}")
    print(f"TOPIC: {query_spec['topic']}")
    print(f"QUERY: {query_spec['question']}")
    print(f"{'='*80}")
    
    start_time = time.time()
    
    try:
        response = requests.post(
            f"{API_BASE_URL}/query/structured",
            json={"question": query_spec['question']},
            timeout=120  # Increased timeout for complex queries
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
            
        # Basic validation: Did we get an answer?
        text_blocks = [b for b in blocks if b.get('type') == 'text']
        table_blocks = [b for b in blocks if b.get('type') == 'table']
        chart_blocks = [b for b in blocks if b.get('type') == 'chart']
        
        if not (text_blocks or table_blocks or chart_blocks):
             print(f"❌ FAILED: Empty response (no blocks)")
             return False

        if text_blocks:
            content = text_blocks[0].get('content', '')
            print(f"✅ Answer: {content[:100]}...")
            
        if table_blocks:
             print(f"✅ Table data returned ({len(table_blocks[0].get('rows', []))} rows)")
             
        if chart_blocks:
             print(f"✅ Chart generated")

        print(f"✅ PASSED ({elapsed:.1f}s)")
        return True
        
    except requests.exceptions.Timeout:
        print(f"❌ FAILED: Timeout after 120 seconds")
        return False
    except Exception as e:
        print(f"❌ FAILED: {str(e)}")
        return False

def main():
    print("\n" + "="*80)
    print("TOPIC-BASED AGENT VALIDATION TEST")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    results = []
    passed = 0
    failed = 0
    
    for query_spec in TEST_QUERIES:
        success = run_query(query_spec)
        results.append({
            "topic": query_spec['topic'],
            "question": query_spec['question'],
            "passed": success
        })
        
        if success:
            passed += 1
        else:
            failed += 1
        
        # Delay to be nice to API
        time.sleep(1)
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Total: {len(TEST_QUERIES)}")
    print(f"Passed: {passed} ✅")
    print(f"Failed: {failed} ❌")
    
    # Group by Topic
    print("\nBy Topic:")
    topic_stats = {}
    for r in results:
        t = r['topic']
        if t not in topic_stats: topic_stats[t] = {'p':0, 'f':0}
        if r['passed']: topic_stats[t]['p'] += 1
        else: topic_stats[t]['f'] += 1
        
    for t, stats in topic_stats.items():
        total = stats['p'] + stats['f']
        print(f"  {t:<20}: {stats['p']}/{total} passed")

    # Save results
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_file = f"agent_test_topics_{timestamp}.json"
    with open(results_file, 'w') as f:
        json.dump({
            "timestamp": timestamp,
            "results": results
        }, f, indent=2)
    
    print(f"\nResults saved to: {results_file}")
    
    return failed == 0

if __name__ == "__main__":
    try:
        success = main()
        exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\nTest interrupted")
        exit(130)
