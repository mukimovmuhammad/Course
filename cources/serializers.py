from .models import Courses
from rest_framework import serializers

class CourceSerializer(serializers.ModelSerializer):
    price = serializers.IntegerField(source='ptice', min_value=0)

    class Meta:
        model = Courses
        fields = ['id', 'name', 'price', 'is_active', 'is_rejected', 'author', 'created_at']
        read_only_fields = ['id', 'is_active', 'is_rejected', 'author', 'created_at']

    def update(self, instance, validated_data):
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save(update_fields=validated_data.keys())
        return instance


class ModerateCourceSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(required=True)

    class Meta:
        model = Courses
        fields = ['is_active', 'is_rejected']
        read_only_fields = ['is_rejected']

    def update(self, instance, validated_data):
        instance.is_active = validated_data['is_active']
        instance.is_rejected = not instance.is_active
        instance.save(update_fields=['is_active', 'is_rejected'])
        return instance


class PurchaseCourceSerializer(serializers.Serializer):
    balance = serializers.IntegerField()
