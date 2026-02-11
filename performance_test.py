"""
Fuel Route Optimizer API - Performance Test Script
==================================================
Measures API response time for different routes
Requirements: Django server must be running on http://127.0.0.1:8000

Run with: python performance_test.py
"""

import requests
import time
import json
import sys
from datetime import datetime
from tabulate import tabulate  # Optional: pip install tabulate


def print_header(text):
    """Print a formatted header"""
    print("\n" + "=" * 70)
    print(f" {text}")
    print("=" * 70)


def print_success(text):
    """Print success message"""
    print(f"✅ {text}")


def print_error(text):
    """Print error message"""
    print(f"❌ {text}")


def print_warning(text):
    """Print warning message"""
    print(f"⚠️  {text}")


def check_server():
    """Check if Django server is running"""
    try:
        response = requests.get("http://127.0.0.1:8000/api/route/", timeout=2)
        if response.status_code == 200:
            return True
        else:
            return False
    except requests.exceptions.ConnectionError:
        return False
    except requests.exceptions.Timeout:
        return False


def test_endpoint(url, payload, description):
    """Test a single endpoint and measure response time"""
    
    results = {
        'description': description,
        'success': False,
        'status_code': None,
        'response_time_ms': 0,
        'distance': None,
        'stops': None,
        'cost': None,
        'error': None,
        'response': None
    }
    
    try:
        # Start timer
        start_time = time.time()
        
        # Make request
        response = requests.post(url, json=payload, timeout=30)
        
        # End timer
        end_time = time.time()
        
        # Calculate response time in milliseconds
        response_time_ms = round((end_time - start_time) * 1000, 2)
        
        results['response_time_ms'] = response_time_ms
        results['status_code'] = response.status_code
        results['success'] = response.status_code == 200
        
        if response.status_code == 200:
            data = response.json()
            results['response'] = data
            
            # Extract key metrics
            if 'route' in data:
                results['distance'] = round(data['route'].get('distance', 0), 2)
            
            if 'optimization' in data:
                results['stops'] = data['optimization'].get('total_stops', 0)
                results['cost'] = data['optimization'].get('total_cost', 0)
        else:
            results['error'] = f"HTTP {response.status_code}: {response.text[:100]}"
            
    except requests.exceptions.Timeout:
        results['error'] = "Request timeout (30s)"
    except requests.exceptions.ConnectionError:
        results['error'] = "Connection error - is Django running?"
    except Exception as e:
        results['error'] = str(e)
    
    return results


def print_result(result):
    """Print a single test result"""
    if result['success']:
        print(f"  ✅ {result['description']}")
        print(f"     ⏱️  Time: {result['response_time_ms']}ms")
        if result['distance']:
            print(f"     📍 Distance: {result['distance']} miles")
        if result['stops'] is not None:
            print(f"     ⛽ Stops: {result['stops']}")
        if result['cost'] is not None:
            print(f"     💰 Cost: ${result['cost']}")
    else:
        print(f"  ❌ {result['description']}")
        print(f"     Error: {result['error']}")
    print()


def print_summary(results):
    """Print performance summary"""
    
    successful_tests = [r for r in results if r['success']]
    
    if not successful_tests:
        print_error("No successful tests completed")
        return
    
    # Calculate statistics
    response_times = [r['response_time_ms'] for r in successful_tests]
    avg_time = sum(response_times) / len(response_times)
    min_time = min(response_times)
    max_time = max(response_times)
    
    # Calculate percentiles
    sorted_times = sorted(response_times)
    p95_index = int(len(sorted_times) * 0.95) - 1
    p95_time = sorted_times[p95_index] if p95_index >= 0 else sorted_times[-1]
    
    print_header("PERFORMANCE SUMMARY")
    
    print(f"\n📊 Test Summary:")
    print(f"   • Total tests run: {len(results)}")
    print(f"   • Successful: {len(successful_tests)}")
    print(f"   • Failed: {len(results) - len(successful_tests)}")
    
    print(f"\n⏱️  Response Times:")
    print(f"   • Average: {avg_time:.0f}ms")
    print(f"   • Fastest: {min_time:.0f}ms")
    print(f"   • Slowest: {max_time:.0f}ms")
    print(f"   • 95th Percentile: {p95_time:.0f}ms")
    
    # Check against requirements
    print(f"\n🎯 Requirements Check:")
    
    if max_time < 3000:
        print_success(f"✓ All requests under 3 seconds (max: {max_time:.0f}ms)")
    else:
        print_error(f"✗ Some requests over 3 seconds (max: {max_time:.0f}ms)")
    
    if avg_time < 2000:
        print_success(f"✓ Average under 2 seconds ({avg_time:.0f}ms)")
    else:
        print_warning(f"⚠️  Average over 2 seconds ({avg_time:.0f}ms)")
    
    # Print table if tabulate is available
    try:
        from tabulate import tabulate
        
        table_data = []
        for r in successful_tests:
            table_data.append([
                r['description'][:30],
                f"{r['response_time_ms']:.0f}ms",
                r.get('distance', 'N/A'),
                r.get('stops', 'N/A'),
                f"${r.get('cost', 0)}" if r.get('cost') else 'N/A'
            ])
        
        print(f"\n📋 Detailed Results:")
        print(tabulate(
            table_data,
            headers=['Test', 'Time', 'Distance', 'Stops', 'Cost'],
            tablefmt='grid'
        ))
    except ImportError:
        print(f"\n📋 Install tabulate for better formatting: pip install tabulate")


