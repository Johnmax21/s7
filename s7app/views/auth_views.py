"""
s7app/views/auth_views.py — Registration, login, logout, landing page.
"""
from django.core.cache import cache
from django.http import JsonResponse
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import (
    login as auth_login,
    logout as auth_logout,
    authenticate,
)
from django.shortcuts import render, redirect
from django.contrib import messages


def register(request):
    if request.user.is_authenticated:
        return redirect('my_decks')

    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect('my_decks')
    else:
        form = UserCreationForm()

    return render(request, 'register.html', {'form': form})


def login(request):
    if request.user.is_authenticated:
        return redirect('my_decks')

    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            auth_login(request, user)
            return redirect(request.POST.get('next') or 'my_decks')
        else:
            messages.error(request, 'Invalid username or password.')

    return render(request, 'login.html')


def logout_view(request):
    auth_logout(request)
    return redirect('landing')


def landing(request):
    return render(request, 'landing.html')

def how_to_play(request):
    return render(request, 'how_to_play.html')


import os
import redis
from django.http import JsonResponse

def health(request):
    raw = os.getenv('REDIS_URL', '')
    # Safe-to-show description of the value (password masked)
    info = {
        'is_set': bool(raw),
        'starts_with': raw[:9],
        'has_spaces_or_quotes': any(c in raw for c in ' "\'\n'),
        'scheme_count': raw.count('://'),
        'host_part': raw.split('@')[-1] if '@' in raw else '(no @ found)',
    }
    try:
        r = redis.from_url(raw.strip().strip('"\''), socket_connect_timeout=5)
        r.set('health_ping', 1, ex=60)
        info['ok'] = r.get('health_ping') == b'1'
    except Exception as e:
        info['ok'] = False
        info['error'] = f'{type(e).__name__}: {e}'
    return JsonResponse(info)
