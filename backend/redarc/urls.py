from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)


@api_view(['GET'])
@permission_classes([AllowAny])
def api_root(request):
    return Response({
        'status': 'ok',
        'version': 'v1',
        'endpoints': {
            'auth': '/api/v1/auth/',
            'targets': '/api/v1/targets/',
            'scans': '/api/v1/scans/',
            'hosts': '/api/v1/hosts/',
            'dashboard': '/api/v1/dashboard/',
            'accounts': '/api/v1/accounts/',
        },
    })


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/v1/', api_root, name='api-root'),
    path('api/v1/auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('api/v1/auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/v1/', include('scanner.urls')),
    path('api/v1/accounts/', include('accounts.urls')),
]