def test_performance():
    """Main performance test function"""
    
    print_header("FUEL OPTIMIZER API - PERFORMANCE TEST")
    print(f"Test started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"API URL: http://127.0.0.1:8000/api/route/")
    
    # Check if server is running
    if not check_server():
        print_error("\nDjango server is not running!")
        print("\nPlease start the server in another terminal:")
        print("  $ python manage.py runserver")
        print("\nThen run this test again.")
        return
    
    print_success("Django server detected\n")
    
    # Define test cases
    test_cases = [
        {
            "description": "1. NYC → Los Angeles (Long route)",
            "payload": {
                "start": {"lat": 40.7128, "lng": -74.0060},
                "end": {"lat": 34.0522, "lng": -118.2437}
            }
        },
        {
            "description": "2. NYC → Philadelphia (Short route)",
            "payload": {
                "start": {"lat": 40.7128, "lng": -74.0060},
                "end": {"lat": 39.9526, "lng": -75.1652}
            }
        },
        {
            "description": "3. Chicago → Houston",
            "payload": {
                "start": {"lat": 41.8781, "lng": -87.6298},
                "end": {"lat": 29.7604, "lng": -95.3698}
            }
        },
        {
            "description": "4. Seattle → San Francisco",
            "payload": {
                "start": {"lat": 47.6062, "lng": -122.3321},
                "end": {"lat": 37.7749, "lng": -122.4194}
            }
        },
        {
            "description": "5. Miami → Orlando",
            "payload": {
                "start": {"lat": 25.7617, "lng": -80.1918},
                "end": {"lat": 28.5383, "lng": -81.3792}
            }
        },
        {
            "description": "6. Denver → Salt Lake City",
            "payload": {
                "start": {"lat": 39.7392, "lng": -104.9903},
                "end": {"lat": 40.7608, "lng": -111.8910}
            }
        },
        {
            "description": "7. Boston → Washington DC",
            "payload": {
                "start": {"lat": 42.3601, "lng": -71.0589},
                "end": {"lat": 38.9072, "lng": -77.0369}
            }
        },
        {
            "description": "8. NYC → LA (Custom: 300mi range, 15mpg)",
            "payload": {
                "start": {"lat": 40.7128, "lng": -74.0060},
                "end": {"lat": 34.0522, "lng": -118.2437},
                "vehicle_range": 300,
                "mpg": 15,
                "start_fuel": 0.5
            }
        },
        {
            "description": "9. NYC → LA (Custom: 400mi range, 12mpg)",
            "payload": {
                "start": {"lat": 40.7128, "lng": -74.0060},
                "end": {"lat": 34.0522, "lng": -118.2437},
                "vehicle_range": 400,
                "mpg": 12,
                "start_fuel": 0.8
            }
        },
        {
            "description": "10. Boston → Miami (Very long route)",
            "payload": {
                "start": {"lat": 42.3601, "lng": -71.0589},
                "end": {"lat": 25.7617, "lng": -80.1918}
            }
        }
    ]
    
    url = "http://127.0.0.1:8000/api/route/"
    results = []
    
    print("📊 Running performance tests...")
    print("-" * 70)
    
    for i, test in enumerate(test_cases, 1):
        print(f"\n📋 Test {i}/{len(test_cases)}: {test['description']}")
        
        result = test_endpoint(url, test['payload'], test['description'])
        results.append(result)
        print_result(result)
        
        # Small delay between requests
        time.sleep(0.5)
    
    # Print summary
    print_summary(results)
    
    # Save results to file
    save_results(results)
    
    return results


def save_results(results):
    """Save test results to JSON file"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"performance_test_results_{timestamp}.json"
    
    output = {
        'test_timestamp': datetime.now().isoformat(),
        'total_tests': len(results),
        'successful_tests': len([r for r in results if r['success']]),
        'results': results
    }
    
    try:
        with open(filename, 'w') as f:
            json.dump(output, f, indent=2, default=str)
        print_success(f"\n📁 Results saved to: {filename}")
    except Exception as e:
        print_error(f"Could not save results: {e}")


def quick_test():
    """Run a quick single test"""
    print_header("QUICK TEST - NYC to LA")
    
    url = "http://127.0.0.1:8000/api/route/"
    payload = {
        "start": {"lat": 40.7128, "lng": -74.0060},
        "end": {"lat": 34.0522, "lng": -118.2437}
    }
    
    result = test_endpoint(url, payload, "NYC → LA")
    
    if result['success']:
        print_success(f"Response time: {result['response_time_ms']}ms")
        print(f"Distance: {result['distance']} miles")
        print(f"Stops: {result['stops']}")
        print(f"Cost: ${result['cost']}")
        
        if result['response'] and 'map' in result['response']:
            print(f"\n🗺️  Map URL: {result['response']['map'].get('view_url', 'N/A')}")
    else:
        print_error(f"Test failed: {result['error']}")
    
    return result


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Test Fuel Route Optimizer API Performance')
    parser.add_argument('--quick', action='store_true', help='Run quick single test')
    parser.add_argument('--full', action='store_true', help='Run full test suite')
    
    args = parser.parse_args()
    
    if args.quick:
        quick_test()
    elif args.full:
        test_performance()
    else:
        # Default: run quick test
        quick_test()
        
        print("\n" + "-" * 70)
        response = input("\nRun full performance test suite? (y/n): ")
        if response.lower() == 'y':
            test_performance()