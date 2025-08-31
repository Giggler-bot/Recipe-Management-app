from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.contrib.auth.decorators import login_required

def register(request):

    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        username = request.POST.get('username')
        password = request.POST.get('password')
        confirm_password = request.POST.get('confirm_password')

        user_data_has_error = False

        if not first_name or not last_name or not email or not username or not password or not confirm_password:
            messages.error(request, "All fields are required")
            user_data_has_error = True

        if User.objects.filter(username=username).exists():
           messages.error(request, "Username already exists")
           user_data_has_error = True

        if User.objects.filter(email=email).exists():
              messages.error(request, "Email already exists")
              user_data_has_error = True

        if len(password) < 6:
            messages.error(request, "Password must be at least 6 characters long")
            user_data_has_error = True
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match")
            user_data_has_error = True

        if user_data_has_error:
            return redirect('register')
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name
        )
        user.save()

        messages.success(request, "Registration successful. Have fun creating a recipe!")
        return redirect('login')

    return render(request, 'Authentication/register.html')

def login_user(request):
    if request.user.is_authenticated:
        return redirect('recipe_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')

        if not username or not password:
            messages.error(request, "All fields are required")
            return redirect('login')

        user = authenticate(request, username=username, password=password)
            
        if user is not None:
            login(request, user)
            return redirect('home')
        else:
            messages.error(request, "Invalid username or password")

    return render(request, 'Authentication/login.html')

@login_required
def home(request):
    return redirect('recipe_dashboard')

def logout_user(request):
    logout(request)
    return redirect('login')
