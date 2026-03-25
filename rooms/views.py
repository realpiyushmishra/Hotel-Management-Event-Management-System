from django.shortcuts import render, redirect, get_object_or_404
from urllib3 import request
from .models import Room, RoomBooking
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from datetime import datetime, timedelta
from notifications.views import send_notification

# imports at top
import razorpay
from django.conf import settings
from payments.models import Payment  # Your Payment model

@login_required
def room(request):
    rooms = Room.objects.all()

    if request.method == "POST":
        room_id = request.POST.get("room")
        check_in = request.POST.get("check_in")
        check_out = request.POST.get("check_out")

        if room_id and check_in and check_out:
            try:
                check_in_date = datetime.strptime(check_in, "%Y-%m-%d").date()
                check_out_date = datetime.strptime(check_out, "%Y-%m-%d").date()
                today = datetime.today().date()

                if check_in_date < today or check_out_date <= check_in_date:
                    messages.error(request, "Invalid check-in/check-out dates.")
                    return redirect("room")

                overlapping_bookings = RoomBooking.objects.filter(
                    room_id=room_id,
                    check_in__lt=check_out_date,
                    check_out__gt=check_in_date,
                )

                if overlapping_bookings.exists():
                    messages.error(request, "Room is already booked for the selected dates.")
                    return redirect("room")

                nights = (check_out_date - check_in_date).days
                room = Room.objects.get(id=room_id)
                total_price = nights * room.price_per_night

                # Create pending booking
                booking = RoomBooking.objects.create(
                    user=request.user,
                    room=room,
                    check_in=check_in_date,
                    check_out=check_out_date,
                    total_price=total_price,
                    is_confirmed=False
                )

                # Razorpay integration
                client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))

                try:
                 razorpay_order = client.order.create({
                    "amount": int(total_price * 100),
                    "currency": "INR",
                    "payment_capture": 1
                    })
                except razorpay.errors.BadRequestError as e:
                    messages.error(request, "Payment gateway error: " + str(e))
                    booking.delete()  # Clean up the pending booking
                    return redirect("room")

                # Create Payment record
                payment = Payment.objects.create(
                    user=request.user,
                    amount=total_price,
                    purpose="Room",
                    related_id=booking.id,
                    is_successful=False
                )

                context = {
                    "order_id": razorpay_order['id'],
                    "razorpay_key": settings.RAZORPAY_KEY_ID,
                    "amount": total_price,
                    "booking_id": booking.id,
                    "payment_id": payment.id,
                    "user": request.user,
                    "room": room,
                }
                return render(request, "payments/room_payment.html", context)

            except ValueError:
                messages.error(request, "Invalid date format.")
        else:
            messages.error(request, "Please fill all fields correctly.")

    return render(request, "room.html", {
        "rooms": rooms,
        "today": datetime.today().date()
    })


@login_required
def admin_room_bookings(request):
    bookings = RoomBooking.objects.select_related('user', 'room').order_by('-check_in')
    return render(request, 'admin_room_bookings.html', {'bookings': bookings})

from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from .forms import RoomForm

# Only staff (admin) can access
@user_passes_test(lambda u: u.is_staff)
@login_required
def add_room(request):
    if request.method == 'POST':
        form = RoomForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Room added successfully!")
            return redirect('add_room')  # Or redirect to 'room_list' if you have one
    else:
        form = RoomForm()
    
    return render(request, 'add_room.html', {'form': form})
