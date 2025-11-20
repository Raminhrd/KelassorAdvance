import random, datetime
from django.utils import timezone
from django.core.cache import cache
from rest_framework.generics import CreateAPIView, DestroyAPIView, ListAPIView
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import ValidationError
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
from user.models import Basket, BasketItem, GroupParticipant, DiscountCode
from user.serializers import BasketItemSerializer
from product.models import Course, Enrollment
from support.models import Ticket, TicketMessage, TicketFeedback
from notification.models import Notification
from notification.serializers import NotificationSerializer



# ----------------- DASHBOARD -----------------
class UserDashboardAPIView(APIView):
    """
    Return basic user profile info + simple dashboard statistics.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Basic profile information
        profile = {
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
        }

        # Count purchased courses and created tickets
        total_courses = BasketItem.objects.filter(
            basket__owner=user,
            basket__is_paid=True
        ).count()

        total_tickets = Ticket.objects.filter(user=user).count()

        # Dashboard structure (can be used by frontend to build menu)
        return Response({
            "profile": profile,
            "stats": {
                "total_courses": total_courses,
                "total_tickets": total_tickets,
            },
            "menu": [
                {"name": "my courses", "endpoint": "/user/dashboard/courses/"},
                {"name": "my tickets", "endpoint": "/user/dashboard/tickets/"},
                {"name": "my trancistions", "endpoint": "/user/dashboard/payments/"},
                {"name": "my feedbakcs", "endpoint": "/user/dashboard/feedbacks/"},
                {"name": "notifications", "endpoint": "/user/dashboard/notifications/"},
            ]
        })


# ----------------- USER COURSES -----------------
class UserCoursesAPIView(APIView):
    """
    Return all courses that user has access to via Enrollment model,
    including access status and remaining days.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Fetch all enrollments for current user
        enrollments = Enrollment.objects.filter(user=user).select_related("course")

        data = []
        for en in enrollments:
            course = en.course
            msg = ""
            now = timezone.now()

            # ----- ONLINE COURSES -----
            if not course.is_recorded:
                # Course not started yet
                if course.start_date and course.start_date > now.date():
                    msg = f"The course will start on {course.start_date}."
                # Course already started -> enrollment closed
                elif course.start_date and course.start_date <= now.date():
                    msg = "Enrollment for this course is closed."

                # Check access expiration (if defined)
                if en.expire_at:
                    if en.is_expired():
                        msg = "Your access to this course has expired."
                    else:
                        days_left = en.remaining_days()
                        if days_left <= 3:
                            msg = (
                                f"Your access will expire soon. "
                                f"Only {days_left} days remaining."
                            )
                        else:
                            msg = "Your access is active."

            # ----- RECORDED COURSES -----
            else:
                # Recorded with time-limited access
                if en.expire_at:
                    if en.is_expired():
                        msg = "Your access to this course has expired."
                    else:
                        days_left = en.remaining_days()
                        if days_left <= 3:
                            msg = (
                                f"Your access will expire soon. "
                                f"Only {days_left} days remaining."
                            )
                        else:
                            msg = "Your access is active."
                # Lifetime access (no expire_at)
                else:
                    msg = "You have lifetime access to this course."

            data.append({
                "id": course.id,
                "title": course.title,
                "slug": course.slug,
                "image": course.image.url if course.image else None,
                "is_recorded": course.is_recorded,
                "is_online": course.is_online,
                "expire_at": en.expire_at,
                "remaining_days": en.remaining_days(),
                "is_expired": en.is_expired(),
                "status_message": msg,
            })

        return Response({"courses": data})


