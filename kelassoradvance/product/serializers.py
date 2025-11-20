from rest_framework import serializers
from rest_framework.serializers import StringRelatedField
from product.models import Category, Course, Section, Video, Attachment, CourseReview
from user.serializers import TeacherProfileSerializer


# ---------- Category ----------
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'title', 'slug', 'description', 'is_active']


# ---------- Video ----------
class VideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Video
        fields = ['id', 'title', 'video_file', 'duration', 'order', 'is_preview']


# ---------- Section ----------
class SectionSerializer(serializers.ModelSerializer):
    videos = VideoSerializer(many=True, read_only=True)

    class Meta:
        model = Section
        fields = ['id', 'title', 'order', 'videos']


# ---------- Attachment ----------
class AttachmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attachment
        fields = ['id', 'title', 'file', 'uploaded_at']


# ---------- Course ----------
class CourseListSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    teachers = TeacherProfileSerializer(many=True, read_only=True)
    

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'price', 'image',
            'category', 'teachers', 'is_online', 'is_offline'
        ]


class CourseReviewSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    class Meta:
        model = CourseReview
        fields = ['id', 'user', 'course', 'rating', 'comment', 'created_at']
        read_only_fields = ['id', 'user', 'created_at']


class CourseDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    teachers = TeacherProfileSerializer(many=True, read_only=True)
    sections = SectionSerializer(many=True, read_only=True)
    attachments = AttachmentSerializer(many=True, read_only=True)
    reviews = CourseReviewSerializer(many=True, read_only=True)


    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'description', 'price', 'image',
            'category', 'teachers', 'is_online', 'is_offline',
            'start_date', 'end_date', 'access_duration_days',
            'sections', 'attachments', 'reviews'
        ]
