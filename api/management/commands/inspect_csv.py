# api/management/commands/inspect_csv.py
from django.core.management.base import BaseCommand
import csv
import os
from django.conf import settings

class Command(BaseCommand):
    help = 'Inspect CSV file structure'
    
    def handle(self, *args, **options):
        csv_path = os.path.join(settings.BASE_DIR, 'data', 'fuel-prices-for-be-assessment.csv')
        
        if not os.path.exists(csv_path):
            self.stdout.write(self.style.ERROR(f"File not found: {csv_path}"))
            return
        
        try:
            with open(csv_path, 'r', encoding='utf-8') as f:
                # Try to detect delimiter
                sample = f.read(1024)
                f.seek(0)
                
                # Common delimiters
                delimiters = [',', ';', '\t', '|']
                detected_delimiter = ','
                for delim in delimiters:
                    if delim in sample:
                        detected_delimiter = delim
                        break
                
                self.stdout.write(f"Detected delimiter: '{detected_delimiter}'")
                
                # Read first few rows
                reader = csv.reader(f, delimiter=detected_delimiter)
                
                # Get headers
                headers = next(reader)
                self.stdout.write(f"\nHeaders ({len(headers)} columns):")
                for i, header in enumerate(headers):
                    self.stdout.write(f"  {i}: '{header.strip()}'")
                
                # Show first 3 data rows
                self.stdout.write(f"\nFirst 3 data rows:")
                for i in range(3):
                    try:
                        row = next(reader)
                        self.stdout.write(f"\nRow {i+1}:")
                        for j, value in enumerate(row[:10]):  # First 10 columns
                            self.stdout.write(f"  '{headers[j]}': '{value}'")
                    except StopIteration:
                        break
                        
                # Count total rows
                row_count = sum(1 for _ in reader) + 3  
                self.stdout.write(f"\n\nTotal rows (including header): {row_count}")
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error reading CSV: {e}"))