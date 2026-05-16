from django.contrib import admin
from .models import RFIDCard, RFIDScanLog


@admin.register(RFIDCard)
class RFIDCardAdmin(admin.ModelAdmin):
    list_display = ['card_uid', 'user', 'is_active', 'issued_date', 'expiry_date']
    list_filter = ['is_active']
    search_fields = ['card_uid', 'user__username', 'user__email']
    list_editable = ['is_active']


@admin.register(RFIDScanLog)
class RFIDScanLogAdmin(admin.ModelAdmin):
    list_display = ['card_uid_scanned', 'user', 'meal_type', 'status', 'scan_time']
    list_filter = ['status', 'meal_type', 'scan_time']
    search_fields = ['card_uid_scanned', 'user__username']
    date_hierarchy = 'scan_time'
    readonly_fields = ['scan_time']