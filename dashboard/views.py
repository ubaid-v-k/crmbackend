from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

class DashboardStatsAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        period = request.query_params.get('period', 'monthly').lower()
        
        # In a real app, this would aggregate data from the Core models based on the period.
        # Returning dummy data as requested:
        
        multiplier = 1 if period == 'monthly' else 12
        
        return Response({
            "stats": [
                { "title": "Total Leads", "value": f"{1250 * multiplier:,}", "icon": "👥", "color": "#e0e7ff" },
                { "title": "Active Deals", "value": f"{136 * multiplier:,}", "icon": "💼", "color": "#d1fae5" },
                { "title": "Closed Deals", "value": f"{136 * multiplier:,}", "icon": "🎒", "color": "#fee2e2" },
                { "title": f"Revenue ({period.capitalize()})", "value": f"{45000 * multiplier:,}", "icon": "💰", "color": "#fde68a" },
            ]
        })
