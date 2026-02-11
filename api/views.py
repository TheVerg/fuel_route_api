from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from typing import List, Dict, Tuple
import os
from rest_framework.decorators import api_view
from .services.routing import RoutingService
from .services.fuel_loader import FuelDataLoader
from .services.fuel_optimizer import FuelRouteOptimizer

class RouteView(APIView):
    def post(self, request):
        """
        Calculate optimal fuel route
        Expected input:
        {
            "start": {"lat": 40.7128, "lng": -74.0060},
            "end": {"lat": 34.0522, "lng": -118.2437},
            "vehicle_range": 500,  # miles
            "mpg": 10,  # miles per gallon
            "start_fuel": 1.0  # 0.0 to 1.0 (percentage of full tank)
        }
        """
        try:
            # Validate input
            start = request.data.get('start')
            end = request.data.get('end')
            
            if not start or not end:
                return Response(
                    {"error": "Start and end locations are required"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Validate coordinates are in USA
            if not self._is_in_usa(start['lat'], start['lng']) or \
               not self._is_in_usa(end['lat'], end['lng']):
                return Response(
                    {"error": "Both start and end points must be within USA"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Get vehicle parameters
            vehicle_range = request.data.get('vehicle_range', 500)
            mpg = request.data.get('mpg', 10)
            start_fuel = request.data.get('start_fuel', 1.0)
            
            # Initialize services
            routing_service = RoutingService()
            fuel_loader = FuelDataLoader()  # Uses CSV data
            optimizer = FuelRouteOptimizer(vehicle_range=vehicle_range, mpg=mpg)
            
            # Get route from routing service (use fallback for better performance)
            route_data = routing_service._get_fallback_route(
                start['lat'], start['lng'],
                end['lat'], end['lng']
            )
            
            # Extract route points for optimization
            if route_data['geometry']['type'] == 'LineString':
                # Convert GeoJSON coordinates to (lat, lng) format
                coordinates = route_data['geometry']['coordinates']
                route_points = [(coord[1], coord[0]) for coord in coordinates]
                
                # If we only have start/end points, generate intermediate points
                if len(route_points) == 2:
                    route_points = self._generate_intermediate_points(route_points)
                
                # Sample points to reduce computation (every 10th point)
                sampled_points = route_points[::10]
                if not sampled_points:
                    sampled_points = route_points
            else:
                # Fallback: generate intermediate points between start and end
                start_end = [
                    (start['lat'], start['lng']),
                    (end['lat'], end['lng'])
                ]
                sampled_points = self._generate_intermediate_points(start_end)
            
            # Load fuel stations
            stations = fuel_loader.load_fuel_stations()
            
            # Calculate optimal fuel stops
            optimization_result = optimizer.calculate_optimal_stops(
                sampled_points, 
                stations,
                start_fuel=start_fuel
            )
            
            # Generate map geometry
            map_geometry = optimizer.generate_route_geometry(
                (start['lat'], start['lng']),
                (end['lat'], end['lng']),
                optimization_result.get('optimal_stops', [])
            )
            
            # Prepare response
            response = {
                "message": "Route optimization complete",
                "route": {
                    "distance": route_data['distance'],
                    "duration": route_data['duration'],
                    "start": start,
                    "end": end
                },
                "optimization": optimization_result,
                "vehicle": {
                    "range_miles": vehicle_range,
                    "mpg": mpg,
                    "tank_capacity_gallons": round(vehicle_range / mpg, 2),
                    "start_fuel_percentage": start_fuel
                },
                "map": {
                    "type": "geojson",
                    "data": map_geometry,
                    "view_url": self._generate_map_view_url(start, end, optimization_result.get('optimal_stops', []))
                },
                "data_source": "sample_data"  # Indicate we're using sample data
            }
            
            return Response(response, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def _generate_intermediate_points(self, route_points: List[Tuple[float, float]], 
                                     interval_miles: float = 100) -> List[Tuple[float, float]]:
        """Generate intermediate points along a route at regular intervals"""
        if len(route_points) < 2:
            return route_points
        
        from geopy.distance import geodesic
        
        start_point = route_points[0]
        end_point = route_points[1]
        
        # Calculate total distance
        total_distance = geodesic(start_point, end_point).miles
        
        # Generate points at regular intervals
        points = [start_point]
        num_intervals = max(1, int(total_distance / interval_miles))
        
        for i in range(1, num_intervals):
            # Linear interpolation between start and end
            ratio = i / num_intervals
            lat = start_point[0] + (end_point[0] - start_point[0]) * ratio
            lng = start_point[1] + (end_point[1] - start_point[1]) * ratio
            points.append((lat, lng))
        
        points.append(end_point)
        return points
    
    def _is_in_usa(self, lat: float, lng: float) -> bool:
        """Check if coordinates are within continental USA bounds"""
        return (24.396308 <= lat <= 49.384358 and 
                -125.0 <= lng <= -66.93457)
    
    def _generate_map_view_url(self, start: Dict, end: Dict, stops: List[Dict]) -> str:
        """Generate a URL to view the route on OpenStreetMap"""
        base_url = "https://www.openstreetmap.org/directions"
        
        waypoints = []
        waypoints.append(f"{start['lat']},{start['lng']}")
        
        for stop in stops:
            station = stop['station']
            waypoints.append(f"{station['location']['lat']},{station['location']['lng']}")
        
        waypoints.append(f"{end['lat']},{end['lng']}")
        
        route_string = ";".join(waypoints)
        return f"{base_url}?engine=fossgis_osrm_car&route={route_string}"
    
    def get(self, request):
        """API documentation"""
        return Response({
            "API": "Fuel Route Optimization API",
            "version": "1.0",
            "endpoints": {
                "POST /api/route/": "Calculate optimal fuel route",
                "GET /api/route/": "This documentation"
            },
            "required_parameters": {
                "start": {"lat": "float", "lng": "float"},
                "end": {"lat": "float", "lng": "float"}
            },
            "optional_parameters": {
                "vehicle_range": "float (miles, default: 500)",
                "mpg": "float (miles per gallon, default: 10)",
                "start_fuel": "float (0.0 to 1.0, default: 1.0 = full tank)"
            },
            "example_request": {
                "start": {"lat": 40.7128, "lng": -74.0060},
                "end": {"lat": 34.0522, "lng": -118.2437},
                "vehicle_range": 500,
                "mpg": 10
            },
            "data_note": "Using sample fuel station data for demonstration. In production, this would use real-time fuel price data with coordinates."
        })

class FuelDataView(APIView):
    """API endpoints for fuel data management"""
    
    def get(self, request):
        """Get information about fuel data"""
        loader = FuelDataLoader()
        info = loader.get_csv_info()
        
        return Response({
            "fuel_data": info,
            "total_stations": len(loader.load_fuel_stations()) if info['exists'] else 0,
            "cache_status": "JSON cache available" if os.path.exists(loader.json_path) else "No cache"
        })
    
    def post(self, request):
        """Reload/rebuild fuel data cache"""
        loader = FuelDataLoader()
        
        # Force reload from CSV
        stations = loader.load_fuel_stations(use_cache=False)
        
        return Response({
            "message": "Fuel data reloaded",
            "stations_loaded": len(stations),
            "json_cache_path": loader.json_path
        })

@api_view(['GET'])
def fuel_stations_near(request):
    """Get fuel stations near a location"""
    lat = request.GET.get('lat', type=float)
    lng = request.GET.get('lng', type=float)
    radius = request.GET.get('radius', 50, type=float)
    
    if not lat or not lng:
        return Response(
            {"error": "Latitude and longitude are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    loader = FuelDataLoader()
    stations = loader.get_stations_near_location(lat, lng, radius)
    
    return Response({
        "location": {"lat": lat, "lng": lng},
        "radius_miles": radius,
        "stations_found": len(stations),
        "stations": stations[:20]  # Limit response
    })

@api_view(['GET'])
def cheapest_station(request):
    """Find cheapest station near location"""
    lat = request.GET.get('lat', type=float)
    lng = request.GET.get('lng', type=float)
    radius = request.GET.get('radius', 100, type=float)
    
    if not lat or not lng:
        return Response(
            {"error": "Latitude and longitude are required"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    loader = FuelDataLoader()
    cheapest = loader.get_cheapest_in_radius(lat, lng, radius)
    
    if not cheapest:
        return Response({
            "message": "No stations found in radius",
            "location": {"lat": lat, "lng": lng},
            "radius": radius
        })
    
    return Response({
        "cheapest_station": cheapest,
        "search_radius": radius,
        "location": {"lat": lat, "lng": lng}
    })