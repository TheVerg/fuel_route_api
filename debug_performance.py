import time
import os
import django
from django.conf import settings

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'fuel_route_api.settings')
django.setup()

from api.services.fuel_loader import FuelDataLoader
from api.services.fuel_optimizer import FuelRouteOptimizer

print("Performance Debugging")
print("=" * 60)

# Test 1: Data loading speed
start = time.time()
loader = FuelDataLoader(use_sample_data=True)  # Change to False to test CSV
stations = loader.load_fuel_stations()
data_load_time = time.time() - start

print(f"1. Data Loading: {data_load_time:.2f} seconds")
print(f"   Stations loaded: {len(stations)}")
print(f"   Data source: {stations[0].get('source') if stations else 'none'}")

# Test 2: Algorithm speed
if len(stations) > 0:
    # Sample route points (NYC to LA simplified)
    route_points = [
        (40.7128, -74.0060),  # NYC
        (39.9526, -75.1652),  # Philadelphia
        (39.9612, -82.9988),  # Columbus
        (38.6270, -90.1994),  # St. Louis
        (39.7392, -104.9903), # Denver
        (40.7608, -111.8910), # Salt Lake City
        (36.1699, -115.1398), # Las Vegas
        (34.0522, -118.2437)  # LA
    ]
    
    optimizer = FuelRouteOptimizer()
    
    start = time.time()
    result = optimizer.calculate_optimal_stops(route_points, stations[:100])  # Limit to 100 stations
    algorithm_time = time.time() - start
    
    print(f"\n2. Algorithm: {algorithm_time:.2f} seconds")
    print(f"   Stops found: {result.get('total_stops', 0)}")
    print(f"   Total cost: ${result.get('total_cost', 0)}")

print(f"\nTotal estimated time: {data_load_time + algorithm_time:.2f} seconds")
print(f"Target: < 3 seconds")