# ----------------- USER TICKETS -----------------
class UserTicketsAPIView(APIView):
    """
    Return all support tickets created by the current user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        # Latest tickets first
        tickets = Ticket.objects.filter(user=user).order_by('-created_at')

        data = []
        for t in tickets:
            last_msg = t.messages.last()
            data.append({
                "id": t.id,
                "subject": t.subject,
                "department": t.department,
                "status": t.status,
                "course": t.course.title if t.course else None,
                "last_message": last_msg.body if last_msg else None,
            })

        return Response({"tickets": data})


# ----------------- USER PAYMENTS -----------------
class UserPaymentsAPIView(APIView):
    """
    Return all successful payments (paid baskets) for the user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        payments = Basket.objects.filter(
            owner=user,
            is_paid=True
        ).order_by('-created_at')

        data = [
            {
                "id": b.id,
                "final_price": b.final_price,
                "discount": b.discount,
                "created_at": b.created_at,
            }
            for b in payments
        ]
        return Response({"payments": data})


# ----------------- USER FEEDBACKS -----------------
class UserFeedbacksAPIView(APIView):
    """
    Return all ticket feedbacks submitted by the user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        feedbacks = TicketFeedback.objects.filter(user=user)
        data = [
            {
                "ticket_id": f.ticket.id,
                "subject": f.ticket.subject,
                "rating": f.rating,
                "comment": f.comment,
            }
            for f in feedbacks
        ]

        return Response({"feedbacks": data})


# ----------------- USER NOTIFICATIONS -----------------
class UserNotificationsAPIView(APIView):
    """
    Return list of notifications for current user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifications = Notification.objects.filter(
            user=request.user
        ).order_by('-created_at')

        serializer = NotificationSerializer(notifications, many=True)
        return Response({"notifications": serializer.data})


# ----------------- BASKET HELPER -----------------
def _update_basket_price(basket):
    """
    Recalculate basket price fields based on items + delivery + discount.
    """
    discount = 0
    items = BasketItem.objects.filter(basket=basket)

    # Sum of product price * quantity
    basket.total_price = sum(item.quantity * item.product.price for item in items)

    # final_price = products total + delivery - (existing discount + extra discount)
    basket.final_price = (
        basket.total_price +
        basket.delivery_price -
        (basket.discount + discount)
    )
    basket.save()


