import csv
import json
from typing import List, Dict
import os
from django.conf import settings

class FuelDataLoader:
    def __init__(self):
        self.data_path = os.path.join(settings.BASE_DIR, 'data', 'fuel-prices-for-be-assessment.csv')
        self.cache = None
    
    def load_fuel_stations(self) -> List[Dict]:
        if self.cache is not None:
            return self.cache

        stations = []

        try:
            with open(self.data_path, 'r', encoding='utf-8') as csvfile:
                reader = csv.reader(csvfile, delimiter=',')
                headers = next(reader)
                headers = [h.strip() for h in headers]

                for row in reader:
                    row = dict(zip(headers, row))

                    price = self._parse_float(row.get('Retail Price'))

                    if price <= 0:
                        continue

                    station = {
                        'id': row.get('OPIS Truckstop ID'),
                        'name': row.get('Truckstop Name'),
                        'address': row.get('Address'),
                        'city': row.get('City'),
                        'state': row.get('State'),
                        'price': price,
                        'lat': None,
                        'lng': None,
                        'approx_location': True,
                        'source': 'csv'
                    }

                    stations.append(station)

            self.cache = stations
            return stations

        except FileNotFoundError:
            print(f"❌ CSV not found at {self.data_path}")
            return self._get_sample_stations()

        except Exception as e:
            print(f"❌ CSV parsing error: {e}")
            return self._get_sample_stations()


    def get_stations_in_state(self, state: str) -> List[Dict]:
        """Get fuel stations in a specific state"""
        stations = self.load_fuel_stations()
        return [s for s in stations if s['state'].upper() == state.upper()]
    
    def get_stations_near_location(self, lat: float, lng: float, radius_miles: float = 100) -> List[Dict]:
        """
        Get stations near a location (simplified - in production, use spatial index)
        """
        from geopy.distance import geodesic
        
        stations = self.load_fuel_stations()
        nearby = []
        
        target = (lat, lng)
        
        for station in stations:
            station_loc = (station['lat'], station['lng'])
            distance = geodesic(target, station_loc).miles
            
            if distance <= radius_miles:
                station['distance'] = round(distance, 2)
                nearby.append(station)
        
        # Sort by distance
        return sorted(nearby, key=lambda x: x['distance'])
    
    def _parse_float(self, value):
        """Safely parse float values"""
        try:
            return float(value)
        except (ValueError, TypeError):
            return 0.0
    
    def _get_sample_stations(self) -> List[Dict]:
        """Provide sample data if CSV is not available"""
        return [
            {
                'id': '1',
                'name': 'Sample Station 1',
                'address': '123 Main St',
                'city': 'New York',
                'state': 'NY',
                'lat': 40.7128,
                'lng': -74.0060,
                'price': 3.50,
                'brand': 'Shell'
            },
            {
                'id': '2',
                'name': 'Sample Station 2',
                'address': '456 Oak Ave',
                'city': 'Los Angeles',
                'state': 'CA',
                'lat': 34.0522,
                'lng': -118.2437,
                'price': 3.75,
                'brand': 'Chevron'
            }
        ]
    
    def get_csv_info(self) -> Dict:
        """Get information about the CSV file"""
        info = {
            'exists': False,
            'path': self.data_path,
            'size': 0,
            'rows': 0,
            'columns': []
        }
        
        try:
            if os.path.exists(self.data_path):
                info['exists'] = True
                info['size'] = os.path.getsize(self.data_path)
                
                with open(self.data_path, 'r', encoding='utf-8') as csvfile:
                    reader = csv.DictReader(csvfile)
                    info['columns'] = reader.fieldnames or []
                    # Count rows
                    info['rows'] = sum(1 for row in reader)
                    
        except Exception as e:
            info['error'] = str(e)
            
        return info
    
    @property
    def json_path(self) -> str:
        """Get path to JSON cache file"""
        return os.path.join(settings.BASE_DIR, 'data', 'fuel_stations.json')
    
    def save_to_json(self, output_path: str = None):
        """Convert CSV to JSON for faster loading"""
        if output_path is None:
            output_path = os.path.join(settings.BASE_DIR, 'data', 'fuel_stations.json')
        
        stations = self.load_fuel_stations()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(stations, f, indent=2)
        
        print(f"Saved {len(stations)} stations to {output_path}")