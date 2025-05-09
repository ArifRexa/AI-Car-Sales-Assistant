from django.urls import path
from . import views

urlpatterns = [
    path('v1/talk_to_human/', views.ChatAPIView.as_view(), name='chat_api'),
    path('call-logs/', views.TalkToHumanBookingsListAPIView.as_view(), name='call_log_list'),
    path('departments/', views.DepartmentListCreateView.as_view(), name='department-list-create'),
    path('departments/<int:id>/', views.DepartmentDetailView.as_view(), name='department-detail-crud'),
]