# ----------------- BASKET ITEM: ADD (VERSION 1) -----------------
class AddProductToBasketItem(CreateAPIView):
    """
    Add a course to user's basket (with group participants by phone/name).
    Version based on request.data.getlist() usage.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = BasketItemSerializer

    def perform_create(self, serializer):
        user = self.request.user

        # Get or create the active (unpaid) basket
        basket, _ = Basket.objects.get_or_create(owner=user, is_paid=False)
        product = serializer.validated_data["product"]

        quantity = int(self.request.data.get("quantity", 1))

        # Group participants (except the buyer themself)
        names = self.request.data.getlist("names")
        phones = self.request.data.getlist("phones")

        # Validate provided group participant info
        if quantity > 1 and (len(names) < quantity - 1 or len(phones) < quantity - 1):
            raise ValidationError(
                f"You selected {quantity} participants, but only provided "
                f"{len(names)} names or {len(phones)} phones."
            )

        # Prevent purchasing the same course again by the same user
        paid_baskets = Basket.objects.filter(owner=user, is_paid=True)
        for paid_basket in paid_baskets:
            if BasketItem.objects.filter(
                basket=paid_basket,
                product=product
            ).exists():
                raise ValidationError("You have already purchased this course.")

        # Prevent group participants from buying the same course again by phone
        for phone in phones:
            previous = GroupParticipant.objects.filter(
                phone_number=phone,
                basket_item__product=product,
                basket_item__basket__is_paid=True
            )
            if previous.exists():
                raise ValidationError(
                    f"The phone number {phone} has already purchased this course."
                )

        # Prevent duplicate item in current basket
        if BasketItem.objects.filter(basket=basket, product=product).exists():
            raise ValidationError("This course is already in your basket.")

        # Create BasketItem
        basket_item = serializer.save(basket=basket, quantity=quantity)

        # Create group participants
        for name, phone in zip(names, phones):
            GroupParticipant.objects.create(
                basket_item=basket_item,
                name=name,
                phone_number=phone
            )

        # Recalculate basket prices
        _update_basket_price(basket)


# ----------------- BASKET ITEM LIST + APPLY COUPON -----------------
class BasketItemList(APIView):
    """
    GET: return current basket items + prices
    POST: apply/remove discount code on basket
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        """
        Return basket items and pricing summary for current user.
        """
        user = request.user

        # Get or create active basket
        basket, _ = Basket.objects.get_or_create(owner=user, is_paid=False)
        items = BasketItem.objects.filter(basket=basket)

        serializer = BasketItemSerializer(items, many=True)

        return Response({
            "items": serializer.data,
            "total_price": basket.total_products_price,
            "discount": basket.discount,
            "final_price": basket.calculated_final_price,
            "discount_code": basket.discount_code.code if basket.discount_code else None
        })

    def post(self, request, *args, **kwargs):
        """
        Apply or remove discount code on current basket.
        If discount_code is empty -> remove discount.
        """
        user = request.user
        basket, _ = Basket.objects.get_or_create(owner=user, is_paid=False)

        code = request.data.get("discount_code", "").strip()

        # Remove discount if no code is provided
        if not code:
            basket.discount = 0
            basket.discount_code = None
            basket.final_price = basket.total_products_price
            basket.save()
            return Response({
                "message": "discount removed",
                "discount": 0,
                "final_price": basket.final_price
            })

        # Validate coupon
        try:
            coupon = DiscountCode.objects.get(code=code, is_active=True)
        except DiscountCode.DoesNotExist:
            return Response({"error": "invalid discount code"}, status=400)

        from django.utils import timezone
        now = timezone.now()

        # Check coupon validity window
        if not (coupon.valid_from <= now <= coupon.valid_to):
            return Response({"error": "coupon expired"}, status=400)

        # Check usage limit
        if coupon.used_count >= coupon.usage_limit:
            return Response({"error": "coupon usage limit exceeded"}, status=400)

        total_price = basket.total_products_price

        # Percent-based or fixed-amount discount
        if coupon.is_percent:
            discount_amount = (total_price * coupon.amount) // 100
        else:
            discount_amount = coupon.amount

        # Discount cannot exceed total
        if discount_amount > total_price:
            discount_amount = total_price

        # Save discount on basket
        basket.discount = discount_amount
        basket.discount_code = coupon
        basket.final_price = total_price - discount_amount
        basket.save()

        return Response({
            "message": "coupon applied",
            "discount": discount_amount,
            "final_price": basket.final_price,
            "discount_code": coupon.code
        })


