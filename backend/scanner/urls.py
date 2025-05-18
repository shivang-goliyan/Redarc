from django.urls import path
from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register(r'targets', views.ScanTargetViewSet, basename='scantarget')
router.register(r'scans', views.ScanViewSet, basename='scan')
router.register(r'hosts', views.HostViewSet, basename='host')

urlpatterns = [
    path('dashboard/summary/', views.DashboardSummaryView.as_view(), name='dashboard-summary'),
    path('dashboard/risk-trend/', views.DashboardRiskTrendView.as_view(), name='dashboard-risk-trend'),
    path('dashboard/top-hosts/', views.DashboardTopHostsView.as_view(), name='dashboard-top-hosts'),
] + router.urls
