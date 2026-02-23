from rest_framework import viewsets, permissions, status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.core.mail import send_mail
from django.conf import settings
from .models import Lead, Company, Deal, Ticket, ActivityLog
from .serializers import LeadSerializer, CompanySerializer, DealSerializer, TicketSerializer

class LeadViewSet(viewsets.ModelViewSet):
    serializer_class = LeadSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Lead.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class CompanyViewSet(viewsets.ModelViewSet):
    serializer_class = CompanySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Company.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class DealViewSet(viewsets.ModelViewSet):
    serializer_class = DealSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Deal.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class TicketViewSet(viewsets.ModelViewSet):
    serializer_class = TicketSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Ticket.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class SendCrmEmailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        data = request.data
        lead_id = data.get('lead_id')
        to_email = data.get('to')
        subject = data.get('subject')
        body = data.get('body')

        if not all([lead_id, to_email, subject, body]):
            return Response({"detail": "lead_id, to, subject, and body are required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            lead = Lead.objects.get(id=lead_id, user=request.user)
        except Lead.DoesNotExist:
            return Response({"detail": "Lead not found."}, status=status.HTTP_404_NOT_FOUND)

        import threading
        import time
        import logging

        logger = logging.getLogger(__name__)

        # Send the email using the existing SMTP credentials
        def send_email_with_retry(subject, body, from_email, to_email_list, retries=3):
            for i in range(retries):
                try:
                    send_mail(subject, body, from_email, to_email_list, fail_silently=False)
                    logger.info(f"Email sent successfully to {to_email_list}")
                    return
                except Exception as e:
                    logger.error(f"Email sending failed (attempt {i+1}): {str(e)}")
                    time.sleep(2)
            logger.error(f"Failed to send email to {to_email_list} after {retries} attempts.")

        try:
            threading.Thread(target=send_email_with_retry, args=(subject, body, settings.EMAIL_HOST_USER, [to_email])).start()
        except Exception as e:
            return Response({"detail": f"Failed to initiate email sending: {str(e)}"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # Log the activity
        ActivityLog.objects.create(
            user=request.user,
            lead=lead,
            activity_type='email',
            subject=subject,
            description=f"Sent to: {to_email}\n\nBody:\n{body}"
        )

        return Response({"success": True, "message": "Email sent successfully"}, status=status.HTTP_200_OK)
