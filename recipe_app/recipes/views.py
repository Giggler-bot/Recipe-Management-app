# recipes/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponseForbidden
from django.views.decorators.http import require_http_methods
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db.models import Q, Avg, Count

# DRF imports
from rest_framework import viewsets, permissions, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.auth.models import User
from django_filters.rest_framework import DjangoFilterBackend

from .models import Recipe, Category, Ingredient, UserProfile, RecipeIngredient
from .serializers import (
    RecipeSerializer, RecipeCreateUpdateSerializer, RecipeListSerializer,
    CategorySerializer, IngredientSerializer, UserSerializer, UserProfileSerializer
)

# ---------------------------
# Web (template) views
# ---------------------------

@login_required
def recipe_dashboard(request):
    user_recipes_qs = Recipe.objects.filter(author=request.user).order_by('-created_at')
    user_recipes = user_recipes_qs[:5]
    recent_recipes = Recipe.objects.select_related('category','author').order_by('-created_at')[:10]
    categories = Category.objects.all()

    context = {
        'user_recipes': user_recipes,
        'recent_recipes': recent_recipes,
        'categories': categories,
        'total_recipes': Recipe.objects.count(),
        'user_recipe_count': user_recipes_qs.count(),
    }
    return render(request, 'recipes/dashboard.html', context)


@login_required
def recipe_list(request):
    qs = Recipe.objects.select_related('category','author').prefetch_related('ingredients').all()

    search_query = (request.GET.get('search') or "").strip()
    category_filter = (request.GET.get('category') or "").strip()
    difficulty_filter = (request.GET.get('difficulty') or "").strip().lower()

    if search_query:
        qs = qs.filter(
            Q(title__icontains=search_query)
            | Q(description__icontains=search_query)
            | Q(ingredients__name__icontains=search_query)
            | Q(category__name__icontains=search_query)
        )

    if category_filter:
        try:
            cid = int(category_filter)
            qs = qs.filter(category_id=cid)
        except ValueError:
            pass

    if difficulty_filter in ('easy','medium','hard'):
        qs = qs.filter(difficulty__iexact=difficulty_filter)

    qs = qs.order_by('-created_at').distinct()

    page_number = request.GET.get('page',1)
    paginator = Paginator(qs, 12)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)

    categories = Category.objects.order_by('name').all()

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'current_search': search_query,
        'current_category': category_filter,
        'current_difficulty': difficulty_filter,
    }
    return render(request, 'recipes/recipe_list.html', context)


@login_required
def recipe_detail(request, recipe_id):
    recipe = get_object_or_404(
        Recipe.objects.select_related('category','author').prefetch_related('ingredients','recipeingredient_set'),
        id=recipe_id
    )

    is_owner = request.user.is_authenticated and (recipe.author == request.user)

    # favorites
    is_favorited = False
    try:
        profile = UserProfile.objects.get(user=request.user)
        is_favorited = recipe in profile.favorite_recipes.all()
    except UserProfile.DoesNotExist:
        is_favorited = False

    # reviews aggregate (if Review model exists)
    try:
        reviews_qs = recipe.reviews.all()
    except Exception:
        reviews_qs = []

    if reviews_qs:
        agg = reviews_qs.aggregate(avg=Avg('rating'), cnt=Count('id'))
        avg_rating = round(agg['avg'],2) if agg['avg'] is not None else None
        reviews_count = agg['cnt'] or 0
        reviews = reviews_qs
    else:
        avg_rating = None
        reviews_count = 0
        reviews = []

    ingredients = recipe.recipeingredient_set.select_related('ingredient').all()

    context = {
        'recipe': recipe,
        'ingredients': ingredients,
        'is_owner': is_owner,
        'is_favorited': is_favorited,
        'reviews': reviews,
        'avg_rating': avg_rating,
        'reviews_count': reviews_count,
    }
    return render(request, 'recipes/recipe_detail.html', context)


