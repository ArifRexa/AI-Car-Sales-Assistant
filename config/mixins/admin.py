from django.contrib import admin


class BaseDjangoAdmin(admin.ModelAdmin):
    
    def get_queryset(self, request):
        return super().get_queryset(request).get_all()