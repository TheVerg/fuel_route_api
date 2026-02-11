from django.core.management.base import BaseCommand
from api.services.fuel_parser import FuelCSVParser
from api.services.geocoder import GeocodingService
import json
import os
from django.conf import settings

class Command(BaseCommand):
    help = 'Geocode fuel stations from CSV'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--limit',
            type=int,
            default=100,
            help='Number of stations to geocode (default: 100)'
        )
        parser.add_argument(
            '--skip-geocode',
            action='store_true',
            help='Skip geocoding, just parse CSV'
        )
    
    def handle(self, *args, **options):
        parser = FuelCSVParser()
        geocoder = GeocodingService()
        
        # Parse stations
        self.stdout.write("Parsing CSV file...")
        stations = parser.parse_csv()
        
        if not stations:
            self.stdout.write(self.style.ERROR("No stations parsed from CSV"))
            return
        
        self.stdout.write(f"Found {len(stations)} stations in CSV")
        
        # Check which stations need geocoding
        stations_with_coords = [s for s in stations if s.get('lat') and s.get('lng')]
        stations_without_coords = [s for s in stations if not s.get('lat') or not s.get('lng')]
        
        self.stdout.write(f"Stations with coordinates: {len(stations_with_coords)}")
        self.stdout.write(f"Stations needing geocoding: {len(stations_without_coords)}")
        
        # Geocode if needed
        if not options['skip_geocode'] and stations_without_coords:
            limit = options['limit']
            to_geocode = stations_without_coords[:limit]
            
            self.stdout.write(f"\nGeocoding {len(to_geocode)} stations...")
            geocoded = geocoder.bulk_geocode(to_geocode)
            
            # Update stations list
            for i, station in enumerate(stations):
                if i < len(geocoded):
                    stations[i] = geocoded[i]
        
        # Save to JSON
        json_path = os.path.join(settings.BASE_DIR, 'data', 'fuel_stations.json')
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(stations, f, indent=2, default=str)
        
        self.stdout.write(self.style.SUCCESS(f"\nSaved {len(stations)} stations to {json_path}"))
        
        # Show sample of geocoded stations
        self.stdout.write("\nSample geocoded stations:")
        for i, station in enumerate(stations[:5]):
            self.stdout.write(f"\n{i+1}. {station.get('name')}")
            self.stdout.write(f"   Location: {station.get('city')}, {station.get('state')}")
            self.stdout.write(f"   Coordinates: ({station.get('lat', 'N/A')}, {station.get('lng', 'N/A')})")
            self.stdout.write(f"   Price: ${station.get('price', 'N/A')}/gal")
            if station.get('geocoded'):
                self.stdout.write("Geocoded")
            elif station.get('approx_location'):
                self.stdout.write("Approximate location (state center)")