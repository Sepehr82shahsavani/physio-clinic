from django.urls import path

from .views import PhysiotherapistListView


urlpatterns = [
    path("physiotherapists/",PhysiotherapistListView.as_view(),name="physiotherapist-list",),]
