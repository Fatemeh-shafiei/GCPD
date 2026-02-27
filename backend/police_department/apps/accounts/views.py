from django.shortcuts import render
from django.db.models import Q
from .models import Role, User
from .serializer import UserSerializer, LoginSerializer
from apps.cases.models import BaseCase
from rest_framework.generics import CreateAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from django.contrib.auth import authenticate
from drf_spectacular.utils import extend_schema

# Create your views here.

class UserCreateView(CreateAPIView):
    queryset = User.objects.all()
    serializer_class = UserSerializer


class LoginView(APIView):
    permission_classes = []

    @extend_schema(
        request=LoginSerializer,
        responses={200: UserSerializer},
    )
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["identifier"]
        password = serializer.validated_data["password"]
        
        # Authenticate using the custom backend (FlexibleAuthBackend)
        user = authenticate(request, identifier=identifier, password=password)
        if not user:
            return Response({"detail": "Invalid credentials"}, status=401)
        
        refresh = RefreshToken.for_user(user)
        return Response({
            "refresh": str(refresh),
            "access": str(refresh.access_token),
            "user": UserSerializer(user).data,
        })


class RefreshTokenView(APIView):
    permission_classes = []

    @extend_schema(
        request={"application/json": {"type": "object", "properties": {"refresh": {"type": "string"}}}},
        responses={200: {"type": "object", "properties": {"access": {"type": "string"}}}},
    )
    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"detail": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            refresh = RefreshToken(refresh_token)
            access_token = refresh.access_token
            return Response({"access": str(access_token)})
        except TokenError:
            return Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: UserSerializer},
    )
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)


class ActiveUsersCountView(APIView):
    permission_classes = []

    @extend_schema(
        responses={200: {"type": "object", "properties": {"count": {"type": "integer"}}}},
    )
    def get(self, request):
        return Response(
            {
                "count": User.objects.filter(
                    is_active=True,
                    main_role__name__iexact="Citizen",
                ).count()
            }
        )


class ActiveStaffCountView(APIView):
    permission_classes = []

    @extend_schema(
        responses={200: {"type": "object", "properties": {"count": {"type": "integer"}}}},
    )
    def get(self, request):
        officer_roles_filter = (
            Q(main_role__name__icontains="officer")
            | Q(main_role__name__iexact="sergeant")
            | Q(main_role__name__iexact="captain")
            | Q(main_role__name__iexact="chief")
        )
        return Response(
            {
                "count": User.objects.filter(
                    is_active=True,
                )
                .exclude(main_role__name__iexact="Citizen")
                .count()
            }
        )


class SolvedCasesCountView(APIView):
    permission_classes = []

    @extend_schema(
        responses={200: {"type": "object", "properties": {"count": {"type": "integer"}, "state": {"type": "string"}}}},
    )
    def get(self, request):
        solved_count = BaseCase.objects.filter(status=BaseCase.Status.CLOSED).count()
        return Response({"count": solved_count, "state": BaseCase.Status.CLOSED})
