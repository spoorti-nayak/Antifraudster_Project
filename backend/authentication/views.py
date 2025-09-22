# authentication/views.py
from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import authenticate
from django.utils import timezone
from django.db import IntegrityError
from .models import User
import logging

logger = logging.getLogger(__name__)

def get_tokens_for_user(user):
    """Generate JWT tokens for user"""
    refresh = RefreshToken.for_user(user)
    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def register_view(request):
    """User registration endpoint"""
    try:
        # Extract data from request
        email = request.data.get('email', '').strip().lower()
        username = request.data.get('username') or email  # Use email as username if not provided
        password = request.data.get('password', '')
        password_confirm = request.data.get('password_confirm', '')
        first_name = request.data.get('first_name', '').strip()
        last_name = request.data.get('last_name', '').strip()
        company = request.data.get('company', '').strip()
        
        # Validation
        if not email:
            return Response({
                'success': False,
                'message': 'Email is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not password:
            return Response({
                'success': False,
                'message': 'Password is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not first_name or not last_name:
            return Response({
                'success': False,
                'message': 'First name and last name are required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if password != password_confirm:
            return Response({
                'success': False,
                'message': 'Passwords do not match'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Check if user already exists
        if User.objects.filter(email=email).exists():
            return Response({
                'success': False,
                'message': 'User with this email already exists'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            company=company,
            role='vendor'
        )
        
        # Create VendorProfile for vendor users
        try:
            from vendors.models import VendorProfile, VendorSettings
            vendor_profile = VendorProfile.objects.create(user=user)
            VendorSettings.objects.create(vendor=vendor_profile)
            logger.info(f"Created vendor profile for user {user.email}")
        except Exception as e:
            logger.warning(f"Failed to create vendor profile for {user.email}: {str(e)}")
        
        # Generate tokens
        tokens = get_tokens_for_user(user)
        
        return Response({
            'success': True,
            'message': 'User registered successfully',
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'company': user.company,
                'role': user.role,
                'status': user.status
            },
            'tokens': tokens
        }, status=status.HTTP_201_CREATED)
        
    except IntegrityError as e:
        return Response({
            'success': False,
            'message': 'User with this email already exists'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        return Response({
            'success': False,
            'message': f'Registration failed: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
@permission_classes([permissions.AllowAny])
def login_view(request):
    """User login endpoint - accepts email as username"""
    try:
        # Get email/username and password from request
        email = request.data.get('username') or request.data.get('email')
        password = request.data.get('password')
        
        if not email:
            return Response({
                'success': False,
                'message': 'Email is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        if not password:
            return Response({
                'success': False,
                'message': 'Password is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        email = email.strip().lower()
        
        # Authenticate using email (which is our USERNAME_FIELD)
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            if user.status != 'active':
                return Response({
                    'success': False,
                    'message': 'Account is suspended or inactive'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            # Update last login
            user.last_login = timezone.now()
            user.save(update_fields=['last_login'])
            
            # Generate tokens
            tokens = get_tokens_for_user(user)
            
            # Get vendor profile if exists
            vendor_data = None
            try:
                if hasattr(user, 'vendorprofile'):
                    vendor = user.vendorprofile
                    vendor_data = {
                        'api_key': vendor.api_key,
                        'website_url': vendor.website_url,
                        'domain_verified': vendor.domain_verified,
                        'integration_status': vendor.integration_status,
                        'total_requests': vendor.total_requests,
                        'api_requests_today': vendor.api_requests_today
                    }
            except Exception as e:
                logger.warning(f"Failed to get vendor profile for {user.email}: {str(e)}")
            
            return Response({
                'success': True,
                'message': 'Login successful',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'company': user.company,
                    'role': user.role,
                    'status': user.status
                },
                'vendor': vendor_data,
                'tokens': tokens
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                'success': False,
                'message': 'Invalid email or password'
            }, status=status.HTTP_401_UNAUTHORIZED)
            
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Login failed due to server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET', 'PUT'])
@permission_classes([permissions.IsAuthenticated])
def profile_view(request):
    """Get or update user profile"""
    if request.method == 'GET':
        # Get vendor data if exists
        vendor_data = None
        try:
            if hasattr(request.user, 'vendorprofile'):
                vendor = request.user.vendorprofile
                vendor_data = {
                    'api_key': vendor.api_key,
                    'website_url': vendor.website_url,
                    'domain_verified': vendor.domain_verified,
                    'integration_status': vendor.integration_status,
                    'total_requests': vendor.total_requests,
                    'api_requests_today': vendor.api_requests_today
                }
        except Exception as e:
            logger.warning(f"Failed to get vendor profile for {request.user.email}: {str(e)}")
        
        return Response({
            'success': True,
            'user': {
                'id': request.user.id,
                'username': request.user.username,
                'email': request.user.email,
                'first_name': request.user.first_name,
                'last_name': request.user.last_name,
                'company': request.user.company,
                'role': request.user.role,
                'status': request.user.status,
                'date_joined': request.user.date_joined
            },
            'vendor': vendor_data
        })
    
    elif request.method == 'PUT':
        # Update user profile
        try:
            user = request.user
            
            # Update allowed fields
            if 'first_name' in request.data:
                user.first_name = request.data['first_name'].strip()
            if 'last_name' in request.data:
                user.last_name = request.data['last_name'].strip()
            if 'company' in request.data:
                user.company = request.data['company'].strip()
            if 'phone_number' in request.data:
                user.phone_number = request.data['phone_number'].strip()
            
            user.save()
            
            return Response({
                'success': True,
                'message': 'Profile updated successfully',
                'user': {
                    'id': user.id,
                    'username': user.username,
                    'email': user.email,
                    'first_name': user.first_name,
                    'last_name': user.last_name,
                    'company': user.company,
                    'phone_number': user.phone_number,
                    'role': user.role,
                    'status': user.status
                }
            })
        except Exception as e:
            logger.error(f"Profile update error: {str(e)}")
            return Response({
                'success': False,
                'message': 'Profile update failed',
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def logout_view(request):
    """User logout endpoint"""
    try:
        refresh_token = request.data.get('refresh_token')
        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                token.blacklist()
            except Exception as e:
                logger.warning(f"Token blacklist failed: {str(e)}")
        
        return Response({
            'success': True,
            'message': 'Logged out successfully'
        })
    except Exception as e:
        logger.error(f"Logout error: {str(e)}")
        return Response({
            'success': False,
            'message': 'Logout failed',
            'error': str(e)
        }, status=status.HTTP_400_BAD_REQUEST)

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def test_connection(request):
    """Test endpoint to verify API connectivity"""
    return Response({
        'success': True,
        'message': 'Backend connection successful!',
        'timestamp': timezone.now().isoformat(),
        'user_authenticated': request.user.is_authenticated,
        'user_email': request.user.email if request.user.is_authenticated else None
    })