from .models import UserProfile
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from cources.serializers import CourceSerializer

class RegisterSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True,style={"input_type":"password"})
    password2 = serializers.CharField(write_only=True,style={"input_type":"password"})

    class Meta:
        model = UserProfile
        fields = ['id','username','email','password','password2']

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError('Пароли не совпадають!')
        try:
            validate_password(attrs['password'], UserProfile(username=attrs['username'], email=attrs['email']))
        except DjangoValidationError as error:
            raise serializers.ValidationError({'password': error.messages}) from error
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        user_profile = UserProfile.objects.create_user(is_active=False, **validated_data)
        return user_profile


class ProfileSerializer(serializers.ModelSerializer):
    created_courses = CourceSerializer(many=True, read_only=True)
    purchased_courses = CourceSerializer(many=True, read_only=True)

    class Meta:
        model = UserProfile
        fields = ['id', 'username', 'email', 'bio', 'balance', 'created_courses', 'purchased_courses']
        read_only_fields = ['id', 'balance', 'email']

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=validated_data.keys())
        return instance


class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class NewPasswordSerializer(serializers.Serializer):
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_new_password(self, value):
        try:
            validate_password(value, self.context['user'])
        except DjangoValidationError as error:
            raise serializers.ValidationError(error.messages) from error
        return value


class ChangePasswordSerializer(NewPasswordSerializer):
    old_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_old_password(self, value):
        if not self.context['user'].check_password(value):
            raise serializers.ValidationError('Неверный текущий пароль.')
        return value
