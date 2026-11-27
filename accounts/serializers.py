from .models import UserProfile
from rest_framework import serializers

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True,style={"input_type":"password"})
    password2 = serializers.CharField(write_only=True,style={"input_type":"password"})

    class Meta:
        model = UserProfile
        fields = ['id','username','email','password','password2']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError('Пароли не совпадають!')
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user_profile = UserProfile.objects.create_user(**validated_data)
        return user_profile
    