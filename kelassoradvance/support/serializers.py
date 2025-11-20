from rest_framework import serializers
from .models import Ticket, TicketMessage, TicketFeedback
from user.models import BasketItem
from product.models import Course

class TicketMessageSerializer(serializers.ModelSerializer):
    sender = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = TicketMessage
        fields = ['id', 'sender', 'body', 'is_seen', 'created_at']
        read_only_fields = ['id', 'sender', 'created_at', 'is_seen']


class TicketSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    messages = TicketMessageSerializer(many=True, read_only=True)

    course = serializers.PrimaryKeyRelatedField(
    queryset=Course.objects.all(),
    required=False,
    allow_null=True,
    error_messages={
        "does_not_exist": "no coourses found",
        "incorrect_type": "musst be intiger"
    })

    class Meta:
        model = Ticket
        fields = [
            'id', 'user', 'subject', 'department',
            'course', 'is_active', 'status', 'created_at', 'messages'
        ]
        read_only_fields = ['id', 'user', 'status', 'created_at']

    def validate_course(self, course):
        if not course:
            return None

        user = self.context['request'].user

        purchased = BasketItem.objects.filter(
            basket__owner=user,
            basket__is_paid=True,
            product=course
        ).exists()

        if not purchased:
            raise serializers.ValidationError("you dont buy this course ")

        return course

    def create(self, validated_data):
        request = self.context.get('request')
        validated_data.pop('user', None)

        body = request.data.get('body')

        ticket = Ticket.objects.create(user=request.user, **validated_data)

        if body:
            TicketMessage.objects.create(ticket=ticket, sender=request.user, body=body)

        return ticket


# ---------- TicketFeedback ----------
class TicketFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = TicketFeedback
        fields = ['id', 'ticket', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'created_at']

    def validate(self, data):
        ticket = data.get('ticket')
        user = self.context['request'].user

        if ticket.user != user:
            raise serializers.ValidationError("you cant send your feedback")

        if ticket.status != 'closed':
            raise serializers.ValidationError("feedback only can send when ticket is closed")

        if hasattr(ticket, 'feedback'):
            raise serializers.ValidationError("you have already send your feedback")

        return data
