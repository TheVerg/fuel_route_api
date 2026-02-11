import math
from typing import List, Dict, Tuple, Optional
from geopy.distance import geodesic

class FuelRouteOptimizer:
    def __init__(self, vehicle_range: float = 500, mpg: float = 10):
        self.vehicle_range = vehicle_range  # miles on full tank
        self.mpg = mpg  # miles per gallon
        self.tank_capacity = vehicle_range / mpg  # gallons
    
    def calculate_optimal_stops(self, 
                               route_points: List[Tuple[float, float]], 
                               stations: List[Dict],
                               start_fuel: float = 1.0) -> Dict:
        """
        Calculate optimal fuel stops along a route
        
        Args:
            route_points: List of (lat, lng) points along the route
            stations: List of fuel stations with lat, lng, price
            start_fuel: Starting fuel level (0.0 to 1.0, where 1.0 = full tank)
        
        Returns:
            Dict with optimal stops and total cost
        """
        if not route_points or len(route_points) < 2:
            return {"error": "Invalid route points"}
        
        optimal_stops = []
        total_cost = 0.0
        current_fuel = self.tank_capacity * start_fuel
        current_range = current_fuel * self.mpg
        
        # Convert stations to list with distance calculations
        stations_with_distances = []
        for station in stations:
            station['distance_to_route'] = self._distance_to_route(station, route_points)
            stations_with_distances.append(station)
        
        # Filter stations that are reasonably close to the route
        nearby_stations = [s for s in stations_with_distances 
                          if s['distance_to_route'] <= 50]  # Within 50 miles of route
        
        # Sort stations by price (cheapest first)
        nearby_stations.sort(key=lambda x: x['price'])
        
        # Simple greedy algorithm: refuel when needed at the cheapest station near current position
        for i, point in enumerate(route_points):
            # Simulate traveling (simplified - in reality, track cumulative distance)
            if i > 0:
                # Calculate distance from previous point
                prev_point = route_points[i-1]
                segment_distance = geodesic(prev_point, point).miles
                current_range -= segment_distance
                current_fuel = current_range / self.mpg
            
            # Check if we need to refuel soon
            if current_range < 100:  # Start looking when < 100 miles range left
                # Find cheapest station near current point
                stations_near_point = self._get_stations_near_point(point, nearby_stations, 50)
                
                if stations_near_point:
                    cheapest = min(stations_near_point, key=lambda x: x['price'])
                    
                    # Calculate fuel needed
                    distance_to_station = geodesic(point, (cheapest['lat'], cheapest['lng'])).miles
                    fuel_to_station = distance_to_station / self.mpg
                    
                    # How much to fill
                    fuel_needed = min(self.tank_capacity - current_fuel + fuel_to_station,
                                    self.tank_capacity)
                    
                    # Calculate cost
                    stop_cost = fuel_needed * cheapest['price']
                    total_cost += stop_cost
                    
                    # Add stop
                    optimal_stops.append({
                        'station': {
                            'name': cheapest.get('name', 'Unknown'),
                            'location': {'lat': cheapest['lat'], 'lng': cheapest['lng']},
                            'price': cheapest['price'],
                            'brand': cheapest.get('brand', 'Unknown')
                        },
                        'stop_location': {'lat': point[0], 'lng': point[1]},
                        'fuel_added': round(fuel_needed, 2),
                        'cost': round(stop_cost, 2),
                        'distance_to_station': round(distance_to_station, 2)
                    })
                    
                    # Reset fuel
                    current_fuel = self.tank_capacity - fuel_to_station
                    current_range = current_fuel * self.mpg
        
        # Calculate total fuel needed for trip
        total_distance = self._calculate_route_distance(route_points)
        total_fuel_needed = total_distance / self.mpg
        
        return {
            'optimal_stops': optimal_stops,
            'total_cost': round(total_cost, 2),
            'total_stops': len(optimal_stops),
            'trip_summary': {
                'total_distance': round(total_distance, 2),
                'total_fuel_needed': round(total_fuel_needed, 2),
                'vehicle_range': self.vehicle_range,
                'mpg': self.mpg
            }
        }
    
    def _distance_to_route(self, station: Dict, route_points: List[Tuple[float, float]]) -> float:
        """Calculate minimum distance from station to any point on route"""
        station_point = (station['lat'], station['lng'])
        min_distance = float('inf')
        
        for point in route_points:
            distance = geodesic(station_point, point).miles
            if distance < min_distance:
                min_distance = distance
        
        return min_distance
    
    def _get_stations_near_point(self, 
                                point: Tuple[float, float], 
                                stations: List[Dict], 
                                radius_miles: float) -> List[Dict]:
        """Get stations within radius of a point"""
        nearby = []
        
        for station in stations:
            distance = geodesic(point, (station['lat'], station['lng'])).miles
            if distance <= radius_miles:
                station_copy = station.copy()
                station_copy['distance'] = distance
                nearby.append(station_copy)
        
        return nearby
    
    def _calculate_route_distance(self, route_points: List[Tuple[float, float]]) -> float:
        """Calculate total distance of route"""
        total_distance = 0.0
        
        for i in range(1, len(route_points)):
            distance = geodesic(route_points[i-1], route_points[i]).miles
            total_distance += distance
        
        return total_distance
    
    def generate_route_geometry(self, 
                               start: Tuple[float, float], 
                               end: Tuple[float, float],
                               stops: List[Dict]) -> Dict:
        """Generate route geometry with stops for map display"""
        # Simplified - in reality, use routing API to get actual route
        geometry = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"type": "route"},
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [
                            [start[1], start[0]],  # Note: GeoJSON uses [lng, lat]
                            [end[1], end[0]]
                        ]
                    }
                },
                {
                    "type": "Feature",
                    "properties": {"type": "start", "name": "Start"},
                    "geometry": {
                        "type": "Point",
                        "coordinates": [start[1], start[0]]
                    }
                },
                {
                    "type": "Feature",
                    "properties": {"type": "end", "name": "End"},
                    "geometry": {
                        "type": "Point",
                        "coordinates": [end[1], end[0]]
                    }
                }
            ]
        }
        
        # Add fuel stops
        for i, stop in enumerate(stops):
            station = stop['station']
            geometry['features'].append({
                "type": "Feature",
                "properties": {
                    "type": "fuel_stop",
                    "name": f"Stop {i+1}: {station['name']}",
                    "price": f"${station['price']}/gal",
                    "cost": f"${stop['cost']}",
                    "fuel_added": f"{stop['fuel_added']} gal"
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": [station['location']['lng'], station['location']['lat']]
                }
            })
        
        return geometry