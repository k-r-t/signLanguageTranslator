from rest_framework import serializers
from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from .models import SpeechConversion, TextMapping

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'password')
        extra_kwargs = {'password': {'write_only': True, 'required': True}}

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        Token.objects.create(user=user)
        return user
    
class SpeechConversionSerializer(serializers.ModelSerializer):
    class Meta:
        model = SpeechConversion
        fields = ('id', 'audio_file', 'text_content', 'created_at')
        read_only_fields = ('text_content', 'created_at')

class TextMappingSerializer(serializers.ModelSerializer):
    class Meta:
        model = TextMapping
        fields = ('id', 'original_text', 'mapped_text', 'created_at')