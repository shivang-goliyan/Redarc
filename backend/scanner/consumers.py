import json
import logging

from channels.generic.websocket import AsyncJsonWebSocketConsumer
from django.contrib.auth.models import AnonymousUser

logger = logging.getLogger(__name__)


class ScanProgressConsumer(AsyncJsonWebSocketConsumer):
    """
    WS endpoint: ws/scan/<scan_id>/

    Streams real-time progress for a running scan. Clients only receive —
    no inbound messages are expected.
    """

    async def connect(self):
        self.scan_id = self.scope['url_route']['kwargs']['scan_id']
        self.group_name = f'scan_{self.scan_id}'

        user = self.scope.get('user', AnonymousUser())
        if not user or user.is_anonymous:
            await self.close(code=4001)
            return

        await self.channel_layer.group_add(self.group_name, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'group_name'):
            await self.channel_layer.group_discard(self.group_name, self.channel_name)

    async def receive_json(self, content, **kwargs):
        pass

    # --- group message handlers ---

    async def scan_progress(self, event):
        await self.send_json({
            'type': 'scan.progress',
            'data': event['data'],
        })

    async def scan_completed(self, event):
        await self.send_json({
            'type': 'scan.completed',
            'data': event['data'],
        })

    async def scan_failed(self, event):
        await self.send_json({
            'type': 'scan.failed',
            'data': event['data'],
        })