# ----------------- BASKET ITEM DELETE -----------------
class DeleteBasketItem(DestroyAPIView):
    """
    Delete a single BasketItem belonging to current user's basket.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = BasketItemSerializer

    def get_queryset(self):
        return BasketItem.objects.filter(basket__owner=self.request.user)

    def destroy(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            course_title = instance.product.title
            self.perform_destroy(instance)
            return Response({"message": f"'{course_title}'succesfully delete"})
        except Exception:
            return Response({"error": " there is no course"})


# ----------------- SET PAID STATUS (CHECKOUT) -----------------
class SetPaidStatus(APIView):
    """
    Finalize basket payment:
    - validate profile and basket
    - apply discount if any
    - mark basket as paid
    - create course access (Enrollment + add to students)
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        # Get active basket (not paid yet)
        basket = Basket.objects.filter(owner=user, is_paid=False).first()
        if not basket:
            return Response({"error": "your basket is empty"}, status=400)

        # User profile must be completed before purchase
        if not user.first_name or not user.last_name or not user.email:
            return Response(
                {"error": "please complete your profile before purchase"},
                status=400
            )

        # Basket must contain at least one item
        items = BasketItem.objects.filter(basket=basket)
        if not items.exists():
            return Response({"error": "your basket has no items"}, status=400)

        # ---------- Base price (without discount) ----------
        total_price = basket.total_products_price

        # If discount was already applied inside the basket
        applied_discount = basket.discount or 0
        coupon_obj = basket.discount_code

        # Optional: User can send a new discount code during payment
        discount_code = request.data.get("discount_code", "").strip()

        # ---------- Coupon Validation (optional) ----------
        if discount_code:
            try:
                coupon_obj = DiscountCode.objects.get(code=discount_code, is_active=True)
            except DiscountCode.DoesNotExist:
                return Response({"error": "invalid discount code"}, status=400)

            now = timezone.now()

            # Check coupon validity date
            if not (coupon_obj.valid_from <= now <= coupon_obj.valid_to):
                return Response({"error": "coupon expired"}, status=400)

            # Check usage limit
            if coupon_obj.used_count >= coupon_obj.usage_limit:
                return Response({"error": "coupon usage limit exceeded"}, status=400)

            # Calculate discount amount
            if coupon_obj.is_percent:
                applied_discount = (total_price * coupon_obj.amount) // 100
            else:
                applied_discount = coupon_obj.amount

            # Discount cannot be more than total
            applied_discount = min(applied_discount, total_price)

        # ---------- Final Price ----------
        final_price = total_price - applied_discount

        # Save basket payment info
        basket.discount = applied_discount
        basket.final_price = final_price
        basket.discount_code = coupon_obj
        basket.is_paid = True
        basket.save()

        # Increase coupon usage count (if any)
        if coupon_obj:
            coupon_obj.used_count += 1
            coupon_obj.save(update_fields=['used_count'])

        # ---------- Create Course Access (Enrollment) ----------
        for item in items:
            course = item.product

            # Add student to course M2M (legacy studentprofile relation)
            if hasattr(course, "students"):
                course.students.add(user.studentprofile)

            # Calculate expiration date for enrollment
            expire_at = None

            # Recorded courses (offline) with defined duration
            if course.is_recorded and course.access_duration_days:
                expire_at = timezone.now() + datetime.timedelta(
                    days=course.access_duration_days
                )

            # Online courses with fixed end date
            elif not course.is_recorded and course.end_date:
                expire_at = timezone.make_aware(
                    datetime.datetime.combine(course.end_date, datetime.time.min)
                )

            # Create access if it does not already exist
            Enrollment.objects.get_or_create(
                user=user,
                course=course,
                defaults={"expire_at": expire_at}
            )

        return Response({
            "message": "purchase completed!",
            "total_price": total_price,
            "discount": applied_discount,
            "final_price": final_price,
            "basket_id": basket.id
        })


