"""
Comprehensive Agent Dry-Run Test Suite
Tests the MySQL Agent with various query types including visualizations and follow-ups.
"""

import requests
import json
import time
from datetime import datetime

API_BASE_URL = "http://localhost:8000"

# Test query scenarios with follow-ups
TEST_SCENARIOS = [
    {
        "name": "Basic AMC Information",
        "queries": [
            {
                "question": "Show me the top 5 AMCs by total AUM",
                "expect_chart": True,
                "chart_type": "bar"
            },
            {
                "question": "What about the next 5?",
                "expect_chart": False,
                "is_followup": True
            }
        ]
    },
    {
        "name": "Scheme Analysis with Visualization",
        "queries": [
            {
                "question": "Show me the distribution of schemes by category as a pie chart",
                "expect_chart": True,
                "chart_type": "pie"
            },
            {
                "question": "How many schemes are in the largest category?",
                "expect_chart": False,
                "is_followup": True
            }
        ]
    },
    {
        "name": "Time Series Analysis",
        "queries": [
            {
                "question": "Show me the AUM trend for SBI Mutual Fund over time as a line chart",
                "expect_chart": True,
                "chart_type": "line"
            },
            {
                "question": "What was the highest AUM value?",
                "expect_chart": False,
                "is_followup": True
            }
        ]
    },
    {
        "name": "Complex Analytics",
        "queries": [
            {
                "question": "Compare the total AUM of the top 10 AMCs with a bar chart",
                "expect_chart": True,
                "chart_type": "bar"
            },
            {
                "question": "Which one has the most schemes?",
                "expect_chart": False,
                "is_followup": True
            }
        ]
    },
    {
        "name": "NAV Analysis",
        "queries": [
            {
                "question": "Show me schemes with NAV greater than 100",
                "expect_chart": False,
                "chart_type": None
            },
            {
                "question": "Show the NAV distribution as a histogram",
                "expect_chart": True,
                "chart_type": "bar",
                "is_followup": True
            }
        ]
    },
    {
        "name": "Fund Manager Information",
        "queries": [
            {
                "question": "List all fund managers",
                "expect_chart": False,
                "chart_type": None
            },
            {
                "question": "How many schemes does each manager handle?",
                "expect_chart": True,
                "chart_type": "bar",
                "is_followup": True
            }
        ]
    }
]

def run_query(question, session_id=None):
    """Execute a single query against the agent."""
    print(f"\n{'='*80}")
    print(f"QUERY: {question}")
    print(f"Session ID: {session_id}")
    print(f"{'='*80}")
    
    try:
        payload = {"question": question}
        if session_id:
            payload["session_id"] = session_id
            
        response = requests.post(
            f"{API_BASE_URL}/query/structured",
            json=payload,
            timeout=60
        )
        
        if response.status_code != 200:
            print(f"❌ ERROR: Status {response.status_code}")
            print(f"Response: {response.text}")
            return None
            
        data = response.json()
        
        # Print summary
        print(f"\n✅ SUCCESS")
        print(f"Session ID: {data.get('session_id')}")
        print(f"SQL Query: {data.get('sql_query', 'N/A')[:100]}...")
        
        # Check for blocks
        blocks = data.get('blocks', [])
        print(f"\nResponse Blocks ({len(blocks)}):")
        for i, block in enumerate(blocks):
            block_type = block.get('type')
            print(f"  [{i+1}] Type: {block_type}")
            
            if block_type == 'text':
                content = block.get('content', '')
                print(f"      Content: {content[:100]}...")
            elif block_type == 'table':
                rows = block.get('rows', [])
                print(f"      Rows: {len(rows)}")
            elif block_type == 'chart':
                print(f"      Chart Type: {block.get('chart_type')}")
                print(f"      Chart Path: {block.get('chart_path')}")
            elif block_type == 'error':
                print(f"      ⚠️ Error: {block.get('content')}")
        
        # Check for suggested queries
        suggested = data.get('blocks', [])
        suggestions = [b for b in suggested if b.get('type') == 'suggestions']
        if suggestions:
            print(f"\nSuggested Follow-ups: {len(suggestions[0].get('queries', []))}")
        
        return data
        
    except requests.exceptions.Timeout:
        print(f"❌ TIMEOUT: Query took longer than 60 seconds")
        return None
    except Exception as e:
        print(f"❌ EXCEPTION: {str(e)}")
        return None

