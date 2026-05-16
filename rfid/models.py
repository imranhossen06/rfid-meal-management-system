from django.db import models
from django.contrib.auth.models import User
import uuid


class RFIDCard(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rfid_cards')
    card_uid = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    issued_date = models.DateField(auto_now_add=True)
    expiry_date = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Card: {self.card_uid} - {self.user.get_full_name() or self.user.username}"

    @staticmethod
    def generate_uid():
        return str(uuid.uuid4()).replace('-', '').upper()[:12]

    class Meta:
        verbose_name = 'RFID Card'
        verbose_name_plural = 'RFID Cards'
        ordering = ['-issued_date']


class RFIDScanLog(models.Model):
    STATUS_CHOICES = [
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('duplicate', 'Duplicate'),
        ('invalid_time', 'Invalid Time'),
        ('inactive', 'Card Inactive'),
        ('absent', 'Marked Absent'),
    ]

    card = models.ForeignKey(RFIDCard, on_delete=models.SET_NULL, null=True, blank=True)
    card_uid_scanned = models.CharField(max_length=100)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    scan_time = models.DateTimeField(auto_now_add=True)
    meal_type = models.CharField(max_length=20, blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='success')
    message = models.CharField(max_length=255, blank=True, null=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)

    def __str__(self):
        return f"{self.card_uid_scanned} - {self.status} - {self.scan_time.strftime('%Y-%m-%d %H:%M')}"

    class Meta:
        verbose_name = 'RFID Scan Log'
        verbose_name_plural = 'RFID Scan Logs'
        ordering = ['-scan_time']