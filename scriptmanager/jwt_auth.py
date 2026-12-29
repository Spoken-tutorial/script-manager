"""Login tokens for the script editor. Replaces the abandoned djangorestframework-jwt; the token has the same content."""
from datetime import datetime, timezone

import jwt
from django.conf import settings
from django.contrib.auth import authenticate
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView


def create_token(user):
    payload = {
        'user_id': user.pk,
        'username': user.get_username(),
        'exp': datetime.now(timezone.utc) + settings.JWT_EXPIRATION_DELTA,
        'email': user.email,
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate(self, attrs):
        user = authenticate(self.context.get('request'), **attrs)
        if user is None:
            raise serializers.ValidationError('Unable to log in with provided credentials.')
        attrs['user'] = user
        return attrs


class ObtainToken(APIView):
    authentication_classes = []
    permission_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        return Response({'token': create_token(serializer.validated_data['user'])})
