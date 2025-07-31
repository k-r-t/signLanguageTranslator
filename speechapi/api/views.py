from django.shortcuts import render
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, login, logout
from .serializers import UserSerializer
from rest_framework.parsers import MultiPartParser, FormParser
from .models import SpeechConversion, TextMapping
from .serializers import SpeechConversionSerializer, TextMappingSerializer
import speech_recognition as sr
import os
from django.conf import settings
from rest_framework.decorators import api_view, parser_classes
from .utils import load_model, predict_with_model, preprocess_image


from ultralytics import YOLO
import torch
import numpy as np
from PIL import Image
from pathlib import Path
import subprocess
from rest_framework.decorators import api_view
from rest_framework.response import Response

MODEL_PATH = "api/model/best.pt"

model = YOLO(MODEL_PATH)
model.eval()

@api_view(['POST'])
@parser_classes([MultiPartParser])
def predict(request):
    try:
        # Get uploaded file
        image_file = request.FILES['input']
        
        # Preprocess
        image = Image.open(image_file).convert("RGB")
        image_np = np.array(image)
        
        # Predict
        with torch.no_grad():
            results = model(image_np)
            pred = results[0].names[results[0].probs.top1]
            
        return Response({'prediction': pred})
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)
    
@api_view(['POST'])
def run_nsl(request):
    try:
        subprocess.Popen(['python', './api/NslTranslator/main.py']) 
        return Response({'status': 'NSL started successfully'})
    except Exception as e:
        return Response({'error': str(e)}, status=500)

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

