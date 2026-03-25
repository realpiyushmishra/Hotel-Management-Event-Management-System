from django.shortcuts import render

from django.contrib.auth.decorators import login_required
from .models import Notification

@login_required
def notifications(request):
    # Get notifications for logged-in user
    user = request.user
    user_notifications = Notification.objects.filter(sent_to=user).order_by('-created_at')

    return render(request, 'notifications.html', {'notifications': user_notifications})

@login_required
def AdminNotification(request):
    # Get notifications for the logged-in admin user
    user = request.user
    notifications = Notification.objects.filter(sent_to=user).order_by('-created_at')
    return render(request, 'AdminNotification.html', {'notifications': notifications})

@login_required
def mark_as_read(request, notification_id):
    # Mark a notification as read
    notification = Notification.objects.get(id=notification_id, sent_to=request.user)
    notification.is_read = True
    notification.save()
    return render(request, 'notification_detail.html', {'notification': notification})

def send_notification(title, message, user):
    # Function to send a notification
    notification = Notification(title=title, message=message)
    notification.save()
    notification.sent_to.add(user)
    notification.save()
    return notification