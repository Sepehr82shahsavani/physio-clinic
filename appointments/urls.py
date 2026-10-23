from django.urls import path
from .views import MyAppointmentListView
from .views import AppointmentCreateView, PhysiotherapistListView,AppointmentCancelView,PhysiotherapistAppointmentListView,PhysiotherapistAppointmentStatusView


urlpatterns = [
    path("physiotherapists/",PhysiotherapistListView.as_view(),name="physiotherapist-list",),
    path("appointments/",AppointmentCreateView.as_view(),name="appointment-create",),
    path("my-appointments/",MyAppointmentListView.as_view(),name="my-appointments",),
    path("appointments/<int:pk>/cancel/",AppointmentCancelView.as_view(),name="appointment-cancel",),
    path("physiotherapist/appointments/",PhysiotherapistAppointmentListView.as_view(),name="physiotherapist-appointments",),
    path("appointments/<int:pk>/status/",PhysiotherapistAppointmentStatusView.as_view(),name="physiotherapist-appointment-status",),

]
