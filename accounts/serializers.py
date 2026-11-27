from .models import UserProfile
from rest_framework import serializers

from cources.serializers import CourceSerializer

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


class ProfileSerializer(serializers.ModelSerializer):
    created_courses = CourceSerializer(many=True, read_only=True)
    purchased_courses = CourceSerializer(many=True, read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'email', 'bio', 'balance', 'created_courses', 'purchased_courses']
        read_only_fields = ['id', 'balance']

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=validated_data.keys())
        return instance
