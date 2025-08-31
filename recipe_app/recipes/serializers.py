# recipes/serializers.py
from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Recipe, Category, Ingredient, RecipeIngredient, UserProfile

class UserSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password']
    
    def create(self, validated_data):
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user

class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    
    class Meta:
        model = UserProfile
        fields = ['user', 'bio', 'favorite_recipes', 'created_at']

class CategorySerializer(serializers.ModelSerializer):
    recipe_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'recipe_count', 'created_at']
    
    def get_recipe_count(self, obj):
        return obj.recipes.count()

class IngredientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ingredient
        fields = ['id', 'name', 'created_at']

class RecipeIngredientSerializer(serializers.ModelSerializer):
    ingredient = IngredientSerializer(read_only=True)
    ingredient_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = RecipeIngredient
        fields = ['ingredient', 'ingredient_id', 'quantity', 'notes']

class RecipeSerializer(serializers.ModelSerializer):
    author = UserSerializer(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    recipe_ingredients = RecipeIngredientSerializer(
        source='recipeingredient_set', 
        many=True, 
        read_only=True
    )
    total_time = serializers.ReadOnlyField()
    
    class Meta:
        model = Recipe
        fields = [
            'id', 'title', 'description', 'instructions', 
            'prep_time', 'cook_time', 'total_time', 'servings', 
            'difficulty', 'author', 'category', 'category_name',
            'recipe_ingredients', 'created_at', 'updated_at'
        ]

class RecipeCreateUpdateSerializer(serializers.ModelSerializer):
    ingredients_data = serializers.ListField(
        child=serializers.DictField(), 
        write_only=True
    )
    
    class Meta:
        model = Recipe
        fields = [
            'title', 'description', 'instructions', 
            'prep_time', 'cook_time', 'servings', 
            'difficulty', 'category', 'ingredients_data'
        ]
    
    def create(self, validated_data):
        ingredients_data = validated_data.pop('ingredients_data')
        recipe = Recipe.objects.create(**validated_data)
        
        for ingredient_data in ingredients_data:
            ingredient, created = Ingredient.objects.get_or_create(
                name=ingredient_data['name']
            )
            RecipeIngredient.objects.create(
                recipe=recipe,
                ingredient=ingredient,
                quantity=ingredient_data['quantity'],
                notes=ingredient_data.get('notes', '')
            )
        
        return recipe
    
    def update(self, instance, validated_data):
        ingredients_data = validated_data.pop('ingredients_data', None)
        
        # Update recipe fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        # Update ingredients if provided
        if ingredients_data is not None:
            # Clear existing ingredients
            instance.recipeingredient_set.all().delete()
            
            # Add new ingredients
            for ingredient_data in ingredients_data:
                ingredient, created = Ingredient.objects.get_or_create(
                    name=ingredient_data['name']
                )
                RecipeIngredient.objects.create(
                    recipe=instance,
                    ingredient=ingredient,
                    quantity=ingredient_data['quantity'],
                    notes=ingredient_data.get('notes', '')
                )
        
        return instance

class RecipeListSerializer(serializers.ModelSerializer):
    """Simplified serializer for recipe lists"""
    author_name = serializers.CharField(source='author.username', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    total_time = serializers.ReadOnlyField()
    
    class Meta:
        model = Recipe
        fields = [
            'id', 'title', 'description', 'prep_time', 
            'cook_time', 'total_time', 'servings', 
            'difficulty', 'author_name', 'category_name', 'created_at'
        ]