#!/usr/bin/env python
"""
Simple API endpoint tests using requests
"""
import requests
import json

BASE_URL = "http://localhost:8000/api"

def test_api_endpoints():
    print("Testing API Endpoints...")
    
    # Test 1: GET route documentation
    try:
        response = requests.get(f"{BASE_URL}/route/")
        if response.status_code == 200:
            print("✓ GET /api/route/ - Documentation endpoint working")
        else:
            print(f"✗ GET /api/route/ failed: {response.status_code}")
    except Exception as e:
        print(f"✗ GET /api/route/ error: {e}")
    
    # Test 2: POST route calculation
    try:
        payload = {
            "start": {"lat": 40.7128, "lng": -74.0060},
            "end": {"lat": 34.0522, "lng": -118.2437},
            "vehicle_range": 500,
            "mpg": 10,
            "start_fuel": 1.0
        }
        response = requests.post(f"{BASE_URL}/route/", json=payload)
        if response.status_code == 200:
            data = response.json()
            print("✓ POST /api/route/ - Route calculation working")
            print(f"  Distance: {data['route']['distance']:.2f} miles")
            print(f"  Stops: {len(data['optimization']['optimal_stops'])}")
            print(f"  Total cost: ${data['optimization']['total_cost']:.2f}")
        else:
            print(f"✗ POST /api/route/ failed: {response.status_code}")
            print(f"  Response: {response.text}")
    except Exception as e:
        print(f"✗ POST /api/route/ error: {e}")
    
    # Test 3: GET fuel data
    try:
        response = requests.get(f"{BASE_URL}/fuel-data/")
        if response.status_code == 200:
            data = response.json()
            print("✓ GET /api/fuel-data/ - Fuel data endpoint working")
            print(f"  CSV exists: {data['fuel_data']['exists']}")
            print(f"  Total stations: {data['total_stations']}")
        else:
            print(f"✗ GET /api/fuel-data/ failed: {response.status_code}")
    except Exception as e:
        print(f"✗ GET /api/fuel-data/ error: {e}")

if __name__ == "__main__":
    test_api_endpoints()
