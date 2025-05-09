# middleware.py

import datetime

from django.utils.timezone import now

from .models import Visitor


class VisitorTrackingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            return x_forwarded_for.split(",")[0].strip()
        return request.META.get("REMOTE_ADDR")

    def __call__(self, request):
        session = request.session
        session_lifetime = datetime.timedelta(days=1)

        session_created = session.get("session_validity_time")

        if session_created:
            created_time = datetime.datetime.fromisoformat(session_created)
            if now() > created_time + session_lifetime:
                session.flush()
        else:
            request.session.create()
            session["session_validity_time"] = now().isoformat()

            if session.session_key:
                ip_address = self.get_client_ip(request)
                user_agent = request.META.get("HTTP_USER_AGENT", "")

                if not Visitor.objects.filter(session_key=session.session_key).exists():
                    Visitor.objects.create(
                        session_key=session.session_key,
                        ip_address=ip_address,
                        user_agent=user_agent,
                    )

        response = self.get_response(request)
        return response
