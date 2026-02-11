# api/management/commands/create_sample_data.py
from django.core.management.base import BaseCommand
import json
import random
import os
from django.conf import settings

class Command(BaseCommand):
    help = 'Create sample fuel station data with coordinates'
    
    def handle(self, *args, **options):
        # Major highway routes across USA with sample coordinates
        sample_stations = []
        
        # Route from NYC to LA (I-80/I-40 corridor)
        route_coordinates = [
            # NYC to Chicago segment
            {"city": "New York", "state": "NY", "lat": 40.7128, "lng": -74.0060},
            {"city": "Philadelphia", "state": "PA", "lat": 39.9526, "lng": -75.1652},
            {"city": "Columbus", "state": "OH", "lat": 39.9612, "lng": -82.9988},
            {"city": "Indianapolis", "state": "IN", "lat": 39.7684, "lng": -86.1581},
            {"city": "St. Louis", "state": "MO", "lat": 38.6270, "lng": -90.1994},
            {"city": "Kansas City", "state": "MO", "lat": 39.0997, "lng": -94.5786},
            {"city": "Denver", "state": "CO", "lat": 39.7392, "lng": -104.9903},
            {"city": "Salt Lake City", "state": "UT", "lat": 40.7608, "lng": -111.8910},
            {"city": "Las Vegas", "state": "NV", "lat": 36.1699, "lng": -115.1398},
            {"city": "Los Angeles", "state": "CA", "lat": 34.0522, "lng": -118.2437},
        ]
        
        # Create stations along the route
        station_id = 1
        for i, location in enumerate(route_coordinates):
            # Create 2-3 stations near each major city
            for j in range(random.randint(2, 3)):
                # Add some random variation to coordinates
                lat_variation = random.uniform(-0.2, 0.2)
                lng_variation = random.uniform(-0.2, 0.2)
                
                station = {
                    "station_id": f"sample_{station_id}",
                    "name": f"Fuel Station {station_id}",
                    "address": f"{random.randint(100, 999)} Main St",
                    "city": location["city"],
                    "state": location["state"],
                    "lat": location["lat"] + lat_variation,
                    "lng": location["lng"] + lng_variation,
                    "price": round(random.uniform(3.00, 4.50), 2),
                    "brand": random.choice(["Shell", "Chevron", "Exxon", "BP", "Valero", "7-Eleven"]),
                    "fuel_type": "Regular",
                    "source": "sample_data"
                }
                sample_stations.append(station)
                station_id += 1
        
        # Add some random stations in other states for variety
        additional_states = [
            {"state": "TX", "lat": 31.9686, "lng": -99.9018, "city": "Dallas"},
            {"state": "FL", "lat": 27.6648, "lng": -81.5158, "city": "Orlando"},
            {"state": "WA", "lat": 47.6062, "lng": -122.3321, "city": "Seattle"},
            {"state": "GA", "lat": 33.7490, "lng": -84.3880, "city": "Atlanta"},
        ]
        
        for state in additional_states:
            for j in range(3):
                station = {
                    "station_id": f"sample_{station_id}",
                    "name": f"{state['state']} Station {j+1}",
                    "address": f"{random.randint(100, 999)} Highway Ave",
                    "city": state["city"],
                    "state": state["state"],
                    "lat": state["lat"] + random.uniform(-0.5, 0.5),
                    "lng": state["lng"] + random.uniform(-0.5, 0.5),
                    "price": round(random.uniform(3.00, 4.50), 2),
                    "brand": random.choice(["Shell", "Chevron", "Exxon"]),
                    "fuel_type": "Regular",
                    "source": "sample_data"
                }
                sample_stations.append(station)
                station_id += 1
        
        # Save to file
        output_path = os.path.join(settings.BASE_DIR, 'data', 'sample_fuel_stations.json')
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(sample_stations, f, indent=2)
        
        self.stdout.write(self.style.SUCCESS(f"Created {len(sample_stations)} sample stations at {output_path}"))
        
        # Show sample
        self.stdout.write("\nSample stations created:")
        for i, station in enumerate(sample_stations[:5]):
            self.stdout.write(f"{i+1}. {station['name']} - {station['city']}, {station['state']}")
            self.stdout.write(f"   Price: ${station['price']}/gal at ({station['lat']:.4f}, {station['lng']:.4f})")