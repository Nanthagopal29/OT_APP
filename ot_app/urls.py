from django.urls import path
from django.views.generic import RedirectView
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('navi/', views.navi, name='navi'),
    path('forgot/', views.forgot_password, name='forgot'),

    # Redirect bare /forgot -> /forgot/
    path("auth/get-email/", views.get_email_by_code, name="get_email_by_code"),
    path('forgot', RedirectView.as_view(pattern_name='forgot', permanent=False)),

    # OTP endpoints used by your JS
    path('auth/send-otp/', views.send_otp, name='send_otp'),
    path('auth/verify-otp/', views.verify_otp, name='verify_otp'),
    path('auth/reset-password/', views.reset_password, name='reset_password'),

    # OT pages
    path('request_ot/<int:code>/', views.request_ot, name='request_ot'),
    path('request_ot/submit/', views.submit_ot, name='submit_ot'),

    # Approvals and status
    path('hod_approval/', views.hod, name='hod'),
    path('hod/approve/', views.hod_approve, name='hod_approve'),
    path('hod/reject/', views.hod_reject, name='hod_reject'),
    path('hod/correct/', views.hod_correct, name='hod_correct'),

    # HR Approvals
    path("hr_approval/", views.hr, name="hr"),
    path("hr_approve/", views.hr_approve, name="hr_approve"),
    path("hr_reject/", views.hr_reject, name="hr_reject"),
    path("hr_correct/", views.hr_correct, name="hr_correct"),


    path('ot_status/<int:emp_code>/', views.stat, name='status'),
]