@login_required
@require_http_methods(["GET","POST"])
def recipe_create(request):
    if request.method == 'POST':
        # get fields
        title = request.POST.get('title')
        description = request.POST.get('description')
        instructions = request.POST.get('instructions')
        prep_time = request.POST.get('prep_time')
        cook_time = request.POST.get('cook_time')
        servings = request.POST.get('servings')
        difficulty = request.POST.get('difficulty')
        category_id = request.POST.get('category')

        ingredient_names = request.POST.getlist('ingredient_name[]')
        ingredient_quantities = request.POST.getlist('ingredient_quantity[]')

        if not all([title, description, instructions, prep_time, cook_time, servings, difficulty, category_id]):
            messages.error(request, "All required fields must be filled.")
            return render(request, 'recipes/recipe_create.html', {'categories': Category.objects.all()})

        try:
            category = Category.objects.get(id=category_id)
            recipe = Recipe.objects.create(
                title=title,
                description=description,
                instructions=instructions,
                prep_time=int(prep_time),
                cook_time=int(cook_time),
                servings=int(servings),
                difficulty=difficulty,
                category=category,
                author=request.user
            )

            for name, quantity in zip(ingredient_names, ingredient_quantities):
                if name.strip():
                    ing, _ = Ingredient.objects.get_or_create(name=name.strip().lower())
                    RecipeIngredient.objects.create(recipe=recipe, ingredient=ing, quantity=quantity.strip())

            messages.success(request, f'Recipe "{title}" created successfully!')
            return redirect('recipe_detail', recipe_id=recipe.id)
        except Exception as e:
            messages.error(request, f'Error creating recipe: {str(e)}')

    categories = Category.objects.all()
    return render(request, 'recipes/recipe_create.html', {'categories': categories})


@login_required
@require_http_methods(["GET","POST"])
def recipe_update(request, recipe_id):
    recipe = get_object_or_404(Recipe, id=recipe_id)
    if recipe.author != request.user:
        return HttpResponseForbidden("You are not allowed to edit this recipe.")

    if request.method == 'POST':
        # update fields with basic validation
        recipe.title = request.POST.get('title', recipe.title)
        recipe.description = request.POST.get('description', recipe.description)
        recipe.instructions = request.POST.get('instructions', recipe.instructions)
        try:
            recipe.prep_time = int(request.POST.get('prep_time') or recipe.prep_time)
            recipe.cook_time = int(request.POST.get('cook_time') or recipe.cook_time)
            recipe.servings = int(request.POST.get('servings') or recipe.servings)
        except ValueError:
            pass
        recipe.difficulty = request.POST.get('difficulty', recipe.difficulty)
        cat = request.POST.get('category')
        if cat:
            try:
                recipe.category = Category.objects.get(id=int(cat))
            except (Category.DoesNotExist, ValueError):
                pass
        recipe.save()
        messages.success(request, "Recipe updated successfully.")
        return redirect('recipe_detail', recipe_id=recipe.id)

    categories = Category.objects.all()
    return render(request, 'recipes/recipe_update.html', {'recipe': recipe, 'categories': categories})


@login_required
@require_http_methods(["POST"])
def recipe_delete(request, recipe_id):
    recipe = get_object_or_404(Recipe, id=recipe_id)
    if recipe.author != request.user:
        return HttpResponseForbidden("You are not allowed to delete this recipe.")
    recipe.delete()
    messages.success(request, "Recipe deleted.")
    return redirect('recipe_dashboard')


@login_required
def my_recipes(request):
    qs = Recipe.objects.filter(author=request.user).order_by('-created_at')
    paginator = Paginator(qs, 10)
    page_number = request.GET.get('page', 1)
    try:
        page_obj = paginator.page(page_number)
    except PageNotAnInteger:
        page_obj = paginator.page(1)
    except EmptyPage:
        page_obj = paginator.page(paginator.num_pages)
    return render(request, 'recipes/my_recipes.html', {'page_obj': page_obj})

# ---------------------------
# API viewsets (DRF)
# ---------------------------

