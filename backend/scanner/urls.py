from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'targets', views.ScanTargetViewSet, basename='scantarget')
router.register(r'scans', views.ScanViewSet, basename='scan')
router.register(r'hosts', views.HostViewSet, basename='host')

urlpatterns = [
    path('', views.scanner_root, name='scanner-root'),
    path('', include(router.urls)),
]
