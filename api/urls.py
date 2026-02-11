from django.urls import path
from .views import RouteView, FuelDataView, cheapest_station, fuel_stations_near

urlpatterns = [
    path('route/', RouteView.as_view(), name='route'),
    path('fuel-data/', FuelDataView.as_view(), name='fuel-data'),
    path('fuel-stations/near/', fuel_stations_near, name='fuel-stations-near'),
    path('fuel-stations/cheapest/', cheapest_station, name='cheapest-station'),
]
