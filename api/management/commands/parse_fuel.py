from django.core.management.base import BaseCommand
from api.services.fuel_parser import FuelCSVParser
from api.services.fuel_loader import FuelDataLoader
import json

class Command(BaseCommand):
    help = 'Parse and test fuel CSV data'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--export',
            action='store_true',
            help='Export parsed data to JSON'
        )
        parser.add_argument(
            '--test',
            action='store_true',
            help='Test with sample coordinates'
        )
    
    def handle(self, *args, **options):
        parser = FuelCSVParser()
        loader = FuelDataLoader()
        
        # Get CSV info
        info = parser.get_csv_info()
        
        self.stdout.write(f"CSV File: {info['file_path']}")
        self.stdout.write(f"Exists: {info['exists']}")
        self.stdout.write(f"Headers: {info['headers']}")
        
        if info['exists']:
            # Parse stations
            stations = parser.parse_csv()
            self.stdout.write(f"\nParsed {len(stations)} stations")
            
            if stations:
                self.stdout.write("\nFirst 3 stations:")
                for i, station in enumerate(stations[:3]):
                    self.stdout.write(f"\n{i+1}. {station.get('name', 'Unknown')}")
                    self.stdout.write(f"   Location: ({station['lat']}, {station['lng']})")
                    self.stdout.write(f"   Price: ${station['price']}/gal")
                    self.stdout.write(f"   State: {station.get('state', 'N/A')}")
            
            # Export to JSON if requested
            if options['export']:
                json_path = parser.export_to_json()
                self.stdout.write(self.style.SUCCESS(f"\nExported to: {json_path}"))
            
            # Test loader functions
            if options['test']:
                self.stdout.write("\n--- Testing Loader Functions ---")
                
                # Test getting stations near NYC
                nyc_stations = loader.get_stations_near_location(40.7128, -74.0060, 50)
                self.stdout.write(f"Stations near NYC (50mi radius): {len(nyc_stations)}")
                
                if nyc_stations:
                    cheapest = loader.get_cheapest_in_radius(40.7128, -74.0060, 50)
                    if cheapest:
                        self.stdout.write(f"Cheapest near NYC: {cheapest['name']} - ${cheapest['price']}/gal")
                
                # Test getting stations in CA
                ca_stations = loader.get_stations_in_state('CA')
                self.stdout.write(f"Stations in California: {len(ca_stations)}")
        
        else:
            self.stdout.write(self.style.WARNING("CSV file not found, using sample data"))