from django.urls import path
from core import views
from django.urls import path




urlpatterns = [
  path("export-dashboard/", views.export_dashboard_excel, name="export_dashboard"),
    path('', views.home, name='home'),
    path('map/', views.map_view, name='map'),
    path('logout/', views.logout_view, name='logout'),
    path('sites/', views.site_list, name='site_list'),
    path('sites/add/', views.site_create, name='site_create'),
    path('sites/edit/<int:pk>/', views.site_update, name='site_update'),
    path('sites/delete/<int:pk>/', views.site_delete, name='site_delete'),
    path('import-excel/', views.import_excel, name='import_excel'),
    path('login/', views.login_view, name='login'),
    path("pci-planner/", views.pci_page, name="pci_page"),
path("get-new-pci/", views.get_new_pci, name="get_new_pci"),
path("upload-alarm/", views.upload_alarm, name="upload_alarm"),
    
path("site/<str:site_name>/", views.site_detail, name="site_detail"),
    path('users/', views.user_list, name='user_list'),
path('users/add/', views.user_create, name='user_create'),
path('users/edit/<int:pk>/', views.user_update, name='user_update'),
path('users/delete/<int:pk>/', views.user_delete, name='user_delete'),
]