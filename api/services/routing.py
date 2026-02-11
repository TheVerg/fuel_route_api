import requests
import json
from typing import Dict, List, Tuple
from geopy.distance import geodesic
import os
from django.conf import settings

class RoutingService:
    def __init__(self):
        self.service = os.getenv('ROUTING_SERVICE', 'osrm')
        
    def get_route(self, start_lat: float, start_lon: float, 
                  end_lat: float, end_lon: float) -> Dict:
        """
        Get route between two points
        Returns route geometry, distance, and duration
        """
        if self.service == 'ors':
            return self._get_route_ors(start_lat, start_lon, end_lat, end_lon)
        else:
            return self._get_route_osrm(start_lat, start_lon, end_lat, end_lon)
    
    def _get_route_osrm(self, start_lat: float, start_lon: float, 
                       end_lat: float, end_lon: float) -> Dict:
        """Get route from OSRM (Open Source Routing Machine)"""
        # Format: {lon},{lat};{lon},{lat}
        coordinates = f"{start_lon},{start_lat};{end_lon},{end_lat}"
        
        url = f"http://router.project-osrm.org/route/v1/driving/{coordinates}"
        
        params = {
            'overview': 'full',  # Get full geometry
            'geometries': 'geojson',
            'steps': 'true',  # Get step-by-step instructions
            'annotations': 'true'  # Get distance/duration per segment
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data.get('code') != 'Ok':
                raise Exception(f"OSRM Error: {data.get('message', 'Unknown error')}")
            
            return self._format_osrm_response(data)
            
        except requests.exceptions.RequestException as e:
            # Fallback to simplified calculation if OSRM fails
            return self._get_fallback_route(start_lat, start_lon, end_lat, end_lon)
    
    def _get_route_ors(self, start_lat: float, start_lon: float, 
                      end_lat: float, end_lon: float) -> Dict:
        """Get route from OpenRouteService"""
        api_key = os.getenv('ORS_API_KEY')
        if not api_key:
            raise ValueError("OpenRouteService API key not configured")
        
        url = "https://api.openrouteservice.org/v2/directions/driving-car/geojson"
        
        headers = {
            'Authorization': api_key,
            'Content-Type': 'application/json'
        }
        
        body = {
            "coordinates": [
                [start_lon, start_lat],
                [end_lon, end_lat]
            ],
            "instructions": "false",
            "geometry": "true"
        }
        
        try:
            response = requests.post(url, json=body, headers=headers, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            return self._format_ors_response(data)
            
        except requests.exceptions.RequestException as e:
            # Fallback to OSRM if ORS fails
            return self._get_route_osrm(start_lat, start_lon, end_lat, end_lon)
    
    def _get_fallback_route(self, start_lat: float, start_lon: float,
                           end_lat: float, end_lon: float) -> Dict:
        """Fallback route calculation if routing service fails"""
        # Calculate straight-line distance
        start_point = (start_lat, start_lon)
        end_point = (end_lat, end_lon)
        distance_km = geodesic(start_point, end_point).kilometers
        distance_miles = distance_km * 0.621371
        
        # Estimate duration (assuming 60 mph average)
        duration_hours = distance_miles / 60
        duration_minutes = duration_hours * 60
        
        # Create simple line geometry
        geometry = {
            "type": "LineString",
            "coordinates": [
                [start_lon, start_lat],
                [end_lon, end_lat]
            ]
        }
        
        return {
            "distance": distance_miles,
            "duration": duration_minutes,
            "geometry": geometry,
            "waypoints": [
                {"location": [start_lon, start_lat], "name": "Start"},
                {"location": [end_lon, end_lat], "name": "End"}
            ],
            "segments": [{
                "distance": distance_miles,
                "duration": duration_minutes,
                "steps": []
            }]
        }
    
    def _format_osrm_response(self, data: Dict) -> Dict:
        """Format OSRM response to our standard format"""
        route = data['routes'][0]
        
        # Convert meters to miles
        distance_meters = route['distance']
        distance_miles = distance_meters * 0.000621371
        
        # Convert seconds to minutes
        duration_seconds = route['duration']
        duration_minutes = duration_seconds / 60
        
        return {
            "distance": round(distance_miles, 2),
            "duration": round(duration_minutes, 2),
            "geometry": route['geometry'],
            "waypoints": [
                {
                    "location": data['waypoints'][0]['location'],
                    "name": "Start"
                },
                {
                    "location": data['waypoints'][1]['location'],
                    "name": "End"
                }
            ],
            "segments": self._extract_segments(route.get('legs', [])),
            "raw_data": data  # Keep raw for debugging
        }
    
    def _format_ors_response(self, data: Dict) -> Dict:
        """Format OpenRouteService response"""
        feature = data['features'][0]
        properties = feature['properties']
        geometry = feature['geometry']
        
        # Convert meters to miles
        distance_meters = properties['segments'][0]['distance']
        distance_miles = distance_meters * 0.000621371
        
        # Convert seconds to minutes
        duration_seconds = properties['segments'][0]['duration']
        duration_minutes = duration_seconds / 60
        
        return {
            "distance": round(distance_miles, 2),
            "duration": round(duration_minutes, 2),
            "geometry": geometry,
            "waypoints": [
                {"location": [data['bbox'][0], data['bbox'][1]], "name": "Start"},
                {"location": [data['bbox'][2], data['bbox'][3]], "name": "End"}
            ],
            "segments": properties['segments'],
            "raw_data": data
        }
    
    def _extract_segments(self, legs: List) -> List[Dict]:
        """Extract route segments from OSRM legs"""
        segments = []
        for leg in legs:
            for step in leg.get('steps', []):
                segment = {
                    "distance": step['distance'] * 0.000621371,  # meters to miles
                    "duration": step['duration'] / 60,  # seconds to minutes
                    "start_location": step['maneuver']['location'],
                    "end_location": step.get('after_step_location', step['maneuver']['location']),
                    "instruction": step.get('name', 'Continue')
                }
                segments.append(segment)
        return segments
    
    def get_intermediate_points(self, route_data: Dict, interval_miles: float = 50) -> List[Tuple[float, float]]:
        """
        Extract intermediate points along the route at regular intervals
        Used for checking fuel stations along the way
        """
        points = []
        
        if 'geometry' not in route_data or route_data['geometry']['type'] != 'LineString':
            return points
        
        coordinates = route_data['geometry']['coordinates']
        
        # Convert to (lat, lon) format
        coords = [(coord[1], coord[0]) for coord in coordinates]
        
        # Sample points at intervals (simplified - in production, use proper linear referencing)
        total_distance = route_data['distance']
        num_points = max(2, int(total_distance / interval_miles))
        
        if len(coords) <= num_points:
            return coords
        
        # Sample evenly spaced points
        step = len(coords) // num_points
        for i in range(0, len(coords), step):
            points.append(coords[i])
            if len(points) >= num_points:
                break
        
        return points