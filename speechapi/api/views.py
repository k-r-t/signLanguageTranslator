from django.shortcuts import render

from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login, logout
from .serializers import UserSerializer
from rest_framework.parsers import MultiPartParser
from .models import SpeechConversion, TextMapping
from .serializers import SpeechConversionSerializer, TextMappingSerializer
import speech_recognition as sr
import os
from django.conf import settings

class RegisterView(generics.CreateAPIView):
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

class LoginView(generics.GenericAPIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password')
        user = authenticate(username=username, password=password)
        
        if user:
            token, created = Token.objects.get_or_create(user=user)
            login(request, user)
            return Response({
                'token': token.key,
                'user_id': user.pk,
                'username': user.username
            })
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(generics.GenericAPIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        request.user.auth_token.delete()
        logout(request)
        return Response(status=status.HTTP_200_OK)

class SpeechToTextView(generics.CreateAPIView):
    serializer_class = SpeechConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser]

    def perform_create(self, serializer):
        instance = serializer.save(user=self.request.user)
        
        # Process the audio file
        recognizer = sr.Recognizer()
        audio_file = instance.audio_file.path
        
        with sr.AudioFile(audio_file) as source:
            audio_data = recognizer.record(source)
            try:
                text = recognizer.recognize_google(audio_data)
                instance.text_content = text
                instance.save()
            except Exception as e:
                instance.delete()
                raise serializer.ValidationError(f"Speech recognition failed: {str(e)}")

class SpeechConversionListView(generics.ListAPIView):
    serializer_class = SpeechConversionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return SpeechConversion.objects.filter(user=self.request.user)

class TextMappingView(generics.ListCreateAPIView):
    serializer_class = TextMappingSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return TextMapping.objects.filter(user=self.request.user)
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
