from rest_framework import  permissions
from rest_framework.generics import ListCreateAPIView, CreateAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from .models import Ticket, TicketMessage, TicketFeedback
from .serializers import TicketSerializer, TicketMessageSerializer, TicketFeedbackSerializer
from user.models import BasketItem
from notification.models import Notification
from user.models import User



# ----------------- TICKET LIST & CREATE -----------------
class TicketListCreateAPIView(ListCreateAPIView):
    """
    User: List own tickets / Create new ticket
    Admin: List all tickets
    """
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        user = self.request.user

        # Admin sees all tickets
        if user.is_staff:
            return Ticket.objects.all().order_by('-created_at')

        # Normal users only see their own
        return Ticket.objects.filter(user=user).order_by('-created_at')

    def perform_create(self, serializer):
        """
        Create ticket and send notification to user.
        """
        ticket = serializer.save(user=self.request.user)

        Notification.send(
            user=self.request.user,
            title="Ticket created successfully",
            message=f"Your ticket '{ticket.subject}' has been submitted.",
            notif_type="support",
            link=f"user/dashboard/tickets/{ticket.id}/"
        )

    def get_serializer_context(self):
        """
        Pass request to serializer for validation.
        """
        context = super().get_serializer_context()
        context["request"] = self.request
        return context


# ----------------- TICKET MESSAGES (LIST & CREATE) -----------------
class TicketMessageListCreateAPIView(APIView):
    """
    GET: Retrieve all messages of a ticket
    POST: Send new message (user or admin)
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)

        # Only owner or admin can view messages
        if not (request.user.is_staff or ticket.user == request.user):
            return Response({'error': 'Access denied'})

        messages = ticket.messages.all()
        serializer = TicketMessageSerializer(messages, many=True)
        return Response(serializer.data)

    def post(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)

        # Permission: Only owner or admin
        if not (request.user.is_staff or ticket.user == request.user):
            return Response({'error': 'Access denied'})

        # Ticket closed → no more messages allowed
        if ticket.status == 'closed':
            return Response({'error': 'Ticket is closed'})

        body = request.data.get('body')
        if not body:
            return Response({'error': 'Message body required'})

        # Create message
        message = TicketMessage.objects.create(
            ticket=ticket,
            sender=request.user,
            body=body
        )

        # If admin replies → status becomes answered
        # If user replies → status becomes open
        ticket.status = 'answered' if request.user.is_staff else 'open'
        ticket.save(update_fields=['status', 'updated_at'])

        # Send notifications
        if request.user.is_staff:
            # Notify user
            Notification.send(
                user=ticket.user,
                title="New reply from support team",
                message=f"Your ticket '{ticket.subject}' has a new response.",
                notif_type="support",
                link=f"user/dashboard/tickets/{ticket.id}/"
            )
        else:
            # Notify all admins
            for admin in User.objects.filter(is_staff=True):
                Notification.send(
                    user=admin,
                    title="New message from user",
                    message=f"New message in ticket '{ticket.subject}' from {request.user.username}.",
                    notif_type="support",
                    link=f"/admin/support/ticket/{ticket.id}/"
                )

        serializer = TicketMessageSerializer(message)
        return Response(serializer.data)


# ----------------- EDIT TICKET MESSAGE -----------------
class TicketMessageEditAPIView(APIView):
    """
    Allow sender (or admin) to edit a ticket message.
    """
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        message = get_object_or_404(TicketMessage, pk=pk)

        # Only sender or admin can edit
        if message.sender != request.user and not request.user.is_staff:
            return Response({'error': 'You cannot edit this message'})

        new_body = request.data.get('body')
        if not new_body:
            return Response({'error': 'New message body required'})

        # Update message
        message.body = new_body
        message.save(update_fields=['body'])

        serializer = TicketMessageSerializer(message)
        return Response(serializer.data)


# ----------------- CLOSE TICKET -----------------
class TicketCloseAPIView(APIView):
    """
    Close the ticket (either user or admin).
    """
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        ticket = get_object_or_404(Ticket, pk=pk)

        # Only owner or staff can close ticket
        if not (request.user.is_staff or ticket.user == request.user):
            return Response({'error': 'Access denied'})

        ticket.status = 'closed'
        ticket.is_active = False
        ticket.save(update_fields=['status', 'is_active', 'updated_at'])

        return Response({'message': 'Ticket closed successfully'})


# ----------------- LIST PURCHASED COURSES -----------------
class PurchasedCoursesAPIView(APIView):
    """
    Return list of purchased courses for the current user.
    """
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        purchased_items = BasketItem.objects.filter(
            basket__owner=request.user,
            basket__is_paid=True
        ).select_related("product")

        courses = [
            {
                "id": item.product.id,
                "title": item.product.title,
                "slug": item.product.slug,
            }
            for item in purchased_items
        ]

        if not courses:
            return Response({
                "message": "you dont have any course",
                "purchased_courses": []
            })

        return Response({
            "message": "list of your course : ",
            "purchased_courses": courses
        })


# ----------------- TICKET FEEDBACK CREATE -----------------
class TicketFeedbackCreateAPIView(CreateAPIView):
    """
    Create feedback for a closed ticket.
    Only one feedback per ticket.
    """
    queryset = TicketFeedback.objects.all()
    serializer_class = TicketFeedbackSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
