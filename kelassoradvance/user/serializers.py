from rest_framework.serializers import ModelSerializer, CharField, IntegerField
from user.models import BasketItem, TeacherProfile, StudentProfile, User
from rest_framework import serializers

class BasketItemSerializer(ModelSerializer):
    product_title = CharField(source="product.title", read_only=True)
    product_price = IntegerField(source="product.price", read_only=True)

    class Meta:
        model = BasketItem
        fields = ["id", "product", "product_title", "product_price", "quantity"]


class TeacherProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = TeacherProfile
        fields = ["id", "full_name", "expertise", "linkedin", "github"]

    def get_full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"