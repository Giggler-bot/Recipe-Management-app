# recipes/admin.py
from django.contrib import admin
from .models import Recipe, Category, Ingredient, RecipeIngredient, UserProfile

class RecipeIngredientInline(admin.TabularInline):
    model = RecipeIngredient
    extra = 1

@admin.register(Recipe)
class RecipeAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'category', 'difficulty', 'prep_time', 'cook_time', 'created_at']
    list_filter = ['category', 'difficulty', 'created_at', 'author']
    search_fields = ['title', 'description', 'instructions']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [RecipeIngredientInline]
    
    fieldsets = (
        (None, {
            'fields': ('title', 'description', 'category', 'author')
        }),
        ('Recipe Details', {
            'fields': ('instructions', 'prep_time', 'cook_time', 'servings', 'difficulty')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at']

@admin.register(Ingredient)
class IngredientAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']
    search_fields = ['name']
    readonly_fields = ['created_at']

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'created_at']
    readonly_fields = ['created_at']
    filter_horizontal = ['favorite_recipes']