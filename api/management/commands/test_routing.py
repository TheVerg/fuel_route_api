from django.core.management.base import BaseCommand
from api.services.routing import RoutingService

class Command(BaseCommand):
    help = 'Test routing service integration'
    
    def handle(self, *args, **kwargs):
        routing = RoutingService()
        
        # Test route from NYC to LA
        route = routing.get_route(
            40.7128, -74.0060,  
            34.0522, -118.2437 
        )
        
        self.stdout.write(f"Distance: {route['distance']} miles")
        self.stdout.write(f"Duration: {route['duration']} minutes")
        self.stdout.write(f"Geometry points: {len(route['geometry']['coordinates'])}")
        
        # Test intermediate points
        points = routing.get_intermediate_points(route)
        self.stdout.write(f"Intermediate points: {len(points)}")
        
        self.stdout.write(self.style.SUCCESS('Routing test completed!'))