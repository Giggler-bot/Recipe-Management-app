# recipes/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# API Router
router = DefaultRouter()
router.register(r'users', views.UserViewSet)
router.register(r'categories', views.CategoryViewSet)
router.register(r'ingredients', views.IngredientViewSet)
router.register(r'recipes', views.RecipeViewSet)

# Web Interface URLs
web_urlpatterns = [
    path('dashboard/', views.recipe_dashboard, name='recipe_dashboard'),
    path('recipes/', views.recipe_list, name='recipe_list'),
    path('recipes/<int:recipe_id>/', views.recipe_detail, name='recipe_detail'),
    path('recipes/create/', views.recipe_create, name='recipe_create'),
     path('recipes/<int:recipe_id>/update/', views.recipe_update, name='recipe_update'),
    path('recipes/<int:recipe_id>/delete/', views.recipe_delete, name='recipe_delete'),
    path('my-recipes/', views.my_recipes, name='my_recipes'),
]

# API URLs
api_urlpatterns = [
    path('', include(router.urls)),
    path('auth/', include('rest_framework.urls')),
]

urlpatterns = [
    path('api/', include(api_urlpatterns)),
] + web_urlpatterns