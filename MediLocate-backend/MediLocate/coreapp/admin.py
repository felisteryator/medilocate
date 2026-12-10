from django.contrib import admin

from .models import ContactInquiry


@admin.register(ContactInquiry)
class ContactInquiryAdmin(admin.ModelAdmin):
    list_display = ("subject", "name", "email", "submitted_at")
    list_filter = ("submitted_at",)
    search_fields = ("name", "email", "subject", "message")
    readonly_fields = ("submitted_at",)
