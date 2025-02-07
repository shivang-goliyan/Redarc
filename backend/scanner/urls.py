from rest_framework.routers import SimpleRouter
from . import views

router = SimpleRouter()
router.register(r'targets', views.ScanTargetViewSet, basename='scantarget')
router.register(r'scans', views.ScanViewSet, basename='scan')
router.register(r'hosts', views.HostViewSet, basename='host')

urlpatterns = router.urls