class UserViewSet(viewsets.ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.action == 'create':
            permission_classes = [permissions.AllowAny]
        elif self.action in ['update','partial_update','destroy']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAuthenticatedOrReadOnly]
        return [p() for p in permission_classes]

    def get_queryset(self):
        if self.action in ['update','partial_update','destroy']:
            return User.objects.filter(id=self.request.user.id)
        return User.objects.all()

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def me(self, request):
        serializer = self.get_serializer(request.user)
        return Response(serializer.data)


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name','description']

    @action(detail=True, methods=['get'])
    def recipes(self, request, pk=None):
        category = self.get_object()
        recipes = category.recipes.all()
        serializer = RecipeListSerializer(recipes, many=True)
        return Response(serializer.data)


class IngredientViewSet(viewsets.ModelViewSet):
    queryset = Ingredient.objects.all()
    serializer_class = IngredientSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [filters.SearchFilter]
    search_fields = ['name']

    @action(detail=True, methods=['get'])
    def recipes(self, request, pk=None):
        ingredient = self.get_object()
        recipes = Recipe.objects.filter(ingredients=ingredient)
        serializer = RecipeListSerializer(recipes, many=True)
        return Response(serializer.data)


class RecipeViewSet(viewsets.ModelViewSet):
    queryset = Recipe.objects.all()
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category','difficulty','author']
    search_fields = ['title','description','instructions','ingredients__name']
    ordering_fields = ['created_at','prep_time','cook_time','servings']
    ordering = ['-created_at']

    def get_serializer_class(self):
        if self.action == 'list':
            return RecipeListSerializer
        elif self.action in ['create','update','partial_update']:
            return RecipeCreateUpdateSerializer
        return RecipeSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    def get_permissions(self):
        if self.action in ['update','partial_update','destroy']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAuthenticatedOrReadOnly]
        return [p() for p in permission_classes]

    def get_queryset(self):
        queryset = Recipe.objects.all()
        category_name = self.request.query_params.get('category_name', None)
        if category_name:
            queryset = queryset.filter(category__name__icontains=category_name)

        ingredient_name = self.request.query_params.get('ingredient', None)
        if ingredient_name:
            queryset = queryset.filter(ingredients__name__icontains=ingredient_name)

        max_cook_time = self.request.query_params.get('max_cook_time', None)
        if max_cook_time:
            try:
                queryset = queryset.filter(cook_time__lte=int(max_cook_time))
            except ValueError:
                pass

        return queryset.distinct()

    @action(detail=False, methods=['get'])
    def by_category(self, request):
        category_id = request.query_params.get('category_id')
        if not category_id:
            return Response({'error':'category_id parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            recipes = Recipe.objects.filter(category_id=category_id)
            serializer = RecipeListSerializer(recipes, many=True)
            return Response(serializer.data)
        except ValueError:
            return Response({'error':'Invalid category_id'}, status=status.HTTP_400_BAD_REQUEST)

    @action(detail=False, methods=['get'])
    def by_ingredient(self, request):
        ingredient_name = request.query_params.get('ingredient')
        if not ingredient_name:
            return Response({'error':'ingredient parameter is required'}, status=status.HTTP_400_BAD_REQUEST)
        recipes = Recipe.objects.filter(ingredients__name__icontains=ingredient_name)
        serializer = RecipeListSerializer(recipes, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_recipes(self, request):
        recipes = Recipe.objects.filter(author=request.user)
        serializer = RecipeListSerializer(recipes, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def favorite(self, request, pk=None):
        recipe = self.get_object()
        profile, created = UserProfile.objects.get_or_create(user=request.user)
        if recipe in profile.favorite_recipes.all():
            return Response({'message':'Recipe is already in favorites'}, status=status.HTTP_400_BAD_REQUEST)
        profile.favorite_recipes.add(recipe)
        return Response({'message':'Recipe added to favorites'})

    @action(detail=True, methods=['delete'], permission_classes=[permissions.IsAuthenticated])
    def unfavorite(self, request, pk=None):
        recipe = self.get_object()
        try:
            profile = UserProfile.objects.get(user=request.user)
            profile.favorite_recipes.remove(recipe)
            return Response({'message':'Recipe removed from favorites'})
        except UserProfile.DoesNotExist:
            return Response({'message':'Recipe was not in favorites'}, status=status.HTTP_400_BAD_REQUEST)
