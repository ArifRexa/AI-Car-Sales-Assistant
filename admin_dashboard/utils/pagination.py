from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response

# class SupportTicketPagination(PageNumberPagination):
#     page_size = 10
#     page_size_query_param = 'page_size'
#     max_page_size = 10

#     def get_paginated_response(self, data):
#         return Response({
#             'count': self.page.paginator.count,
#             'next': self.get_next_link(),
#             'previous': self.get_previous_link(),
#             'results': data
#         })


class SupportTicketPagination(PageNumberPagination):
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 10

    def __init__(self):
        super().__init__()
        self.status_counter = None

    def set_status_counter(self, status_counter):
        """Set the status counter data to include in the response."""
        self.status_counter = status_counter

    def get_paginated_response(self, data):
        response_data = {
            'count': self.page.paginator.count,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data
        }
        if self.status_counter is not None:
            response_data['status_counter'] = [self.status_counter]
        return Response(response_data)