# ----------------- BASKET ITEM: ADD (VERSION 2) -----------------
class AddProductToBasketItem(CreateAPIView):
    """
    Add a course to user's basket (supports single string or list for names/phones).
    Note: This is a second implementation with a slightly different data handling.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = BasketItemSerializer

    def perform_create(self, serializer):
        user = self.request.user

        # Get or create active basket
        basket, _ = Basket.objects.get_or_create(owner=user, is_paid=False)
        product = serializer.validated_data["product"]

        quantity = int(self.request.data.get("quantity", 1))

        data = self.request.data
        names = data.get("names", [])
        phones = data.get("phones", [])

        # Normalize single value to list
        if isinstance(names, str):
            names = [names]
        if isinstance(phones, str):
            phones = [phones]

        # Validate group participants count
        if quantity > 1 and (len(names) < quantity - 1 or len(phones) < quantity - 1):
            raise ValidationError(
                f"You selected {quantity} participants, but only provided "
                f"{len(names)} names or {len(phones)} phones."
            )

        # Prevent duplicate purchase by same user
        paid_baskets = Basket.objects.filter(owner=user, is_paid=True)
        for paid_basket in paid_baskets:
            if BasketItem.objects.filter(
                basket=paid_basket,
                product=product
            ).exists():
                raise ValidationError("You have already purchased this course.")

        # Prevent group participants from buying the same course again
        for phone in phones:
            previous = GroupParticipant.objects.filter(
                phone_number=phone,
                basket_item__product=product,
                basket_item__basket__is_paid=True
            )
            if previous.exists():
                raise ValidationError(
                    f"The phone number {phone} has already purchased this course."
                )

        # Prevent duplicate BasketItem in current basket
        if BasketItem.objects.filter(basket=basket, product=product).exists():
            raise ValidationError("This course is already in your basket.")

        # Create BasketItem
        basket_item = serializer.save(basket=basket, quantity=quantity)

        # Create group participants
        for name, phone in zip(names, phones):
            GroupParticipant.objects.create(
                basket_item=basket_item,
                name=name,
                phone_number=phone
            )

        # Update basket prices
        _update_basket_price(basket)


# ----------------- SIGNUP: SEND OTP -----------------
class SignupSendOTP(APIView):
    """
    Step 1 of signup:
    - Receive phone and optional user info
    - Prevent signup if user already exists
    - Generate OTP and store in cache
    """
    def post(self, request):
        phone = request.data.get("phone_number")
        first_name = request.data.get("first_name")
        last_name = request.data.get("last_name")
        email = request.data.get("email")

        if not phone:
            return Response({"error": "Phone number is required"}, status=400)

        # ❗ Prevent signup if user already exists
        if User.objects.filter(username=phone).exists():
            return Response(
                {"error": "This phone number is already registered. Please login instead."},
                status=400
            )

        # Generate a random 4-digit OTP
        otp = random.randint(1000, 9999)

        # Store OTP + user info in cache for temporary use
        cache.set(
            f"signup_{phone}",
            {
                "otp": str(otp),
                "first_name": first_name,
                "last_name": last_name,
                "email": email
            },
            timeout=180  # expires in 3 minutes
        )

        print(f"[SIGNUP OTP] {phone}: {otp}")  # Debug only

        return Response({
            "message": "OTP sent for signup",
            "otp_debug": otp  # remove in production
        })

# ----------------- SIGNUP: VERIFY OTP -----------------
class SignupVerifyOTP(APIView):
    """
    Step 2 of signup:
    - verify OTP from cache
    - create/update user with phone as username
    - return JWT tokens
    """
    def post(self, request):
        phone = request.data.get("phone_number")
        otp = str(request.data.get("otp"))
        data = cache.get(f"signup_{phone}")

        # Validate OTP
        if not data or data["otp"] != otp:
            return Response({"error": "Invalid or expired OTP"}, status=400)

        # Create or get user by phone as username
        user, created = User.objects.get_or_create(username=phone)
        user.first_name = data.get("first_name") or ""
        user.last_name = data.get("last_name") or ""
        user.email = data.get("email") or ""
        user.save()

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Signup successful!",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "username": user.username
        })


# ----------------- LOGIN: SEND OTP -----------------
class LoginSendOTP(APIView):
    """
    Step 1 of login:
    - receive phone number
    - generate OTP and store in cache
    """
    def post(self, request):
        phone = request.data.get("phone_number")

        if not phone:
            return Response({"error": "Phone number required"}, status=400)

        otp = random.randint(1000, 9999)
        cache.set(f"login_{phone}", str(otp), timeout=180)

        # NOTE: In production, this should be sent via SMS provider
        print(f"[LOGIN OTP] {phone}: {otp}")

        return Response({
            "message": "OTP sent for login",
            "otp_debug": otp  # For development/debug only
        })


# ----------------- LOGIN: VERIFY OTP -----------------
class LoginVerifyOTP(APIView):
    """
    Step 2 of login:
    - verify OTP from cache
    - return JWT tokens if user exists
    """
    def post(self, request):
        phone = request.data.get("phone_number")
        otp = str(request.data.get("otp"))
        saved_otp = cache.get(f"login_{phone}")

        # Validate OTP
        if not saved_otp or saved_otp != otp:
            return Response({"error": "Invalid or expired OTP"}, status=400)

        # Check if user exists for this phone
        try:
            user = User.objects.get(username=phone)
        except User.DoesNotExist:
            return Response(
                {"error": "User not found, please signup first"},
                status=404
            )

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response({
            "message": "Login successful!",
            "access": str(refresh.access_token),
            "refresh": str(refresh),
            "username": user.username
        })
