from django.urls import path, include
from django.contrib import admin
from .views import mobile_decks
from .views import mobile_game
from .views import mobile_stats



from s7app import mobile_auth

from . import views
from s7app.views import tournament_match_views, tournament_views
from s7app.views import season_views
urlpatterns = [
    # ── Auth ──────────────────────────────────────────────
    path('', views.landing, name='landing'),
    path('landing/', views.landing, name='landing'),
    path('how/', views.how_to_play, name='how_to_play'),
    path('register/', views.register, name='register'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('health/', views.health, name='health'),


    # ── Mobile API ────────────────────────────────────────

    path(
        'api/mobile/login/',
        mobile_auth.mobile_login
    ),
    path(
        'api/mobile/me/',
        mobile_auth.mobile_me
    ),
    path(
        'api/mobile/logout/',
        mobile_auth.mobile_logout
    ),
    path('api/mobile/register/', mobile_auth.mobile_register),

    path('api/mobile/decks/', mobile_decks.mobile_decks, name='mobile_decks'),
    path('api/mobile/decks/<int:deck_id>/activate/',
         mobile_decks.mobile_set_active_deck, name='mobile_set_active_deck'),

    path('api/mobile/rooms/create/', mobile_game.mobile_create_room),
    path('api/mobile/rooms/join/', mobile_game.mobile_join_room),
    path('api/mobile/rooms/<str:code>/state/', mobile_game.mobile_room_state),
    path('api/mobile/rooms/<str:code>/action/', mobile_game.mobile_room_action),
    path('api/mobile/teams/', mobile_decks.mobile_teams),
    path('api/mobile/decks/create/', mobile_decks.mobile_create_deck),
    path('api/mobile/decks/<int:deck_id>/', mobile_decks.mobile_deck_detail),
    path('api/mobile/decks/<int:deck_id>/edit/', mobile_decks.mobile_deck_edit),
    path('api/mobile/profile/', mobile_stats.mobile_profile),
    path('api/mobile/leaderboard/', mobile_stats.mobile_leaderboard),

    # ── Multiplayer lobby ─────────────────────────────────
    path('lobby/',                         views.lobby,        name='lobby'),
    path('room/create/',             views.create_room,  name='create_room'),
    path('room/join/',views.join_room,name='join_room'),
    path('room/<str:code>/waiting/', views.waiting_room, name='waiting_room'),
 
    # ── Toss ──────────────────────────────────────────────
    path('room/<str:code>/toss/',        views.mp_toss,        name='mp_toss'),
    path('room/<str:code>/toss/result/', views.mp_toss_result, name='mp_toss_result'),
 
    # ── Match ─────────────────────────────────────────────
    path('room/<str:code>/game/',   views.mp_game,   name='mp_game'),
    path('room/<str:code>/result/', views.mp_result, name='mp_result'),

path('decks/',                      views.my_decks,       name='my_decks'),
path('decks/create/',               views.create_deck,    name='create_deck'),
path('decks/<int:deck_id>/build/',  views.build_deck,     name='build_deck'),
path('decks/<int:deck_id>/swap/',   views.swap_card,      name='swap_card'),
path('decks/<int:deck_id>/activate/', views.set_active_deck, name='set_active_deck'),
path('room/<str:code>/exit/', views.exit_match, name='exit_match'),
path('watch/', views.watch_matches, name='watch_matches'),
path('watch/<str:code>/', views.watch_match_detail, name='watch_match_detail'),
path('profile/', views.profile, name='profile'),
path("leaderboard/", views.leaderboard, name="leaderboard"),
path('tournaments/', tournament_views.tournament_hub, name='tournament_hub'),
path('base/', tournament_views.base, name='tournament_base'),
    path('tournaments/create/', tournament_views.create_tournament, name='create_tournament'),
    path('tournaments/<int:tournament_id>/', tournament_views.tournament_detail, name='tournament_detail'),
    path('tournaments/<int:tournament_id>/join/', tournament_views.join_tournament, name='join_tournament'),
    path('tournaments/<int:tournament_id>/seed/', tournament_views.set_seeds, name='set_seeds'),
    path('tournaments/<int:tournament_id>/start/', tournament_views.start_tournament, name='start_tournament'),
     path('seasons/', season_views.season_list, name='season_list'),
    path('seasons/create/', season_views.create_season, name='create_season'),
    path('tournaments/<int:tournament_id>/fixtures/create/',
         tournament_match_views.create_fixture, name='create_fixture'),
    path('tournaments/matches/<int:match_id>/join/',
         tournament_match_views.join_tournament_match, name='join_tournament_match'),
]
