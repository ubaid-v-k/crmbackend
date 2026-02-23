from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from core.models import Lead, Deal, ActivityLog, Ticket, Notification
from django.contrib.auth import get_user_model

User = get_user_model()

class DashboardStatsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        period = request.query_params.get('period', 'monthly').lower()
        
        # Calculate date thresholds
        now = timezone.now()
        if period == 'weekly':
            threshold = now - timedelta(days=7)
        elif period == 'yearly':
            threshold = now - timedelta(days=365)
        else: # monthly default
            threshold = now - timedelta(days=30)
            
        # Total Leads
        total_leads = Lead.objects.count()
        
        # Active Deals (not closed won or lost)
        active_deals = Deal.objects.exclude(stage__in=['Closed Won', 'Closed Lost']).count()
        
        # Closed Deals (Won)
        closed_deals = Deal.objects.filter(stage='Closed Won').count()
        
        # Revenue (Sum of closed won deals in the period)
        revenue_agg = Deal.objects.filter(stage='Closed Won', created_at__gte=threshold).aggregate(total=Sum('amount'))
        revenue = revenue_agg['total'] or 0
        
        return Response({
            "stats": [
                { "title": "Total Leads", "value": f"{total_leads:,}", "icon": "👥", "color": "#e0e7ff" },
                { "title": "Active Deals", "value": f"{active_deals:,}", "icon": "💼", "color": "#d1fae5" },
                { "title": "Closed Deals", "value": f"{closed_deals:,}", "icon": "🎒", "color": "#fee2e2" },
                { "title": f"Revenue ({period.capitalize()})", "value": f"${float(revenue):,.0f}", "icon": "💰", "color": "#fde68a" },
            ]
        })

class DashboardSalesChartAPIView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # In a real app, this would aggregate actual data. 
        # For now, we return empty structures or simple real aggregations if implemented.
        # Keeping the structure for frontend compatibility but zeroing out if we want "clean"
        # However, a completely empty chart might look broken. 
        # The user said "clean up unwanted code", usually mock data is unwanted.
        return Response({
            "monthly": [],
            "weekly": [],
            "yearly": []
        })

class DashboardConversionAPIView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        deals = Deal.objects.all()
        total = deals.count()
        
        stages = deals.values('stage').annotate(count=Count('stage'))
        
        colors = {
            "Contact": "#6c63ff",
            "Qualified Lead": "#3bc9db",
            "Proposal Sent": "#f6c343",
            "Negotiation": "#6c63ff",
            "Closed Won": "#51cf66",
            "Closed Lost": "#fa5252",
        }
        
        data = []
        if total > 0:
            for stage in stages:
                name = stage['stage']
                perc = int((stage['count'] / total) * 100)
                data.append({
                    "label": name,
                    "w": f"{perc}%",
                    "c": colors.get(name, "#888888")
                })
             
        return Response({"conversions": data})

class DashboardTeamAPIView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        users = User.objects.annotate(
            active_deals=Count('deals', filter=~Q(deals__stage__in=["Closed Won", "Closed Lost"])),
            closed_deals=Count('deals', filter=Q(deals__stage="Closed Won")),
            revenue=Sum('deals__amount', filter=Q(deals__stage="Closed Won"))
        ).filter(Q(active_deals__gt=0) | Q(closed_deals__gt=0))[:5]
        
        data = []
        for u in users:
            data.append({
                "name": u.get_full_name() or u.username,
                "active": u.active_deals,
                "closed": u.closed_deals,
                "revenue": f"${u.revenue or 0:,.0f}",
                "up": True if u.closed_deals > 2 else False
            })
            
        return Response({"team": data})

class DashboardNotificationsAPIView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        # Fetch actual notifications for the user
        logs = Notification.objects.filter(user=request.user).order_by('-created_at')[:20]
        
        data = []
        for log in logs:
            data.append({
                "id": log.id,
                "title": log.title,
                "message": log.message,
                "time": log.created_at.strftime("%I:%M %p, %b %d"),
                "type": log.type,
                "is_read": log.is_read
            })
            
        return Response({"notifications": data})

    def post(self, request):
        # Create a new notification natively triggered from the UI
        title = request.data.get('title')
        message = request.data.get('message')
        n_type = request.data.get('type', 'info')

        if not title or not message:
             return Response({"detail": "Title and message required"}, status=400)

        notif = Notification.objects.create(
            user=request.user,
            title=title,
            message=message,
            type=n_type
        )
        return Response({"success": True, "id": notif.id})

    def delete(self, request):
        # Clear all notifications for the user
        Notification.objects.filter(user=request.user).delete()
        return Response({"success": True, "message": "All notifications cleared"})
