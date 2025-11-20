🎓 Kelassor Advance — Online Bootcamp & Course Platform (Django REST API)

Kelassor Advance is a complete backend system for managing online and offline courses, bootcamps, student access, payments, discounts, ticketing, and notifications.
Built with Django REST Framework, designed as a real production-ready educational platform.

🚀 Overview

Kelassor Advance contains three major parts:

👤 User Side

Users can:

Sign up via OTP (passwordless)

Log in via OTP

Access a personal dashboard

View purchased courses

Manage their profile

Submit support tickets

View payment history

Receive notifications

🎓 Course System (Online / Offline)

Two main course types:

1️⃣ Online Courses

Have a start date

Enrollment is allowed only before the start

Access is valid until the course end date

2️⃣ Offline (Recorded) Courses

Contain videos, sections, and attachments

Each course may have an access duration (e.g., 60 days)

Supports preview videos

Supports multi-instructor courses

🧠 Smart Access Control (Custom Feature)

After purchasing a course, an Enrollment object is created for the user.

Access logic:

Online → access until course end date

Offline → access for X days

Lifetime access → no expiration

Dashboard shows a status message:

Active

Expires soon

Expired

Course not started yet

This system is fully automated and maintained during purchase.

💳 Basket & Payment System

Users can:

Add courses to cart

Perform group purchases

Add participant names and phone numbers

Apply discount codes

Pay and get access instantly

Features:

✔ A user can never buy the same course twice
✔ Group participants cannot purchase the same course with the same phone number
✔ Final price = total price − discount
✔ After payment:

Enrollment created

Course access granted

Notifications sent

🎟 Discount / Coupon System

A fully functional coupon engine:

Percentage-based or fixed amount

Global or user-specific coupons

Validity date range

Usage limit (e.g., 50 uses)

Prevent repeated use

Fully validated on backend

Applied inside the basket endpoint

🎫 Support Ticket System

Users can create tickets with:

Subject

Department (General / Technical / Financial / Educational)

Optional course

Initial message

Support team can reply from admin panel.

Features:

User / Admin real-time messaging

Tickets auto-switch status (open / answered / closed)

Notifications for message updates

Feedback system for closed tickets

🔔 Notification System

Notifications are generated automatically using Django Signals:

Sent when:

Purchase is completed

Support replies to a ticket

User sends a message

Admin receives a new support message

Each notification contains:

Title

Message

Type

Optional link

Read/unread status

If the user has an email, the system also sends an email copy.

📚 Summary of Features
🔐 Authentication

OTP-based signup

OTP-based login

JWT tokens (SimpleJWT)

No passwords required

🎓 Course System

Categories

Course listing

Search, filter, sorting

Course detail with sections, videos, attachments

Reviews + rating system

🛒 Basket & Checkout

Add/remove courses

Group purchases

Live price calculation

Discount codes

Final payment handling

🧠 Intelligent Access Control

Enrollment model

Expiration logic

Dashboard status messages

🎟 Discounts

% discount

Fixed discount

User-based / global

Usage limitation

🎫 Support System

Create ticket

Reply to ticket

Close ticket

Submit feedback

🔔 Notifications

Real-time notifications

Email support

Read/unread system

📡 Main API Endpoints
🔐 Auth
POST /user/otp/signup/send/
POST /user/otp/signup/verify/
POST /user/otp/login/send/
POST /user/otp/login/verify/

🎓 Courses
GET /product/courses/
GET /product/courses/<slug>/
POST /product/courses/<slug>/review/

🛒 Basket & Purchase
POST /user/basket/add/
GET  /user/basket/list/
POST /user/basket/list/          (apply/remove coupon)
POST /user/basket/paid/
DELETE /user/basket/delete/<id>/

🎫 Tickets
GET /support/tickets/
POST /support/tickets/
GET /support/tickets/<id>/messages/
POST /support/tickets/<id>/messages/
PATCH /support/tickets/<id>/close/
POST /support/tickets/feedback/

🔔 Notifications
GET /notifications/
PATCH /notifications/<id>/read/

🛠 Tech Stack

Python 3.12+

Django 5+

Django REST Framework

SimpleJWT

PostgreSQL

Django Signals

Postman collection

🧠 Developer Notes

All trade-like operations (purchase, notifications, ticket replies) use Signals

Database operations are safe and transactional

Clean, modular architecture

Fully documented and extendable

🏁 Final Summary

Kelassor Advance provides a complete backend for an educational platform:

✔ Authentication
✔ Course management
✔ Basket + payments
✔ Discounts
✔ Smart enrollment
✔ Tickets
✔ Notifications

This API is production-ready and ideal for integration with mobile apps or web frontends.
