from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import authenticate
from rest_framework.decorators import (
    api_view,
    permission_classes,
    authentication_classes
)
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.authentication import TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework import status


@api_view(['POST'])
@permission_classes([AllowAny])
def mobile_login(request):

    username = request.data.get('username')
    password = request.data.get('password')

    if not username or not password:
        return Response(
            {
                'success': False,
                'error': 'Username and password required'
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    user = authenticate(
        request,
        username=username,
        password=password
    )

    if user is None:
        return Response(
            {
                'success': False,
                'error': 'Invalid username or password'
            },
            status=status.HTTP_401_UNAUTHORIZED
        )

    token, created = Token.objects.get_or_create(user=user)

    return Response({
        'success': True,
        'token': token.key,
        'username': user.username
    })


@api_view(['GET'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_me(request):

    return Response({
        'success': True,
        'username': request.user.username
    })


@api_view(['POST'])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def mobile_logout(request):

    request.auth.delete()

    return Response({
        'success': True,
        'message': 'Logged out'
    })
@api_view(['POST'])
@permission_classes([AllowAny])
def mobile_register(request):

    form = UserCreationForm(data=request.data)

    if not form.is_valid():
        errors = {
            field: messages
            for field, messages in form.errors.items()
        }

        return Response({
            'success': False,
            'errors': errors
        }, status=status.HTTP_400_BAD_REQUEST)

    user = form.save()

    token, created = Token.objects.get_or_create(user=user)

    return Response({
        'success': True,
        'message': 'Account created successfully',
        'token': token.key,
        'username': user.username
    }, status=status.HTTP_201_CREATED)