def validate_response(response, expected_chart=False, expected_chart_type=None):
    """Validate the response meets expectations."""
    if not response:
        return False
        
    blocks = response.get('blocks', [])
    
    # Check for error blocks
    error_blocks = [b for b in blocks if b.get('type') == 'error']
    if error_blocks:
        print(f"⚠️ VALIDATION: Found error block")
        return False
    
    # Check for chart if expected
    if expected_chart:
        chart_blocks = [b for b in blocks if b.get('type') == 'chart']
        if not chart_blocks:
            print(f"⚠️ VALIDATION: Expected chart but none found")
            return False
        
        if expected_chart_type:
            actual_type = chart_blocks[0].get('chart_type')
            if actual_type != expected_chart_type:
                print(f"⚠️ VALIDATION: Expected {expected_chart_type} chart, got {actual_type}")
                return False
    
    print(f"✅ VALIDATION: Response meets expectations")
    return True

def run_test_suite():
    """Run all test scenarios."""
    print("\n" + "="*80)
    print("AGENT DRY-RUN TEST SUITE")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)
    
    results = {
        "total_scenarios": len(TEST_SCENARIOS),
        "passed_scenarios": 0,
        "failed_scenarios": 0,
        "total_queries": 0,
        "passed_queries": 0,
        "failed_queries": 0,
        "details": []
    }
    
    for scenario in TEST_SCENARIOS:
        print(f"\n\n{'#'*80}")
        print(f"# SCENARIO: {scenario['name']}")
        print(f"{'#'*80}")
        
        scenario_result = {
            "name": scenario['name'],
            "queries": [],
            "passed": True
        }
        
        session_id = None
        
        for i, query_spec in enumerate(scenario['queries']):
            results['total_queries'] += 1
            
            question = query_spec['question']
            is_followup = query_spec.get('is_followup', False)
            
            print(f"\n[Query {i+1}/{len(scenario['queries'])}]")
            if is_followup:
                print("(Follow-up query - using same session)")
            
            # Execute query
            response = run_query(question, session_id)
            
            # Update session ID for follow-ups
            if response and response.get('session_id'):
                session_id = response['session_id']
            
            # Validate response
            is_valid = validate_response(
                response,
                expected_chart=query_spec.get('expect_chart', False),
                expected_chart_type=query_spec.get('chart_type')
            )
            
            query_result = {
                "question": question,
                "is_followup": is_followup,
                "passed": is_valid,
                "has_response": response is not None
            }
            
            scenario_result['queries'].append(query_result)
            
            if is_valid:
                results['passed_queries'] += 1
            else:
                results['failed_queries'] += 1
                scenario_result['passed'] = False
            
            # Small delay between queries
            time.sleep(1)
        
        if scenario_result['passed']:
            results['passed_scenarios'] += 1
        else:
            results['failed_scenarios'] += 1
        
        results['details'].append(scenario_result)
    
    # Print final summary
    print("\n\n" + "="*80)
    print("TEST SUITE SUMMARY")
    print("="*80)
    print(f"\nScenarios: {results['passed_scenarios']}/{results['total_scenarios']} passed")
    print(f"Queries: {results['passed_queries']}/{results['total_queries']} passed")
    
    print(f"\n{'Scenario':<40} {'Status':<10} {'Queries'}")
    print("-"*80)
    for detail in results['details']:
        status = "✅ PASS" if detail['passed'] else "❌ FAIL"
        query_count = f"{sum(1 for q in detail['queries'] if q['passed'])}/{len(detail['queries'])}"
        print(f"{detail['name']:<40} {status:<10} {query_count}")
    
    # Save results to file
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    results_file = f"agent_test_results_{timestamp}.json"
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\nDetailed results saved to: {results_file}")
    print(f"\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return results

if __name__ == "__main__":
    try:
        results = run_test_suite()
        
        # Exit with appropriate code
        if results['failed_queries'] == 0:
            print("\n🎉 All tests passed!")
            exit(0)
        else:
            print(f"\n⚠️ {results['failed_queries']} test(s) failed")
            exit(1)
            
    except KeyboardInterrupt:
        print("\n\n⚠️ Test suite interrupted by user")
        exit(130)
    except Exception as e:
        print(f"\n\n❌ Test suite crashed: {str(e)}")
        import traceback
        traceback.print_exc()
        exit(1)
