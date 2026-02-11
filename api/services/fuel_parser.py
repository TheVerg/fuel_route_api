import csv
import json
import os
import logging
from typing import List, Dict, Optional, Tuple
from django.conf import settings
from .geocoder import GeocodingService

logger = logging.getLogger(__name__)

class FuelCSVParser:
    """Flexible parser for fuel price CSV files"""
    

    "OPIS"" Truckstop" "ID"	"Truckstop" "Name"	"Address" "City"	"State""	Rack" "ID"	"Retail" "Price"

    # Common column name mappings for different CSV formats
    COLUMN_MAPPINGS = {
        'station_id': ['OPIS Truckstop ID', 'StationID', 'station_id', 'id', 'ID'],
        'name': ['Truckstop Name', 'StationName', 'station_name', 'name'],
        'address': ['Address', 'address', 'street'],
        'city': ['City', 'city'],
        'state': ['State', 'state'],
        'price': ['Retail Price', 'Price', 'price', 'FuelPrice'],
        'rack_id': ['Rack ID', 'rack_id'],
    }
    
    def __init__(self, csv_path: Optional[str] = None):
        if csv_path is None:
            csv_path = os.path.join(settings.BASE_DIR, 'data', 'fuel-prices-for-be-assessment.csv')
        self.csv_path = csv_path
        self._cached_data = None
        self._headers = None
        self.geocoder = GeocodingService()
        
    def parse_csv(self) -> List[Dict]:
        """Parse CSV file and return list of fuel stations"""
        if self._cached_data is not None:
            return self._cached_data
        
        stations = []
        
        if not os.path.exists(self.csv_path):
            logger.warning(f"CSV file not found: {self.csv_path}")
            return self._get_sample_data()
        
        try:
            # Detect CSV format
            delimiter = self._detect_delimiter()
            encoding = self._detect_encoding()
            
            with open(self.csv_path, 'r', encoding=encoding) as f:
                # Sniff dialect
                sample = f.read(1024)
                f.seek(0)
                
                try:
                    dialect = csv.Sniffer().sniff(sample)
                    delimiter = dialect.delimiter
                except:
                    # Default to detected delimiter
                    pass
                
                reader = csv.reader(f, delimiter=delimiter)
                
                # Read headers
                headers = next(reader)
                self._headers = [h.strip() for h in headers]
                
                # Map headers to our standard names
                column_indices = self._map_headers(self._headers)
                
                # Parse rows
                for row_num, row in enumerate(reader, start=2):  # start=2 for header row
                    try:
                        station = self._parse_row(row, column_indices, row_num)
                        if station:
                            stations.append(station)
                    except Exception as e:
                        logger.warning(f"Error parsing row {row_num}: {e}")
                        continue
                
                logger.info(f"Successfully parsed {len(stations)} fuel stations")
                self._cached_data = stations
                return stations
                
        except Exception as e:
            logger.error(f"Error parsing CSV: {e}")
            return self._get_sample_data()
    
    def _detect_delimiter(self) -> str:
        """Detect CSV delimiter"""
        try:
            with open(self.csv_path, 'r', encoding='utf-8') as f:
                sample = f.read(1024)
            
            # Check for common delimiters
            delimiters = [',', ';', '\t', '|']
            counts = {delim: sample.count(delim) for delim in delimiters}
            
            # Return most frequent delimiter
            return max(counts.items(), key=lambda x: x[1])[0]
        except:
            return ','  # Default to comma
    
    def _detect_encoding(self) -> str:
        """Try to detect file encoding"""
        encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
        
        for encoding in encodings:
            try:
                with open(self.csv_path, 'r', encoding=encoding) as f:
                    f.read(1024)
                return encoding
            except UnicodeDecodeError:
                continue
        
        return 'utf-8'  # Default
    
    def _map_headers(self, headers: List[str]) -> Dict[str, int]:
        """Map CSV headers to our standard column names"""
        column_indices = {}
        
        for std_name, possible_names in self.COLUMN_MAPPINGS.items():
            for possible_name in possible_names:
                if possible_name in headers:
                    column_indices[std_name] = headers.index(possible_name)
                    break
                # Also check case-insensitive
                for header in headers:
                    if header.lower() == possible_name.lower():
                        column_indices[std_name] = headers.index(header)
                        break
        
        # Log which columns were found
        found = list(column_indices.keys())
        logger.info(f"Found columns: {found}")
        logger.info(f"Missing columns: {set(self.COLUMN_MAPPINGS.keys()) - set(found)}")
        
        return column_indices
    
    def _parse_row(self, row: List[str], column_indices: Dict[str, int], row_num: int) -> Optional[Dict]:
        """Parse a single row into a station dictionary"""
        station = {}
        
        # Get values using column indices
        for field, idx in column_indices.items():
            if idx < len(row):
                station[field] = row[idx].strip()
        
        # Skip if missing essential info
        if not station.get('name') or not station.get('state'):
            logger.warning(f"Row {row_num}: Missing name or state")
            return None
        
        # Parse price
        price = self._parse_float(station.get('price', '0'))
        if price <= 0:
            logger.warning(f"Row {row_num}: Invalid price ({price})")
            return None
        
        station['price'] = price
        
        # Geocode if missing coordinates
        if 'lat' not in station or 'lng' not in station or not station.get('lat') or not station.get('lng'):
            logger.info(f"Row {row_num}: Geocoding {station.get('name')}")
            station = self.geocoder.geocode_station(station)
        
        # Add unique ID if missing
        if not station.get('station_id'):
            station['station_id'] = f"station_{row_num}"
        
        return station
        
    def _parse_float(self, value: str) -> float:
        """Safely parse float, handling currency symbols and commas"""
        if not value:
            return 0.0
        
        # Remove currency symbols and commas
        value = str(value).strip()
        value = value.replace('$', '').replace(',', '').replace('USD', '')
        
        try:
            return float(value)
        except ValueError:
            #To extract any number from the string
            import re
            numbers = re.findall(r"[-+]?\d*\.\d+|\d+", value)
            if numbers:
                return float(numbers[0])
            return 0.0
    
    def get_csv_info(self) -> Dict:
        """Get information about the CSV file"""
        info = {
            'file_path': self.csv_path,
            'exists': os.path.exists(self.csv_path),
            'headers': self._headers,
            'sample_stations': []
        }
        
        if os.path.exists(self.csv_path):
            info['file_size'] = os.path.getsize(self.csv_path)
            info['last_modified'] = os.path.getmtime(self.csv_path)
            
            # Parse a few stations for sample
            stations = self.parse_csv()[:5]
            info['sample_stations'] = stations
            info['total_stations'] = len(self.parse_csv()) if self._cached_data else 'Not parsed yet'
        
        return info
    
    def export_to_json(self, output_path: Optional[str] = None) -> str:
        """Export parsed data to JSON file for faster loading"""
        if output_path is None:
            output_path = os.path.join(settings.BASE_DIR, 'data', 'fuel_stations.json')
        
        stations = self.parse_csv()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(stations, f, indent=2, default=str)
        
        logger.info(f"Exported {len(stations)} stations to {output_path}")
        return output_path
    
    def _get_sample_data(self) -> List[Dict]:
        """Return sample data for development/testing"""
        logger.warning("Using sample data - CSV file not found or couldn't be parsed")
        return [
            {
                'station_id': 'sample_1',
                'name': 'Shell Station',
                'address': '123 Main St',
                'city': 'New York',
                'state': 'NY',
                'zip_code': '10001',
                'lat': 40.7128,
                'lng': -74.0060,
                'price': 3.65,
                'brand': 'Shell',
                'fuel_type': 'Regular',
                'last_updated': '2024-01-01'
            },
            {
                'station_id': 'sample_2',
                'name': 'Chevron Station',
                'address': '456 Oak Ave',
                'city': 'Los Angeles',
                'state': 'CA',
                'zip_code': '90001',
                'lat': 34.0522,
                'lng': -118.2437,
                'price': 3.89,
                'brand': 'Chevron',
                'fuel_type': 'Regular',
                'last_updated': '2024-01-01'
            }
        ]