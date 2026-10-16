from rest_framework import generics
from rest_framework.permissions import AllowAny

from .models import PhysiotherapistProfile
from .serializers import PhysiotherapistSerializer


class PhysiotherapistListView(generics.ListAPIView):
    queryset = (PhysiotherapistProfile.objects.filter(is_available=True, user__is_active=True).select_related("user"))
    serializer_class = PhysiotherapistSerializer
    permission_classes = [AllowAny]
