import requests
import time
import json
import os
from typing import Dict, Tuple, Optional, List
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

class GeocodingService:
    """Geocode addresses to get coordinates"""
    
    def __init__(self):
        self.cache_file = os.path.join(settings.BASE_DIR, 'data', 'geocode_cache.json')
        self.cache = self._load_cache()
        self.use_nominatim = True  # Free OpenStreetMap geocoder
        self.rate_limit_delay = 1  # seconds between requests
    
    def _load_cache(self) -> Dict:
        """Load cached geocoding results"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
    
    def _save_cache(self):
        """Save cache to file"""
        os.makedirs(os.path.dirname(self.cache_file), exist_ok=True)
        with open(self.cache_file, 'w') as f:
            json.dump(self.cache, f, indent=2)
    
    def geocode_address(self, address: str, city: str, state: str) -> Optional[Tuple[float, float]]:
        """Geocode an address to lat/lng coordinates"""
        # Create cache key
        cache_key = f"{address}, {city}, {state}".lower().strip()
        
        # Check cache first
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if cached and cached.get('lat') and cached.get('lng'):
                return (cached['lat'], cached['lng'])
        
        # Try different geocoding services
        coordinates = None
        
        # Try Nominatim (OpenStreetMap) - free, no API key needed
        coordinates = self._geocode_nominatim(address, city, state)
        
        # Cache the result (even if None)
        self.cache[cache_key] = {
            'lat': coordinates[0] if coordinates else None,
            'lng': coordinates[1] if coordinates else None,
            'address': cache_key
        }
        
        # Save cache every 10 requests
        if len(self.cache) % 10 == 0:
            self._save_cache()
        
        # Rate limiting
        time.sleep(self.rate_limit_delay)
        
        return coordinates
    
    def _geocode_nominatim(self, address: str, city: str, state: str) -> Optional[Tuple[float, float]]:
        """Use OpenStreetMap Nominatim for geocoding"""
        query = f"{address}, {city}, {state}, USA"
        url = "https://nominatim.openstreetmap.org/search"
        
        params = {
            'q': query,
            'format': 'json',
            'limit': 1,
            'countrycodes': 'us'
        }
        
        headers = {
            'User-Agent': 'FuelRouteOptimizer/1.0 (contact@example.com)'
        }
        
        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    lat = float(data[0]['lat'])
                    lon = float(data[0]['lon'])
                    logger.info(f"Geocoded: {query} -> ({lat}, {lon})")
                    return (lat, lon)
            
            logger.warning(f"No results for: {query}")
            return None
            
        except Exception as e:
            logger.error(f"Geocoding error for {query}: {e}")
            return None
    
    def geocode_station(self, station: Dict) -> Dict:
        """Geocode a station and add coordinates"""
        if 'lat' in station and 'lng' in station and station['lat'] and station['lng']:
            # Already has coordinates
            return station
        
        address = station.get('address', '')
        city = station.get('city', '')
        state = station.get('state', '')
        
        if address and city and state:
            coordinates = self.geocode_address(address, city, state)
            if coordinates:
                station['lat'] = coordinates[0]
                station['lng'] = coordinates[1]
                station['geocoded'] = True
            else:
                # Fallback: Use state center coordinates
                station['lat'], station['lng'] = self._get_state_center(state)
                station['geocoded'] = False
                station['approx_location'] = True
        
        return station
    
    def _get_state_center(self, state_code: str) -> Tuple[float, float]:
        """Get approximate center coordinates for a state"""
        state_centers = {
            'AL': (32.806671, -86.791130),
            'AK': (61.370716, -152.404419),
            'AZ': (33.729759, -111.431221),
            'AR': (34.969704, -92.373123),
            'CA': (36.116203, -119.681564),
            'CO': (39.059811, -105.311104),
            'CT': (41.597782, -72.755371),
            'DE': (39.318523, -75.507141),
            'FL': (27.766279, -81.686783),
            'GA': (33.040619, -83.643074),
            'HI': (21.094318, -157.498337),
            'ID': (44.240459, -114.478828),
            'IL': (40.349457, -88.986137),
            'IN': (39.849426, -86.258278),
            'IA': (42.011539, -93.210526),
            'KS': (38.526600, -96.726486),
            'KY': (37.668140, -84.670067),
            'LA': (31.169546, -91.867805),
            'ME': (44.693947, -69.381927),
            'MD': (39.063946, -76.802101),
            'MA': (42.230171, -71.530106),
            'MI': (43.326618, -84.536095),
            'MN': (45.694454, -93.900192),
            'MS': (32.741646, -89.678696),
            'MO': (38.456085, -92.288368),
            'MT': (46.921925, -110.454353),
            'NE': (41.125370, -98.268082),
            'NV': (38.313515, -117.055374),
            'NH': (43.452492, -71.563896),
            'NJ': (40.298904, -74.521011),
            'NM': (34.840515, -106.248482),
            'NY': (42.165726, -74.948051),
            'NC': (35.630066, -79.806419),
            'ND': (47.528912, -99.784012),
            'OH': (40.388783, -82.764915),
            'OK': (35.565342, -96.928917),
            'OR': (44.572021, -122.070938),
            'PA': (40.590752, -77.209755),
            'RI': (41.680893, -71.511780),
            'SC': (33.856892, -80.945007),
            'SD': (44.299782, -99.438828),
            'TN': (35.747845, -86.692345),
            'TX': (31.054487, -97.563461),
            'UT': (40.150032, -111.862434),
            'VT': (44.045876, -72.710686),
            'VA': (37.769337, -78.169968),
            'WA': (47.400902, -121.490494),
            'WV': (38.491226, -80.954453),
            'WI': (44.268543, -89.616508),
            'WY': (42.755966, -107.302490),
        }
        
        return state_centers.get(state_code.upper(), (39.8283, -98.5795))  # Default: USA center
    
    def bulk_geocode(self, stations: List[Dict], limit: int = None) -> List[Dict]:
        """Geocode multiple stations"""
        if limit:
            stations = stations[:limit]
        
        geocoded_stations = []
        for i, station in enumerate(stations):
            logger.info(f"Geocoding station {i+1}/{len(stations)}: {station.get('name')}")
            geocoded = self.geocode_station(station)
            geocoded_stations.append(geocoded)
        
        # Save cache after bulk operation
        self._save_cache()
        
        return geocoded_stations